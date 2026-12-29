#!/bin/bash
cd "${LAB:?}"/ort3; f=$1; o=out/ir/$(echo ${f#src/} | tr / _ | sed 's/cpp$/ll/')
nice clang++ --target=i686-w64-mingw32 -fms-extensions -fasm-blocks -mno-sse -mfpmath=387 -march=pentium3 -mno-mmx -O1 -Xclang -disable-llvm-passes -fno-strict-aliasing -ffp-eval-method=double -ffp-contract=off -fwrapv -fno-delete-null-pointer-checks -std=c++17 -w -Isrc -Iout/gen -D_CRT_SECURE_NO_WARNINGS -S -emit-llvm $f -o $o 2>/dev/null
