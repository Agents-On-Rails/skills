#!/bin/bash
# Runs inside a headless GNOME compositor; DISPLAY points at its Xwayland.
P="$1"; D="$2"
echo "SESSION wayland=${WAYLAND_DISPLAY:-none} x11=${DISPLAY:-none}"
python3 "$P/gnome_reader.py" "$D/out.html" "$D/out.txt" > "$D/reader.log" 2>&1 &
reader=$!
sleep 3
timeout 30 python3 "$P/start_owner.py" "$D/in.html" "$D/in.txt"
sleep 8
echo "--- the owner is killed now" >> "$D/reader.log"
pkill -f "$P/owner.py"
sleep 4
kill "$reader"
cat "$D/reader.log"
