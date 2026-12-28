# Building OpenRT3 under Linux with clang

The fork is written for Microsoft's compiler. These scripts build it with clang and mingw-w64 and run it under Wine.
`LAB` is a folder with a copy of the sources in `ort3/` (with the two files made from the player's own RT3.exe) and copies of the game.

What clang does otherwise, and what the build does about it (all between the compiler's two halves, the sources stay):

1. A call written with another calling convention than the function has is "never reached" for clang, and everything after it is cut away. `irfix.py` hides the callee (38 places).
2. In a piece of machine code with a call clang does not know which registers the call uses. `irfix.py` says so (264 places).
3. `(float)((double)a + b)` is made an addition without rounding on the x87. `irfix.py` puts a fence at every rounding, and `-ffp-eval-method=double` reckons as Microsoft's compiler does.
4. A text that ends in "%%" is read one byte past its zero, as in the original. The texts need zeros behind them.

`lk.sh` builds the DLL, `lkt.sh` the fork's tests, `dtallt.py` runs them one small lot after the other, `dt2.sh` one of them, `sym.py` names an address of the DLL.
