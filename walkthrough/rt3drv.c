/* rt3drv.dll: a remote control for a running Railroad Tycoon 3 (1.05 / 1.06, unpacked exe).
 *
 * Loaded into the game by rt3inj.exe, alone or beside OpenRT3's rt3re.dll. It listens on
 * 127.0.0.1:<RT3DRV_PORT, 7300> and works one text command at a time, on the game's own
 * thread between two frames, so a script outside (rt3.py) can read the game's memory, call
 * its functions with plain numbers and let it run a given number of frames.
 *
 *   r <addr> <len>              memory, as hex
 *   w <addr> <hex>              writes memory
 *   alloc <len>                 zeroed memory in the game's process, its address
 *   call <addr> <f|s> <i|f|v> <hex word>...   a call: f takes the first two words in ECX and
 *                               EDX, s all of them on the stack; answers EAX or ST0
 *   calle <addr> <eax> <ecx> <edx> <esi> <edi> <ebx> <hex word>...   a call with registers
 *   each <list> <off> <len>...  number and bytes of every object of a list (its pointer's place)
 *   run <n> [ms]                n frames (ms of game clock each); the answer comes after them
 *   free <0|1>                  1: the game runs by itself between commands
 *   ms <n>                      sets the game's clock
 *   mouse <x> <y>               the cursor the game sees, in the window's pixels
 *   post <msg> <wparam> <lparam>   a window message
 *   info                        frame, modal passes, window, fault count
 *
 * This file is the author's own work; the addresses are places in the program image. */
#include <winsock2.h>
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef int (__fastcall *FrameFn)(void *);
typedef void *(__fastcall *EventFn)(void *, int, void *);

static FrameFn g_frame_fn;
static EventFn g_event_fn;
static SOCKET g_listen = INVALID_SOCKET, g_conn = INVALID_SOCKET;
static volatile LONG g_ms = 1000000;
static long g_frames, g_modal;
static int g_free = 0, g_step = 33, g_faults;
static long g_run_left = -1;   /* >=0: a `run` is under way */
static int g_mx = 400, g_my = 300;
static char g_buf[1 << 20];
static int g_len;
static FILE *g_log;

static void logf_(const char *f, ...) {
    va_list a; va_start(a, f);
    if (g_log) { vfprintf(g_log, f, a); fputc('\n', g_log); fflush(g_log); }
    va_end(a);
}

/* ---- the game's clocks and mouse, given by us ---- */
/* A loop inside one frame that waits for the clock must see it move: 1 ms every 2000 looks. */
static int g_looks;
static void looked(void) { if (++g_looks >= 2000) { g_looks = 0; g_ms++; } }
static DWORD WINAPI f_tick(void) { looked(); return (DWORD)g_ms; }
static BOOL WINAPI f_qpc(LARGE_INTEGER *c) { looked(); c->QuadPart = (LONGLONG)g_ms * 1000; return TRUE; }
static BOOL WINAPI f_qpf(LARGE_INTEGER *c) { c->QuadPart = 1000000; return TRUE; }
static HWND g_win;
static BOOL CALLBACK enumw(HWND w, LPARAM l) {
    DWORD p; GetWindowThreadProcessId(w, &p);
    if (p == GetCurrentProcessId() && IsWindowVisible(w)) { g_win = w; return FALSE; }
    return TRUE;
}
static HWND win(void) { if (!g_win || !IsWindow(g_win)) EnumWindows(enumw, 0); return g_win; }
static BOOL WINAPI f_cursor(POINT *p) { p->x = g_mx; p->y = g_my; if (win()) ClientToScreen(win(), p); return TRUE; }
static BOOL WINAPI f_setcursor(int x, int y) { return TRUE; }
static BOOL WINAPI f_keys(BYTE *k) { memset(k, 0, 256); return TRUE; }
static HWND WINAPI f_fore(void) { return win(); }

static void put(uint32_t a, const void *d, int n) {
    DWORD o; VirtualProtect((void *)a, n, PAGE_EXECUTE_READWRITE, &o);
    memcpy((void *)a, d, n); VirtualProtect((void *)a, n, o, &o);
    FlushInstructionCache(GetCurrentProcess(), (void *)a, n);
}
static void slot(uint32_t a, void *f) { put(a, &f, 4); }
static void clocks(void) {
    slot(0x5c8068, f_tick); slot(0x5c81e0, f_qpc); slot(0x5c81dc, f_qpf);
    slot(0x5c8270, f_cursor); slot(0x5c8264, f_setcursor); slot(0x5c8280, f_keys); slot(0x5c8284, f_fore);
}

/* ---- calls into the game, a fault caught ---- */
volatile int g_incall; uint32_t g_sesp, g_sebp; static uint32_t g_fault[3];
void landing(void);
uint32_t c_fn, c_eax, c_ecx, c_edx, c_esi, c_edi, c_ebx, c_n, c_isf, c_out; const uint32_t *c_st; double c_f;
static LONG CALLBACK veh(EXCEPTION_POINTERS *e) {
    DWORD c = e->ExceptionRecord->ExceptionCode;
    if (c != EXCEPTION_ACCESS_VIOLATION && c != EXCEPTION_ILLEGAL_INSTRUCTION && c != EXCEPTION_INT_DIVIDE_BY_ZERO && c != EXCEPTION_PRIV_INSTRUCTION) return EXCEPTION_CONTINUE_SEARCH;
    g_fault[0] = c; g_fault[1] = (uint32_t)(uintptr_t)e->ExceptionRecord->ExceptionAddress; g_fault[2] = (uint32_t)e->ExceptionRecord->ExceptionInformation[1];
    if (g_faults++ < 50) {
        char line[600] = ""; uint32_t *s = (uint32_t *)e->ContextRecord->Esp; int n = 0;
        for (int i = 0; i < 400 && n < 20; i++) { if (IsBadReadPtr(s + i, 4)) break; if (s[i] > 0x401000 && s[i] < 0x5c7000) { n++; sprintf(line + strlen(line), " %x", s[i]); } }
        logf_("fault %lx at %x addr %x incall %d stack%s", c, g_fault[1], g_fault[2], g_incall, line);
    }
    if (!g_incall) return EXCEPTION_CONTINUE_SEARCH;
    g_incall = 2;
    e->ContextRecord->Esp = g_sesp; e->ContextRecord->Ebp = g_sebp; e->ContextRecord->Eip = (DWORD)(uintptr_t)landing;
    return EXCEPTION_CONTINUE_EXECUTION;
}
void docall(void);
/* A routine that returns a float leaves it on the floating-point stack; unread ones would pile up and spoil later sums. */
static void clean_fpu(void) { uint16_t v; __asm__ volatile("fnstcw %0" : "=m"(v)); __asm__ volatile("fninit\n fldcw %0" : : "m"(v)); }
__asm__(
".globl _docall\n_docall:\n push %ebp\n push %ebx\n push %esi\n push %edi\n mov %esp, _g_sesp\n mov %ebp, _g_sebp\n"
" mov _c_n, %ecx\n mov _c_st, %esi\n1: test %ecx, %ecx\n jz 2f\n dec %ecx\n push (%esi,%ecx,4)\n jmp 1b\n2:\n"
" mov _c_ecx, %ecx\n mov _c_edx, %edx\n mov _c_esi, %esi\n mov _c_edi, %edi\n mov _c_ebx, %ebx\n mov _c_eax, %eax\n call *_c_fn\n"
" mov _g_sesp, %esp\n mov %eax, _c_out\n cmpl $0, _c_isf\n je 3f\n fstpl _c_f\n3:\n"
".globl _landing\n_landing:\n pop %edi\n pop %esi\n pop %ebx\n pop %ebp\n ret\n");

/* The program here and there reads memory it never wrote. So that the same call gives the same result, fresh heap
 * blocks and the stack below a call start as zeros. */
static __attribute__((noinline)) void clean_stack(void) { volatile char b[0x18000]; for (int i = 0; i < (int)sizeof b; i += 4) *(volatile int *)(b + i) = 0; }
static uint8_t *g_malloc_body;
static void *__cdecl zero_malloc(size_t n) { void *p = ((void *(__cdecl *)(size_t))(void *)g_malloc_body)(n); if (p) memset(p, 0, n); return p; }
static void zero_heap(void) {
    uint8_t *m = (uint8_t *)0x5a125d; uint8_t j[6] = { 0xe9, 0, 0, 0, 0, 0x90 }; int32_t d;
    if (m[0] != 0xff || m[1] != 0x35) { logf_("heap left as it is"); return; }      /* push [abs], six bytes */
    g_malloc_body = VirtualAlloc(0, 32, MEM_COMMIT, PAGE_EXECUTE_READWRITE);
    memcpy(g_malloc_body, m, 6); g_malloc_body[6] = 0xe9; d = (int32_t)((m + 6) - (g_malloc_body + 11)); memcpy(g_malloc_body + 7, &d, 4);
    d = (int32_t)((uint8_t *)zero_malloc - (m + 5)); memcpy(j + 1, &d, 4); put((uint32_t)(uintptr_t)m, j, 6);
}

/* ---- the wire ---- */
static void reply(const char *f, ...) {
    static char out[1 << 20]; va_list a; va_start(a, f); int n = vsnprintf(out, sizeof out - 2, f, a); va_end(a);
    out[n++] = '\n'; int s = 0; int tries = 0;
    while (s < n && g_conn != INVALID_SOCKET) {
        int k = send(g_conn, out + s, n - s, 0);
        if (k > 0) { s += k; continue; }
        if (WSAGetLastError() == WSAEWOULDBLOCK && tries++ < 5000) { Sleep(1); continue; }
        closesocket(g_conn); g_conn = INVALID_SOCKET;
    }
}
static int modal_now;
static void command(char *l) {
    char *t[128]; int n = 0;
    for (char *p = strtok(l, " \r\n"); p && n < 128; p = strtok(NULL, " \r\n")) t[n++] = p;
    if (!n) return;
#define H(i) ((uint32_t)strtoul(t[i], 0, 16))
    if (!strcmp(t[0], "r") && n > 2) {
        uint32_t a = H(1), len = atoi(t[2]); static char hex[600000];
        if (len > 290000) len = 290000;
        if (IsBadReadPtr((void *)a, len)) { reply("! unreadable"); return; }
        static const char d[] = "0123456789abcdef";
        for (uint32_t i = 0; i < len; i++) { uint8_t b = ((uint8_t *)a)[i]; hex[2 * i] = d[b >> 4]; hex[2 * i + 1] = d[b & 15]; }
        hex[2 * len] = 0; reply("%s", hex);
    } else if (!strcmp(t[0], "each") && n > 3) {
        /* every object of a list: its number and some of its bytes */
        void *c = *(void **)H(1); static char o[1000000]; int k = 0; static const char d[] = "0123456789abcdef";
        int cnt = c ? ((int (__fastcall *)(void *))0x517cf0)(c) : 0;
        for (int i = 0; i < cnt && k < 980000; i++) {
            uint32_t id = ((uint32_t (__fastcall *)(void *, int, uint32_t, int))0x518380)(c, 0, i, 0);
            uint8_t *b = ((uint8_t *(__fastcall *)(void *, int, uint32_t))0x518140)(c, 0, id);
            k += sprintf(o + k, "%x:", id);
            for (int j = 2; j + 1 < n; j += 2) for (uint32_t a = H(j), e = a + H(j + 1); a < e; a++) { o[k++] = d[b[a] >> 4]; o[k++] = d[b[a] & 15]; }
            o[k++] = ' ';
        }
        o[k] = 0; reply("%s", o);
    } else if (!strcmp(t[0], "w") && n > 2) {
        static uint8_t b[100000]; int k = 0;
        for (char *q = t[2]; q[0] && q[1]; q += 2) { char z[3] = { q[0], q[1], 0 }; b[k++] = (uint8_t)strtoul(z, 0, 16); }
        put(H(1), b, k); reply("ok");
    } else if (!strcmp(t[0], "alloc")) {
        reply("%x", (uint32_t)(uintptr_t)VirtualAlloc(0, atoi(t[1]), MEM_COMMIT, PAGE_EXECUTE_READWRITE));
    } else if ((!strcmp(t[0], "call") && n > 3) || (!strcmp(t[0], "calle") && n > 7)) {
        uint32_t w[128]; int nw = 0, first, e = t[0][4] == 'e';
        c_eax = c_ecx = c_edx = c_esi = c_edi = c_ebx = 0; c_isf = 0; c_out = 0;
        c_fn = H(1);
        if (e) { c_eax = H(2); c_ecx = H(3); c_edx = H(4); c_esi = H(5); c_edi = H(6); c_ebx = H(7); first = 8; }
        else { c_isf = t[3][0] == 'f'; first = 4; }
        for (int i = first; i < n; i++) w[nw++] = H(i);
        const uint32_t *s = w;
        if (!e && t[2][0] == 'f') { if (nw) { c_ecx = *s++; nw--; } if (nw) { c_edx = *s++; nw--; } }
        { static uint16_t last; uint16_t v; __asm__ volatile("fnstcw %0" : "=m"(v)); if (v != last) { static int k; if (k++ < 60) logf_("call %x: fpu control %x -> %x", c_fn, last, v); last = v; } }
        c_n = nw; c_st = s; clean_stack(); clean_fpu(); g_incall = 1; docall(); clean_fpu();
        int bad = g_incall == 2; g_incall = 0;
        if (bad) reply("! fault %x at %x addr %x", g_fault[0], g_fault[1], g_fault[2]);
        else if (c_isf) reply("%.17g", c_f); else reply("%x", c_out);
    } else if (!strcmp(t[0], "run")) { g_run_left = atol(t[1]); if (n > 2) g_step = atoi(t[2]); if (g_run_left <= 0) { g_run_left = -1; reply("ok %ld", g_frames); } }
    else if (!strcmp(t[0], "free")) { g_free = atoi(t[1]); reply("ok"); }
    else if (!strcmp(t[0], "ms")) { g_looks = 0; g_ms = atol(t[1]); reply("ok"); }
    else if (!strcmp(t[0], "mouse")) { g_mx = atoi(t[1]); g_my = atoi(t[2]); reply("ok"); }
    else if (!strcmp(t[0], "post")) { PostMessageA(win(), H(1), H(2), H(3)); reply("ok"); }
    else if (!strcmp(t[0], "info")) { RECT r = {0}; if (win()) GetClientRect(win(), &r); reply("frames %ld modal %ld inmodal %d win %p %ldx%ld faults %d ms %ld", g_frames, g_modal, modal_now, win(), r.right, r.bottom, g_faults, g_ms); }
    else reply("! what is %s", t[0]);
}
/* Between two frames: commands until one lets the game go on. */
static void serve(void) {
    for (;;) {
        if (g_conn == INVALID_SOCKET) {
            SOCKET s = accept(g_listen, 0, 0);
            if (s != INVALID_SOCKET) { u_long nb = 1; int one = 1; ioctlsocket(s, FIONBIO, &nb); setsockopt(s, IPPROTO_TCP, TCP_NODELAY, (char *)&one, 4); g_conn = s; g_len = 0; logf_("client"); }
        }
        if (g_run_left >= 0) return;
        if (g_conn != INVALID_SOCKET) {
            char *nl = memchr(g_buf, '\n', g_len);
            if (!nl) {
                int k = recv(g_conn, g_buf + g_len, sizeof g_buf - g_len - 1, 0);
                if (k > 0) { g_len += k; nl = memchr(g_buf, '\n', g_len); }
                else if (k == 0 || WSAGetLastError() != WSAEWOULDBLOCK) { closesocket(g_conn); g_conn = INVALID_SOCKET; logf_("client gone"); }
            }
            if (nl) {
                static char line[1 << 20]; int m = (int)(nl - g_buf);
                memcpy(line, g_buf, m); line[m] = 0; g_len -= m + 1; memmove(g_buf, nl + 1, g_len);
                command(line); continue;
            }
        }
        if (g_free) return;
        /* held: keep the window alive for X, but the game stands still */
        Sleep(1);
    }
}
static void tick_done(void) { if (g_run_left > 0 && --g_run_left == 0) { g_run_left = -1; reply("ok %ld modal %d", g_frames, modal_now); } }
static uint16_t g_cw_frame, g_cw_call; static int g_cw_changes;
static uint16_t cw(void) { uint16_t v; __asm__ volatile("fnstcw %0" : "=m"(v)); return v; }
static int __fastcall on_frame(void *ctx) {
    { uint16_t v = cw(); if (v != g_cw_frame) { if (g_cw_changes++ < 40) logf_("frame %ld: fpu control %x -> %x", g_frames, g_cw_frame, v); g_cw_frame = v; } }
    if (!g_frames) clocks();
    modal_now = 0; serve();
    InterlockedExchangeAdd(&g_ms, g_step);
    clean_stack();
    int r = g_frame_fn(ctx);
    g_frames++; tick_done();
    return r;
}
static void *__fastcall on_event(void *in, int edx, void *out) {
    modal_now = 1; g_modal++; serve();
    InterlockedExchangeAdd(&g_ms, 33);
    void *r = g_event_fn(in, 0, out);
    tick_done();
    return r;
}
static void *site(uint32_t a, void *f) {
    void *old = (void *)(a + 5 + *(int32_t *)(a + 1)); int32_t d = (int32_t)((uintptr_t)f - (a + 5));
    put(a + 1, &d, 4); return old;
}
BOOL WINAPI DllMain(HINSTANCE h, DWORD why, LPVOID x) {
    if (why == DLL_PROCESS_ATTACH) {
        g_log = fopen("rt3drv.log", "w");
        WSADATA wd; WSAStartup(0x202, &wd);
        const char *p = getenv("RT3DRV_PORT"); int port = p ? atoi(p) : 7300, one = 1;
        struct sockaddr_in a = {0}; a.sin_family = AF_INET; a.sin_port = htons((u_short)port); a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
        g_listen = socket(AF_INET, SOCK_STREAM, 0); setsockopt(g_listen, SOL_SOCKET, SO_REUSEADDR, (char *)&one, 4);
        int b = bind(g_listen, (struct sockaddr *)&a, sizeof a), l = listen(g_listen, 1); u_long nb = 1; ioctlsocket(g_listen, FIONBIO, &nb);
        AddVectoredExceptionHandler(1, veh);
        if (!getenv("RT3DRV_KEEPHEAP")) zero_heap();
        g_frame_fn = (FrameFn)site(0x48439d, on_frame);
        g_event_fn = (EventFn)site(0x538fbe, on_event);
        logf_("rt3drv: port %d bind %d listen %d, frame %p event %p", port, b, l, g_frame_fn, g_event_fn);
    }
    return TRUE;
}
