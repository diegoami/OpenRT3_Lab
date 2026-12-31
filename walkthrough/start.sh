#!/bin/bash
# start.sh <game folder> <port> <display> <dll+dll> [game args]: the game under Wine on a screen of its own,
# with the remote control loaded. The game folder is a copy; the installation is not touched.
game=$1 port=$2 disp=$3 dlls=$4; shift 4
export DISPLAY=:$disp WINEPREFIX=${WINEPREFIX:?set it to the Wine folder of this copy} WINEDEBUG=${WINEDEBUG:--all} RT3DRV_PORT=$port
export WINEDLLOVERRIDES="mscoree=;mshtml=" LIBGL_ALWAYS_SOFTWARE=1
unset TMPDIR NoDefaultCurrentDirectoryInExePath
pgrep -f "Xvfb :$disp " >/dev/null || rm -f /tmp/.X11-unix/X$disp /tmp/.X$disp-lock          # what a dead screen left behind
[ -e /tmp/.X11-unix/X$disp ] || { Xvfb :$disp -screen 0 1280x1024x24 +extension GLX >/dev/null 2>&1 & sleep 1; }
cd "$game" && exec wine rt3inj.exe "$dlls" RT3.exe "$@"
