#!/bin/bash
# build.sh <frames dir>: renders every shot; restarts skip finished frames
cd "$(dirname "$0")"; mkdir -p "$1"
for s in stomp grow door heli shoe arena turn; do
  for i in 0 1; do python3 scenes.py part $s $i 2 "$1" > "$1/log_${s}_$i" 2>&1 & done; wait
done
