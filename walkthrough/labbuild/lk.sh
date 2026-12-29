#!/bin/bash
# lk.sh: source -> intermediate form -> calls mended -> objects -> DLL, into the copy "lab"
HERE=$(cd "$(dirname "$0")"; pwd); cd "${LAB:?}"/ort3; mkdir -p out/ir; ls src/dllmain.cpp src/harness.cpp src/drawtrace.cpp src/developer_menu.cpp src/hook/*.cpp src/core/*.cpp src/engine/*.cpp src/game/*.cpp src/assets/*.cpp | xargs -P4 -n1 $HERE/ir.sh
python3 $HERE/irfix.py; mkdir -p out/cl2
ls out/ir/*.ll | xargs -P4 -I{} sh -c 'o=out/cl2/$(basename {} .ll).o; nice clang++ --target=i686-w64-mingw32 -mno-sse -mfpmath=387 -march=pentium3 -mno-mmx -O1 -w -c {} -o $o 2>$o.err || echo FAIL {}'
llvm-objcopy --redefine-sym Block_ExtractImage=__ZN3rt318Block_ExtractImageEv out/cl2/game_Commands.o 2>/dev/null
clang++ --target=i686-w64-mingw32 -static -shared -o out/rt3re.dll out/cl2/*.o -luser32 -lgdi32 -lole32 -lversion -luuid 2>&1 | grep -v warning | tail -8; cp out/rt3re.dll ../lab/; ls -la --time-style=+%T out/rt3re.dll
