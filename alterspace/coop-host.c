/* AlterSpace co-op host launcher for the GTA San Andreas port.
 * Starts the CoopAndreas server (server.exe, headless) and then gta_sa.exe with this launcher's own arguments
 * (`--coop -id <id> -serial <key>`), waits for the game and stops the server when the game exits. Waiting keeps the
 * launcher alive until the game has claimed the screen, so the session is handed to the game, not to the server. */
#include <windows.h>
#include <string.h>

static const char *args_after_exe(const char *cmd)
{
    if (*cmd == '"') { cmd = strchr(cmd + 1, '"'); cmd = cmd ? cmd + 1 : ""; }
    else while (*cmd && *cmd != ' ') cmd++;
    while (*cmd == ' ') cmd++;
    return cmd;
}

static BOOL start(char *cmdline, DWORD flags, PROCESS_INFORMATION *pi)
{
    STARTUPINFOA si;
    ZeroMemory(&si, sizeof si);
    si.cb = sizeof si;
    return CreateProcessA(NULL, cmdline, NULL, NULL, FALSE, flags, NULL, NULL, &si, pi);
}

int WINAPI WinMain(HINSTANCE inst, HINSTANCE prev, LPSTR unused, int show)
{
    static char game[2048], server[] = "server.exe";
    PROCESS_INFORMATION srv, gta;

    if (!start(server, CREATE_NO_WINDOW, &srv)) {
        MessageBoxA(NULL, "Failed to start server.exe", "AlterSpace co-op", MB_OK | MB_ICONERROR);
        return 1;
    }
    lstrcpynA(game, "gta_sa.exe ", sizeof game);
    lstrcatA(game, args_after_exe(GetCommandLineA()));
    if (!start(game, 0, &gta)) {
        TerminateProcess(srv.hProcess, 0);
        MessageBoxA(NULL, "Failed to start gta_sa.exe", "AlterSpace co-op", MB_OK | MB_ICONERROR);
        return 1;
    }
    WaitForSingleObject(gta.hProcess, INFINITE);
    TerminateProcess(srv.hProcess, 0);
    return 0;
}
