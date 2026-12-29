#!/bin/bash
# play.sh <run> <first turn> <turns> [copy port screen copy port screen]: turn after turn, bot and game. The first save is $LAB/saves/<run>-001.gms.
# RT3ENGINE is a clone of rt3engine with rt3ctl built. A second game beside it: other copies, ports and screens.
HERE=$(cd "$(dirname "$0")"; pwd); n=$1 f=$2 t=$3; shift 3; [ $# = 6 ] || set -- a 7303 93 b 7305 95; mkdir -p ${LAB:?}/runs/$n
D=${RT3RE:+rt3re.dll+rt3drv.dll}; RT3RE_OWNDATA=0 $HERE/boot.sh $1 $2 $3 $D; $HERE/boot.sh $4 $5 $6          # RT3RE=1: the first copy is OpenRT3
SAVES=$LAB/saves python3 $HERE/../mirror.py $2:$3:$5:$6 loop $LAB/runs/$n $f $t "$HERE/ask.sh --save {save} --memory {memory} {answers}" >> $LAB/runs/$n/log.txt 2>&1; echo ENDED >> $LAB/runs/$n/log.txt
