#!/bin/bash
# build_lab.sh: OpenRT3 with clang, from this repository to the copy "lab" in $LAB. The original has to run as copy a on port 7303, at its menu
# (host/boot.sh a 7303 93). Takes some three minutes with four processors.
set -e; HERE=$(cd "$(dirname "$0")"; pwd); R=$(cd $HERE/../..; pwd); G="${LAB:?}/Railroad Tycoon 3 Full Game"
mkdir -p $LAB/ort3 "$G"; cd $LAB/ort3; for d in src tools tests docs; do rm -rf $d; cp -a $R/$d .; done; ln -sfn $R/.git .git
patch -p1 -s < $HERE/clang-edits.patch; mkdir -p lab out/gen; cp $HERE/trap.h lab/; cp $HERE/test_aa_trap.cpp tests/
cp $LAB/lab/RT3.exe "$G/"                                    # the constants come from the player's own program
python3 tools/gen_rdata.py; python3 tools/gen_version.py
python3 $HERE/dump_strings.py 7303 93 "$G/builtin_strings.tsv"; python3 tools/gen_builtin_strings.py
$HERE/lk.sh; echo "OpenRT3 is in $LAB/lab. Its tests: labbuild/lkt.sh, then labbuild/dt.sh <test>"
