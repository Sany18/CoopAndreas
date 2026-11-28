# CoopAndreas on AlterSpace

This branch is the source of the CoopAndreas build that AlterSpace ships with its browser port of GTA San Andreas
(alter-space.biz.ua). The port runs the original PC game on the Alter86 Windows emulator. CoopAndreas is the work of
Tornamic and others, licensed GPL-3.0 (see `LICENSE`). This branch is published to meet that license.

It is based on upstream commit `118bb370292ce3cd455f22c48c179c219c0a9c68`.

## Changes to CoopAndreas

Behaviour changes (`alterspace/alter-space.patch`, also applied to this tree):

- `CConfigLoader`: `autoconnect=true` in `coopandreas.ini` (the port's page writes it together with the server address)
  makes `CCustomMenuManager` skip the "Connect to a server" screen; "Start Game" opens the game's own new game / load page
  and the game connects as it starts.

All other changes are compile fixes only, with no change in behaviour. They let `clang-cl` (cross-compiling on macOS) build
code written for MSVC inline assembly:

- `third_party/plugin-sdk/injector/assembly.hpp`: explicit operand sizes (`dword ptr`).
- `naked` functions that had C statements: the C part was moved into a helper function, and the naked function calls it
  from pure assembly. Affected functions:
  - `COpCodeSync.cpp`
  - `CPatch.cpp`
  - `Hooks/GameHooks.cpp`
  - `Hooks/PedHooks.cpp`
  - `Hooks/ShadowHooks.cpp`
  - `Hooks/WorldHooks.cpp`
- `Hooks/VehicleHooks.cpp`: a `static` local was moved out of a naked function.
- `CDriveBy.cpp`: the callback address is pushed through a pointer variable instead of `push offset`.
- `CCrashLog.cpp`, `CRadarSync.cpp`, `CCommandTeleportPlayersToHostSafely.cpp`: type fixes that clang requires.

## Added in `alterspace/`

- `coop-loader.c` builds `CoopAndreasLoader.asi`. With `--coop` it also gives co-op saves names of their own
  (`GTASAco1.b`… instead of `GTASAsf1.b`…): a single-player save, made with the original `main.scm`, ends the game when
  loaded with the mod's. It is loaded by Ultimate ASI Loader in place of the mod's `eax.dll`
  proxy, and loads `SilentPatchSA.asi` and then `CoopAndreasSA.dll`, only when the game runs with `--coop`.
  - With the proxy, CoopAndreas initialises before SilentPatch and picks the patch set meant for a game without it.
- `coop-host.c` builds `coop-host.exe`, the host's entry point. It starts `server.exe` without a window, then
  `gta_sa.exe` with the same arguments, and stops the server when the game exits.
- `build.py` is the build script, using clang-cl, lld-link and an MSVC/SDK splat from xwin. `build.py server-linux`
  builds the server for Linux i686 (zig, static) for the port's shared worlds; `linux/` holds the headers it needs.
  - In the port's repository it sits next to these files, fetches upstream and applies the same changes as a patch.
  - `corecrt_math_defines.h` is a shim for the splat's older UCRT.
  - Outputs: `CoopAndreasSA.dll`, `server.exe`, `CoopAndreasLoader.asi`, `coop-host.exe`.
- The mod's mission script ships as compiled in this repository (`scm/main.scm`, `scm/script.img`).
