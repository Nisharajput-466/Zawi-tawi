# Zawi & Tawi – Safari Adventures

YouTube Shorts (1080x1920) for kids, with Zawi (girl, lavender) and Tawi (boy, yellow).

- `POSES.md` – every character pose and the rules (no winks in videos, etc.)
- Ep.1 "Meet Twiga!" – `python3 safari.py`
- Ep.2 "Meet Tembo!" – `python3 tembo_ep.py`
- Voices – `python3 voices.py <script_module> <voice_dir>` (Kokoro TTS)
- Finished videos – `output/`

## Setup
pip install pillow numpy opencv-python soundfile kokoro-onnx rembg onnxruntime; ffmpeg must be installed.
Kokoro model files go in `assets/tts/` (kokoro-v1.0.onnx, voices-v1.0.bin from
github.com/thewh1teagle/kokoro-onnx releases, tag model-files-v1.0).
