#!/bin/bash
# dt.sh <test,test>: some of the fork's tests, against the original's functions, in the copy "lab"; the result on the screen
HERE=$(cd "$(dirname "$0")"; pwd); export WINEPREFIX=${LAB:?}/prefix-lab; [ -d $WINEPREFIX ] || cp -a $LAB/prefix $WINEPREFIX; $HERE/../host/stop.sh lab; rm -f $LAB/lab/difftest.log
timeout ${T:-60} $HERE/../start.sh $LAB/lab 7304 94 rt3re_test.dll --test --filter=$1 > $LAB/dt.out 2>&1; cut -c1-230 $LAB/lab/difftest.log
