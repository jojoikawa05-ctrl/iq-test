#!/bin/bash
# Full build of episode 1: voice -> sound + 4 parallel render parts -> final mp4
set -e; cd "$(dirname "$0")"; pip install -q skia-python kokoro-onnx; [ -f ../shorts/tts/voices.npz ] || python3 ../shorts/setup_tts.py
python3 voice.py; python3 sound.py & for i in 0 1 2 3; do python3 render.py --part $i 4 & done; wait
cd out; for i in 0 1 2 3; do echo "file part0$i.mp4"; done > l.txt
ffmpeg -y -v error -f concat -safe 0 -i l.txt -i mix.m4a -map 0:v -map 1:a -c:v libx264 -preset faster -crf 25 -c:a copy -shortest -movflags +faststart ep01.mp4; cp subs.srt ep01.srt
