#!/usr/bin/env bash
# Downloads the free Kokoro TTS model + voices into shorts/tts (needs huggingface.co access)
set -e
cd "$(dirname "$0")"; mkdir -p tts; cd tts
pip install -q kokoro-onnx soundfile
B=https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main
[ -f model.onnx ] || curl -sSL -o model.onnx $B/onnx/model.onnx
for v in am_michael am_adam am_puck af_heart; do [ -f $v.bin ] || curl -sSL -o $v.bin $B/voices/$v.bin; done
python3 -c "
import numpy as np
v={n:np.fromfile(n+'.bin',dtype=np.float32).reshape(-1,1,256) for n in ['am_michael','am_adam','am_puck','af_heart']}
np.savez('voices.npz',**v)"
echo "TTS ready"
