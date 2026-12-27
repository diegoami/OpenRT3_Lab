#!/bin/bash
# build.sh <game folder>...: builds the two programs and puts them beside the game copies
cd "$(dirname "$0")"; o=../out/walk; mkdir -p $o
i686-w64-mingw32-gcc -O1 -Wall -shared -static -o $o/rt3drv.dll rt3drv.c -lws2_32 && i686-w64-mingw32-gcc -O1 -static -o $o/rt3inj.exe rt3inj.c || exit 1
for g in "$@"; do cp $o/rt3drv.dll $o/rt3inj.exe "$g/"; done
