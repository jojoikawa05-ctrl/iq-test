"""Download the free Kokoro TTS model + voices into shorts/tts (works on Windows/macOS/Linux)."""
import os, urllib.request
import numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tts"); os.makedirs(D, exist_ok=True)
B = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main"
files = {"model.onnx": B + "/onnx/model.onnx"}
voices = ["am_michael", "am_adam", "am_puck", "af_heart", "am_fenrir", "am_onyx", "af_bella", "af_nicole", "bm_george"]
files.update({v + ".bin": f"{B}/voices/{v}.bin" for v in voices})
for name, url in files.items():
    p = os.path.join(D, name)
    if not os.path.exists(p) or os.path.getsize(p) < 1000:
        print("downloading", name); urllib.request.urlretrieve(url, p)
np.savez(os.path.join(D, "voices.npz"), **{v: np.fromfile(os.path.join(D, v + ".bin"), dtype=np.float32).reshape(-1, 1, 256) for v in voices})
print("TTS ready")
