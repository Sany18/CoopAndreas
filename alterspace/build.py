#!/usr/bin/env python3
"""Story co-op for the GTA San Andreas port: CoopAndreas (github.com/Tornamic/CoopAndreas, GPL-3.0) cross-built for
x86 Windows on macOS with clang-cl + lld-link and an xwin MSVC/SDK splat, plus the port's own two launchers.

  coop/build.py            fetch (if missing), patch, build; result in assets/coop/ (bundle() copies it into the game)
  coop/build.py server-linux   the server for our shared worlds: assets/coop-server/coop-server (Linux i686, static, zig)

Output (assets/coop/, the game's root in the bundle):
  CoopAndreasSA.dll      the mod's client (src/client); WinHTTP (crash reporter only, off in the ini) is delay-loaded
  server.exe             the mod's server (ENet, UDP 6767): the host runs it in their own browser, headless
  CoopAndreas/main.scm, CoopAndreas/script.img   the mod's mission script, compiled in its repo (src/scm)
  CoopAndreasLoader.asi  coop-loader.c: loads SilentPatch, then the client, only with --coop (replaces the mod's eax.dll proxy)
  coop-host.exe          coop-host.c: the host's entry point: server.exe, then gta_sa.exe with the same arguments

Needs: brew llvm, lld (lld-link), xwin (cargo install xwin), git; zig for server-linux. The xwin splat is made once in WORK/xwin:
  xwin --accept-license --arch x86 --cache-dir WORK/xwin-cache splat --output WORK/xwin
(Microsoft's license; accepted by the owner for this build, 2026-11-26.)
clang-cl.patch: compile fixes only (MSVC inline asm and naked functions clang-cl refuses), no behaviour change.
alter-space.patch: the port's behaviour changes: `autoconnect=true` in coopandreas.ini (the page writes it with the server)
skips the mod's "Connect to a server" screen; «Почати гру» goes straight to the game's new game / load page.
"""
import concurrent.futures, glob, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
WORK = os.environ.get('COOP_WORK', os.path.join(GAME, 'assets', 'coop-build'))
DEST = os.path.join(GAME, 'assets', 'coop')
REPO, COMMIT = 'https://github.com/Tornamic/CoopAndreas', '118bb370292ce3cd455f22c48c179c219c0a9c68'
SRC = os.path.join(WORK, 'src')
XWIN = os.path.join(WORK, 'xwin')
OUT = os.path.join(WORK, 'out')
LLVM = os.environ.get('LLVM_BIN', '/opt/homebrew/opt/llvm/bin')
CC = os.path.join(LLVM, 'clang-cl')
# brew's lld, unversioned or the newest versioned keg (brew moved it to lld@22 in 11-2026)
LINK = os.environ.get('LLD_LINK') or next((x for x in ['/opt/homebrew/opt/lld/bin/lld-link'] + sorted(glob.glob('/opt/homebrew/opt/lld@*/bin/lld-link'), reverse=True)
                                         if os.path.exists(x)), '/opt/homebrew/opt/lld/bin/lld-link')
LIB = os.path.join(LLVM, 'llvm-lib')
RC = os.path.join(LLVM, 'llvm-rc')

# compat/: corecrt_math_defines.h, which the splat's older UCRT lacks.
COMPAT = os.path.join(WORK, 'compat')
SYS_INC = [COMPAT, f'{XWIN}/crt/include', f'{XWIN}/sdk/include/ucrt', f'{XWIN}/sdk/include/um', f'{XWIN}/sdk/include/shared']
LIB_DIRS = [f'{XWIN}/crt/lib/x86', f'{XWIN}/sdk/lib/um/x86', f'{XWIN}/sdk/lib/ucrt/x86']
BASE = ['--target=i686-pc-windows-msvc', '/nologo', '/Brepro', '/MT', '/O2', '/EHsc', '/GR', '/W0', '/utf-8', '/Zc:__cplusplus',
        '-fms-compatibility', '-fms-extensions', '-Wno-everything', '/DNDEBUG', '/DWIN32', '/D_WINDOWS']
BASE += [f'/imsvc{d}' for d in SYS_INC]


def p(*parts): return os.path.join(SRC, *parts)


def files(*patterns):
    out = []
    for pat in patterns: out += sorted(glob.glob(p(pat), recursive=True))
    return out


def targets():
    psdk = [p('third_party/plugin-sdk/shared'), p('third_party/plugin-sdk/shared/game'), p('third_party/plugin-sdk/shared/dxsdk'),
            p('third_party/plugin-sdk/plugin_sa'), p('third_party/plugin-sdk/plugin_sa/game_sa')]
    # Mirrors src/xmake.lua (enet, plugin_sa, discordrpc static; client; server); the mod's eax.dll proxy is not built.
    return {
        'enet': dict(kind='lib', src=files('third_party/enet/*.c'), inc=[p('third_party/enet'), p('third_party')], defs=[], fi=None),
        'plugin_sa': dict(kind='lib', src=files('third_party/plugin-sdk/plugin_sa/**/*.cpp', 'third_party/plugin-sdk/shared/**/*.cpp'),
            inc=[p('third_party/plugin-sdk/plugin_sa/game_sa'), p('third_party/plugin-sdk/plugin_sa/game_sa/rw')] + psdk,
            defs=['GTASA', 'PLUGIN_SGV_10US', 'RW'], fi='plugin_sa.h'),
        'discordrpc': dict(kind='lib', src=files('third_party/DiscordRPC/SDK/src/*.cpp'), inc=[p('third_party/DiscordRPC/SDK/include')], defs=[], fi=None),
        'client': dict(kind='dll', name='CoopAndreasSA.dll',
            src=files('client/src/*.cpp', 'client/src/Commands/*.cpp', 'client/src/Commands/Commands/*.cpp', 'client/src/game_sa/*.cpp',
                      'client/src/Hooks/*.cpp', 'client/src/PacketHandlers/*.cpp', 'client/src/Debug/*.cpp', 'client/src/UI/*.cpp',
                      'third_party/imgui/**/*.cpp'),
            inc=[p('client/src'), p('shared'), p('third_party'), p('third_party/DiscordRPC/SDK/include'), p('third_party/imgui')] + psdk,
            defs=['COOP_CLIENT', 'NOMINMAX', '_CRT_SECURE_NO_WARNINGS', '_CRT_NON_CONFORMING_SWPRINTFS', '_USE_MATH_DEFINES',
                  '_SILENCE_CXX17_CODECVT_HEADER_DEPRECATION_WARNING', 'GTASA', 'PLUGIN_SGV_10US', 'RW'],
            fi='stdafx.h', rc='client/version.rc', deps=['plugin_sa', 'enet', 'discordrpc'],
            libs=['kernel32', 'user32', 'ws2_32', 'winmm', 'Advapi32', 'd3dx9', 'd3d9', 'shell32', 'ole32', 'gdi32', 'winhttp', 'dbghelp', 'psapi', 'iphlpapi'],
            libdirs=[p('third_party/plugin-sdk/shared/bass'), p('third_party/plugin-sdk/shared/dxsdk')],
            ldflags=['/delayload:winhttp.dll', 'delayimp.lib']),
        'server': dict(kind='exe', name='server.exe',
            src=files('server/src/**/*.cpp', 'third_party/INIReader/cpp/INIReader.cpp', 'third_party/INIReader/ini.c'),
            inc=[p('server/src'), p('shared'), p('third_party')] + psdk,
            defs=['COOP_SERVER', 'NOMINMAX', 'GTASA', '_CRT_SECURE_NO_WARNINGS', '_CONSOLE'], fi='stdafx.h', rc='server/version.rc',
            deps=['enet'], libs=['kernel32', 'user32', 'ws2_32', 'winmm', 'advapi32'], subsystem='CONSOLE'),
        'loader': dict(kind='dll', name='CoopAndreasLoader.asi', src=[os.path.join(HERE, 'coop-loader.c')], inc=[], defs=[], fi=None,
            libs=['kernel32', 'user32']),
        'host': dict(kind='exe', name='coop-host.exe', src=[os.path.join(HERE, 'coop-host.c')], inc=[], defs=[], fi=None,
            libs=['kernel32', 'user32']),
    }


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode: raise RuntimeError(' '.join(cmd[:3]) + '\n' + r.stdout + r.stderr)


def fetch():
    if not os.path.isdir(SRC):
        os.makedirs(WORK, exist_ok=True)
        run(['git', 'clone', '-q', REPO, SRC])
    if subprocess.run(['git', '-C', SRC, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip() != COMMIT:
        run(['git', '-C', SRC, 'fetch', '-q', 'origin', COMMIT])
        run(['git', '-C', SRC, 'checkout', '-q', '--force', COMMIT])
    for name in ('clang-cl.patch', 'alter-space.patch'):
        patch = os.path.join(HERE, name)
        if subprocess.run(['git', '-C', SRC, 'apply', '--reverse', '--check', patch], capture_output=True).returncode:
            run(['git', '-C', SRC, 'apply', patch])
    os.makedirs(COMPAT, exist_ok=True)
    shutil.copy(os.path.join(HERE, 'corecrt_math_defines.h'), COMPAT)
    if not os.path.isdir(XWIN): sys.exit(f'no MSVC/SDK splat in {XWIN}: see the xwin line at the top of this file')


def compile_one(t, src, objdir):
    obj = os.path.join(objdir, os.path.basename(os.path.dirname(src)) + '__' + os.path.basename(src) + '.obj') \
        if not src.startswith(SRC) else os.path.join(objdir, os.path.relpath(src, SRC).replace('/', '__') + '.obj')
    if os.path.exists(obj) and os.path.getmtime(obj) > os.path.getmtime(src): return obj
    cmd = [CC] + BASE + (['/std:c++17'] if not src.endswith('.c') else []) + [f'/I{d}' for d in t['inc']] + [f'/D{d}' for d in t['defs']]
    if t['fi'] and not src.endswith('.c'): cmd.append(f'/FI{t["fi"]}')
    # "--": macOS paths start with "/" and clang-cl would read them as options
    run(cmd + ['/c', f'/Fo{obj}', '--', src])
    return obj


def build(name, all_targets, done):
    if name in done: return
    t = all_targets[name]
    for d in t.get('deps', []): build(d, all_targets, done)
    objdir = os.path.join(OUT, 'obj', name); os.makedirs(objdir, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as ex:
        objs = list(ex.map(lambda s: compile_one(t, s, objdir), t['src']))
    if t.get('rc'):
        res = os.path.join(objdir, 'version.res')
        run([RC, '/nologo', '/I.', *[f'/I{d}' for d in SYS_INC], '/fo', res, os.path.basename(t['rc'])], cwd=os.path.dirname(p(t['rc'])))
        objs.append(res)
    if t['kind'] == 'lib':
        run([LIB, '/nologo', f'/out:{OUT}/{name}.lib', *objs])
    else:
        # /Brepro: no link timestamp, so a rebuild gives the same bytes and the deploy does not re-upload them
        cmd = [LINK, '/nologo', '/Brepro', '/machine:x86', '/opt:ref', f'/out:{OUT}/{t["name"]}', *objs, *[f'{OUT}/{d}.lib' for d in t.get('deps', [])],
               *[f'/libpath:{d}' for d in LIB_DIRS + t.get('libdirs', [])], *[f'{l}.lib' for l in t['libs']], *t.get('ldflags', [])]
        cmd += ['/dll'] if t['kind'] == 'dll' else [f'/subsystem:{t.get("subsystem", "WINDOWS")}']
        run(cmd)
        print('built', t['name'])
    done.add(name)


def server_linux():
    """The CoopAndreas server for Linux (its xmake target says TODO): the same sources with zig's clang for i686 musl,
    static. coop/linux/windows.h only lets the shared client headers compile (see there); -fdelayed-template-parsing
    accepts the MSVC-style templates; enet's unix backend with the usual POSIX switches."""
    lnx, obj = os.path.join(HERE, 'linux'), os.path.join(OUT, 'obj', 'server-linux')
    os.makedirs(obj, exist_ok=True)
    target = ['-target', 'x86-linux-musl', '-O2']
    enet = ['-DHAS_SOCKLEN_T=1', '-DHAS_POLL=1', '-DHAS_FCNTL=1', '-DHAS_INET_PTON=1', '-DHAS_INET_NTOP=1', '-DHAS_MSGHDR_FLAGS=1',
            '-DHAS_GETADDRINFO=1', '-DHAS_GETNAMEINFO=1', '-include', os.path.join(lnx, 'pre.h'),
            f'-I{p("third_party/enet")}', f'-I{p("third_party/enet/include")}', f'-I{p("third_party")}']
    psdk = [p('third_party/plugin-sdk/shared'), p('third_party/plugin-sdk/shared/game'), p('third_party/plugin-sdk/plugin_sa'),
            p('third_party/plugin-sdk/plugin_sa/game_sa')]
    cxx = ['-std=c++17', '-D_M_IX86=600', '-D_X86_', '-fdelayed-template-parsing', '-fms-extensions', '-Wno-everything',
           '-DCOOP_SERVER', '-DNOMINMAX', '-DGTASA', '-DPLUGIN_SGV_10US', '-DRW', f'-I{lnx}', '-include', os.path.join(lnx, 'windows.h'),
           '-include', 'stdafx.h', f'-I{p("server/src")}', f'-I{p("shared")}', f'-I{p("third_party")}', *[f'-I{d}' for d in psdk]]
    jobs = [(['zig', 'cc', *target, *enet], f) for f in files('third_party/enet/*.c', 'third_party/INIReader/ini.c')]
    jobs.append((['zig', 'cc', *target], os.path.join(lnx, 'unbuffered.c')))
    jobs += [(['zig', 'c++', *target, *cxx], f) for f in files('server/src/**/*.cpp', 'third_party/INIReader/cpp/INIReader.cpp')]
    def one(job):
        cmd, src = job
        o = os.path.join(obj, os.path.relpath(src, SRC if src.startswith(SRC) else HERE).replace('/', '__') + '.o')
        if not (os.path.exists(o) and os.path.getmtime(o) > os.path.getmtime(src)):
            run(cmd + ['-c', src, '-o', o])
        return o
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as ex:
        objs = list(ex.map(one, jobs))
    dest = os.path.join(GAME, 'assets', 'coop-server')
    os.makedirs(dest, exist_ok=True)
    run(['zig', 'c++', *target, '-static', '-s', *objs, '-o', os.path.join(dest, 'coop-server')])
    print('built assets/coop-server/coop-server')


def install():
    if os.path.isdir(DEST): shutil.rmtree(DEST)
    os.makedirs(os.path.join(DEST, 'CoopAndreas'))
    for f in ['CoopAndreasSA.dll', 'server.exe', 'CoopAndreasLoader.asi', 'coop-host.exe']:
        shutil.copy2(os.path.join(OUT, f), DEST)
    for f in ['main.scm', 'script.img']:
        shutil.copy2(p('scm', f), os.path.join(DEST, 'CoopAndreas', f))
    print('assets/coop ready')


if __name__ == '__main__':
    if sys.argv[1:] == ['server-linux']:
        fetch(); server_linux(); sys.exit(0)
    fetch()
    all_targets, done = targets(), set()
    for n in ['client', 'server', 'loader', 'host']: build(n, all_targets, done)
    install()
