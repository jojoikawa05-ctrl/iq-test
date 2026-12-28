#!/bin/bash
# Render the opening: build.sh <workdir>
cd "$(dirname "$0")"; mkdir -p "$1"; for s in stomp heli shoe arena door grow; do for i in 0 1; do python3 opening.py part $s $i 2 "$1" > "$1/$s$i.log" 2>&1 & done; wait; done
