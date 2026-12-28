# Building OpenRT3 under Linux with clang

The fork is written for Microsoft's compiler. These scripts build it with clang and mingw-w64 and run it under Wine.
The constants (`rdata.inc`) and the texts must come from the program the fork was rebuilt from, see `../mirror.md`.
`LAB` is a folder with a copy of the sources in `ort3/` (with the two files made from the player's own RT3.exe) and copies of the game.

What clang does otherwise, and what the build does about it (all between the compiler's two halves, the sources stay):

1. A call written with another calling convention than the function has is "never reached" for clang, and everything after it is cut away. `irfix.py` hides the callee (38 places).
2. In a piece of machine code with a call clang does not know which registers the call uses. `irfix.py` says so (264 places).
3. A whole number made a `float` is not rounded either, and `(float)((double)a + b)` is made an addition without rounding on the x87. `irfix.py` puts a fence at every rounding, and `-ffp-eval-method=double` reckons as Microsoft's compiler does.
4. clang looks into a called function: it drops a value the function does not read, and assumes what it will answer. Where a function may be replaced at run time, as here, that is wrong. `irfix.py` marks every function as replaceable (43 tests).
5. A text that ends in "%%" is read one byte past its zero, as in the original. The texts need zeros behind them.

`lk.sh` builds the DLL, `lkt.sh` the fork's tests, `dtallt.py` runs them one small lot after the other, `dt2.sh` one of them, `sym.py` names an address of the DLL.

For the tests: clang has no `__try` for functions with machine code in them on this target. `trap.h` and `test_aa_trap.cpp` stand in for it (`lab/trap.h` and `tests/` in the copy; `__try` and `__except` are renamed `LAB_TRY` and `LAB_EXCEPT` there).
The texts built into the program are to be dumped with **no language file loaded**: there are 142 in English, all others come from the language file. The result of the tests is in `../mirror.md`.
