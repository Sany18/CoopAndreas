/* AlterSpace: loads CoopAndreas into GTA San Andreas when the game runs with --coop.
 * Replaces the mod's eax.dll proxy: the port's Ultimate ASI Loader loads this .asi with the other plugins, and the
 * game keeps its own eax.dll. CoopAndreas picks its patch set by GetModuleHandle("SilentPatchSA.asi") when it
 * initialises, so SilentPatch is loaded first (it initialises in DllMain and exports no InitializeASI; the ASI
 * loader's own later LoadLibrary of it returns the same module).
 * Co-op saves are files of their own (GTASAco1.b…, single-player GTASAsf1.b…): CoopAndreas runs its own main.scm, and a
 * single-player save loaded with it ends the game (owner's report 2026-11-28). The name's prefix is one string in
 * gta_sa.exe 1.0 US (0x86D2EC, used only by CGenericGameStorage::MakeValidSaveName); it is patched only when it is
 * exactly there. */
#include <windows.h>
#include <string.h>

static void SeparateCoopSaves(void)
{
    char *name = (char *)0x86D2EC;
    static const char single[] = "GTASAsf\0%s%i.b", coop[] = "GTASAco";
    MEMORY_BASIC_INFORMATION mi;
    DWORD old;
    if (!VirtualQuery(name, &mi, sizeof mi) || mi.State != MEM_COMMIT || memcmp(name, single, sizeof single - 1))
        return;
    if (VirtualProtect(name, sizeof coop - 1, PAGE_READWRITE, &old)) {
        memcpy(name, coop, sizeof coop - 1);
        VirtualProtect(name, sizeof coop - 1, old, &old);
    }
}

BOOL WINAPI DllMain(HINSTANCE inst, DWORD reason, LPVOID reserved)
{
    if (reason != DLL_PROCESS_ATTACH || !strstr(GetCommandLineA(), "--coop"))
        return TRUE;
    DisableThreadLibraryCalls(inst);
    SeparateCoopSaves();
    LoadLibraryA("SilentPatchSA.asi");
    if (!LoadLibraryA("CoopAndreasSA.dll")) {
        char msg[96];
        wsprintfA(msg, "Failed to load CoopAndreasSA.dll (error %lu).", GetLastError());
        MessageBoxA(NULL, msg, "AlterSpace co-op", MB_OK | MB_ICONERROR);
    }
    return TRUE;
}
