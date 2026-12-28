// __try / __except for clang on i686-w64-mingw32, for the tests only: a fault goes to a vectored handler, which
// continues the thread in a jump back to the block.
#pragma once
#include <windows.h>
struct LabTrap { void* buf[8]; LabTrap* up; static LabTrap* top; LabTrap(); ~LabTrap() { if (top == this) top = up; } };
extern "C" int LabTrap_Hit();
unsigned long LabTrap_Code(); EXCEPTION_POINTERS* LabTrap_Info();
#undef GetExceptionCode
#undef GetExceptionInformation
#define GetExceptionCode() LabTrap_Code()
#define GetExceptionInformation() LabTrap_Info()
#define LAB_TRY if (LabTrap labTrap; __builtin_setjmp(labTrap.buf) == 0)
#define LAB_EXCEPT(...) else if (((void)(__VA_ARGS__), true))
