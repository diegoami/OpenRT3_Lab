#!/bin/bash
cd "${LAB:?}"/ort3; f=$1; o=out/irt/$(echo ${f#src/} | tr / _ | sed 's/cpp$/ll/')
TRY=(); case $f in tests/test_ui.cpp|tests/test_stream.cpp|src/*) ;; tests/*) TRY=('-D__try=if(1)' '-D__except(x)=else if(0)');; esac
nice clang++ --target=i686-w64-mingw32 -fms-extensions -fasm-blocks -mno-sse -mfpmath=387 -march=pentium3 -mno-mmx -O1 -Xclang -disable-llvm-passes -fno-strict-aliasing -ffp-eval-method=double -ffp-contract=off -fwrapv -fno-delete-null-pointer-checks -std=c++17 -w -Isrc -Iout/gen -D_CRT_SECURE_NO_WARNINGS -DRT3_DIFFTESTS "${TRY[@]}" -S -emit-llvm $f -o $o 2>out/irt/$(echo ${f#src/} | tr / _).err || echo "FAIL $f"
