/* rt3inj.exe <dll>[+<dll>...] <RT3.exe> [game arguments]: starts the game with those DLLs loaded first. */
#include <windows.h>
#include <stdio.h>
#include <string.h>
int main(int c, char **v) {
    if (c < 3) { puts("rt3inj a.dll+b.dll RT3.exe [args]"); return 2; }
    char cmd[2000] = ""; for (int i = 2; i < c; i++) { strcat(cmd, v[i]); strcat(cmd, " "); }
    STARTUPINFOA si = { sizeof si }; PROCESS_INFORMATION pi;
    if (!CreateProcessA(v[2], cmd, 0, 0, FALSE, CREATE_SUSPENDED, 0, 0, &si, &pi)) { printf("cannot start %s: %lu\n", v[2], GetLastError()); return 1; }
    for (char *d = strtok(v[1], "+"); d; d = strtok(0, "+")) {
        char full[MAX_PATH]; GetFullPathNameA(d, MAX_PATH, full, 0);
        void *m = VirtualAllocEx(pi.hProcess, 0, MAX_PATH, MEM_COMMIT, PAGE_READWRITE);
        WriteProcessMemory(pi.hProcess, m, full, strlen(full) + 1, 0);
        HANDLE t = CreateRemoteThread(pi.hProcess, 0, 0, (LPTHREAD_START_ROUTINE)GetProcAddress(GetModuleHandleA("kernel32"), "LoadLibraryA"), m, 0, 0);
        DWORD r = 0; WaitForSingleObject(t, INFINITE); GetExitCodeThread(t, &r); printf("%s -> %lx\n", full, r); fflush(stdout);
        if (!r) { TerminateProcess(pi.hProcess, 1); return 1; }
    }
    ResumeThread(pi.hThread);
    WaitForSingleObject(pi.hProcess, INFINITE);
    DWORD e; GetExitCodeProcess(pi.hProcess, &e); printf("exit %lx\n", e); return (int)e;
}
