/* AlterSpace: loads CoopAndreas into GTA San Andreas when the game runs with --coop.
 * Replaces the mod's eax.dll proxy: the port's Ultimate ASI Loader loads this .asi with the other plugins, and the
 * game keeps its own eax.dll. CoopAndreas picks its patch set by GetModuleHandle("SilentPatchSA.asi") when it
 * initialises, so SilentPatch is loaded first (it initialises in DllMain and exports no InitializeASI; the ASI
 * loader's own later LoadLibrary of it returns the same module). */
#include <windows.h>
#include <string.h>

BOOL WINAPI DllMain(HINSTANCE inst, DWORD reason, LPVOID reserved)
{
    if (reason != DLL_PROCESS_ATTACH || !strstr(GetCommandLineA(), "--coop"))
        return TRUE;
    DisableThreadLibraryCalls(inst);
    LoadLibraryA("SilentPatchSA.asi");
    if (!LoadLibraryA("CoopAndreasSA.dll")) {
        char msg[96];
        wsprintfA(msg, "Failed to load CoopAndreasSA.dll (error %lu).", GetLastError());
        MessageBoxA(NULL, msg, "AlterSpace co-op", MB_OK | MB_ICONERROR);
    }
    return TRUE;
}
