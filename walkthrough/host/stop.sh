#!/bin/bash
# stop.sh <copy>: ends the programs of one game copy, found by their Wine folder; no others
for p in $(pgrep -f 'RT3.exe|rt3inj.exe|wineserver|explorer.exe|winedevice|services.exe|plugplay|svchost|rpcss'); do tr '\0' '\n' 2>/dev/null < /proc/$p/environ | grep -qx "WINEPREFIX=${LAB:?}/prefix-$1" && kill -9 $p; done 2>/dev/null
true
