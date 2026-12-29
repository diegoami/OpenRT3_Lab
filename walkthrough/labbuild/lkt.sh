#!/bin/bash
HERE=$(cd "$(dirname "$0")"; pwd); cd "${LAB:?}"/ort3; mkdir -p out/irt out/clt; ls tests/*.cpp src/developer_menu.cpp src/hook/*.cpp src/core/*.cpp src/engine/*.cpp src/game/*.cpp src/assets/*.cpp | grep -v dump_tables | xargs -P4 -n1 $HERE/irt.sh
python3 $HERE/irfixt.py
ls out/irt/*.ll | xargs -P4 -I{} sh -c 'o=out/clt/$(basename {} .ll).o; nice clang++ --target=i686-w64-mingw32 -mno-sse -mfpmath=387 -march=pentium3 -mno-mmx -O1 -w -c {} -o $o 2>$o.err || echo FAIL {}'
llvm-objcopy --redefine-sym Block_ExtractImage=__ZN3rt318Block_ExtractImageEv out/clt/game_Commands.o 2>/dev/null
clang++ --target=i686-w64-mingw32 -static -shared -o out/rt3re_test.dll out/clt/*.o -luser32 -lgdi32 -lole32 -lversion -luuid 2>&1 | grep -v warning | tail -12; cp out/rt3re_test.dll ../lab/; ls -la --time-style=+%T out/rt3re_test.dll
