#!/bin/bash
HERE=$(cd "$(dirname "$0")"; pwd); cd "${LAB:?}"; export WINEPREFIX=${LAB}/prefix-g106t; ./stop.sh g106t >/dev/null 2>&1; rm -f g106t/difftest.log; timeout 20 "$HERE/../start.sh" ${LAB}/g106t 7304 94 rt3re_test.dll --test --filter=$1 > dt.out 2>&1; cut -c1-230 g106t/difftest.log
