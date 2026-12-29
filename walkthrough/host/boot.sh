#!/bin/bash
# boot.sh <copy> <port> <screen> [dll+dll]: (re)starts one game copy with the remote control, on a screen of its own.
#   boot.sh a 7303 93                                          the original
#   RT3RE_OWNDATA=0 boot.sh lab 7302 92 rt3re.dll+rt3drv.dll   OpenRT3
HERE=$(cd "$(dirname "$0")"; pwd); d=${LAB:?}/$1; rm -f $d/rt3drv.log; $HERE/stop.sh $1; sleep 0.5
export WINEPREFIX=$LAB/prefix-$1; [ -d $WINEPREFIX ] || cp -a $LAB/prefix $WINEPREFIX
setsid $HERE/../start.sh $d $2 $3 ${4:-rt3drv.dll} -s2 > $LAB/$1.log 2>&1 &
for i in $(seq 1 120); do [ -s $d/rt3drv.log ] && break; sleep 0.5; done; sleep 1; tail -1 $d/rt3drv.log
