#!/bin/bash
# setup.sh <folder of the original 1.05>: makes $LAB ready: two copies of the original, a and b, and one for OpenRT3, lab.
# $LAB/prefix has to be there already: a Wine folder in which the game runs (wine-rt3.tar.gz).
set -e; HERE=$(cd "$(dirname "$0")"; pwd); game=$(cd "$1"; pwd); mkdir -p "${LAB:?}/saves"; [ -d $LAB/prefix/drive_c ] || { echo "no Wine folder at $LAB/prefix"; exit 1; }
d=$LAB/prefix/dosdevices; mkdir -p $d; rm -f $d/com* $d/z: $d/c:; ln -s ../drive_c $d/c:; ln -s / $d/z:          # Wine's drives: the archive may have lost these links
for c in a b lab; do
  [ -d $LAB/$c ] || cp -al "$game" $LAB/$c || cp -a "$game" $LAB/$c          # hard links: the copies take no room
  for f in $LAB/$c/Data/Configuration/*; do cp -p "$f" "$f.own" && mv -f "$f.own" "$f"; done          # the game writes its settings: each copy has its own, not a link to one file
  rm -rf "$LAB/$c/Saved Games"; ln -s ../saves "$LAB/$c/Saved Games"
done
python3 $HERE/lab_exe.py $LAB/a/RT3.exe $LAB/lab/RT3.exe
mkdir -p $LAB/built; i686-w64-mingw32-gcc -O1 -Wall -shared -static -o $LAB/built/rt3drv.dll $HERE/../rt3drv.c -lws2_32; i686-w64-mingw32-gcc -O1 -static -o $LAB/built/rt3inj.exe $HERE/../rt3inj.c
for c in a b lab; do cp $LAB/built/rt3drv.dll $LAB/built/rt3inj.exe $LAB/$c/; done; echo "ready: $LAB"
