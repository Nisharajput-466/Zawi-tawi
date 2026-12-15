"""Generate character voice lines with Kokoro TTS, pitched up for a cartoon sound.
Writes assets/voice/<index>_<who>.wav (24 kHz mono)."""
import os, subprocess, numpy as np, soundfile as sf
import sys, importlib
from kokoro_onnx import Kokoro
# usage: python3 voices.py [script_module] [out_subdir]   (default: safari_script -> assets/voice)
_mod = importlib.import_module(sys.argv[1] if len(sys.argv) > 1 else "safari_script")
BEATS, VOICES = _mod.BEATS, _mod.VOICES

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", sys.argv[2] if len(sys.argv) > 2 else "voice"); os.makedirs(OUT, exist_ok=True)
k = Kokoro(os.path.join(HERE, "assets/tts/kokoro-v1.0.onnx"), os.path.join(HERE, "assets/tts/voices-v1.0.bin"))

def say(who, text, path):
    voice, pitch, speed = VOICES[who]
    s, sr = k.create(text, voice=voice, speed=speed, lang="en-us")
    raw = path + ".raw.wav"; sf.write(raw, s, sr)
    # raise pitch (cartoon kid timbre) while keeping duration
    af = f"asetrate={int(sr * pitch)},aresample={sr},atempo={1 / pitch:.4f},highpass=f=90"
    if who in "ZT":  # soften the kids: roll off harsh highs, gentle compression
        af += ",lowpass=f=7000,highshelf=f=4500:g=-5,acompressor=threshold=-20dB:ratio=2.5:attack=10:release=120"
    af += ",loudnorm=I=-16:TP=-1.5"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", af, "-ar", str(sr), path], check=True)
    os.remove(raw)

def f0(path):
    """rough median pitch estimate (Hz) via autocorrelation, to sanity-check the voices"""
    x, sr = sf.read(path); x = x[: sr * 3]; est = []
    for i in range(0, len(x) - 2048, 1024):
        fr = x[i:i + 2048] * np.hanning(2048)
        if np.sqrt((fr ** 2).mean()) < 0.03: continue
        ac = np.correlate(fr, fr, "full")[2047:]; lo, hi = sr // 600, sr // 80
        lag = lo + np.argmax(ac[lo:hi]); est.append(sr / lag)
    return float(np.median(est)) if est else 0

if __name__ == "__main__":
    for i, b in enumerate(BEATS):
        if b[0] != "line": continue
        _, who, _, spoken = b
        for w in who:  # "ZT" = both say it
            p = os.path.join(OUT, f"{i:02d}_{w}.wav"); say(w, spoken, p)
            print(p, f"{sf.info(p).duration:.2f}s", f"~{f0(p):.0f} Hz")
