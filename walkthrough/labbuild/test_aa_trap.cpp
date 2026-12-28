#include "../lab/trap.h"
LabTrap* LabTrap::top = nullptr;
static EXCEPTION_RECORD g_rec; static CONTEXT g_ctx; static EXCEPTION_POINTERS g_ptr = { &g_rec, &g_ctx };
unsigned long LabTrap_Code() { return g_rec.ExceptionCode; }
EXCEPTION_POINTERS* LabTrap_Info() { return &g_ptr; }
static __attribute__((noinline)) void Back() { LabTrap* t = LabTrap::top; LabTrap::top = t->up; __builtin_longjmp(t->buf, 1); }
static LONG CALLBACK Handler(EXCEPTION_POINTERS* p) {
    if (!LabTrap::top || !(p->ExceptionRecord->ExceptionCode & 0x80000000)) return EXCEPTION_CONTINUE_SEARCH;
    g_rec = *p->ExceptionRecord; g_ctx = *p->ContextRecord;
    p->ContextRecord->Esp = (p->ContextRecord->Esp - 0x200) & ~15u; p->ContextRecord->Eip = (DWORD)(void*)&Back; p->ContextRecord->EFlags &= ~0x400u;
    return EXCEPTION_CONTINUE_EXECUTION;
}
LabTrap::LabTrap() : up(top) { static void* once = AddVectoredExceptionHandler(1, Handler); (void)once; top = this; }
