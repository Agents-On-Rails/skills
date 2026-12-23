#!/bin/bash
# Runs inside a headless KDE compositor; DISPLAY points at its Xwayland.
P="$1"; D="$2"
exec > "$D/kde.log" 2>&1
echo "SESSION wayland=${WAYLAND_DISPLAY:-none} x11=${DISPLAY:-none}"
timeout 30 python3 "$P/start_owner.py" "$D/in.html" "$D/in.txt"
sleep 3
echo "OFFERS $(timeout 10 wl-paste --list-types | tr '\n' '|')"
timeout 20 wl-paste --no-newline --type text/html > "$D/out.html"; echo "RC read-html $?"
timeout 20 wl-paste --no-newline --type 'text/plain;charset=utf-8' > "$D/out.txt"; echo "RC read-text $?"
pkill -f "$P/owner.py"; sleep 3
echo "OFFERS after the owner is killed: $(timeout 10 wl-paste --list-types 2>&1 | tr '\n' '|')"
