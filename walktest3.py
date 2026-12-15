"""Walk test using the user's hand-drawn walking frames (assets/walk): side-on walk, talk frames while speaking."""
import math, os, subprocess, sys, wave
import numpy as np, soundfile as sf
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import safari as SF

W, H, FPS, SR = 1080, 1920, 30, 44100
GROUND, CH_H = 1585, 500
STEP = 0.24            # seconds per step (frame change)

def load(name):
    im = Image.open(os.path.join(HERE, "assets/walk", name)).convert("RGBA")
    k = CH_H / im.height; im = im.resize((int(im.width * k), CH_H), Image.LANCZOS)
    pad = 40; c = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0)); c.alpha_composite(im, (pad, pad))
    return c, (c.width / 2, pad + CH_H - 6)

FR = {"Z": {"smile": [load(f"zawi_walk_smile_{i}.png") for i in range(2)], "talk": [load(f"zawi_walk_talk_{i}.png") for i in range(3)]},
      "T": {"smile": [load(f"tawi_walk_smile_{i}.png") for i in range(2)], "talk": [load(f"tawi_walk_talk_{i}.png") for i in range(4)]}}
POS = {"Z": 330, "T": 720}
LINES = [("T", 1.0, "assets/voice_ep2/02_T.wav"), ("Z", 4.6, "assets/voice_ep2/03_Z.wav")]
DUR = 8.0

ENV = {w: np.zeros(int(DUR * FPS) + 2) for w in "ZT"}; VO = np.zeros(int(DUR * SR) + SR)
for who, t0, f in LINES:
    x, sr = sf.read(os.path.join(HERE, f)); x = x if x.ndim == 1 else x.mean(1)
    n = int(len(x) * SR / sr); x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
    s = int(t0 * SR); VO[s:s + n] += x; hop = SR // FPS
    for k in range(n // hop):
        fr = int(t0 * FPS) + k
        if fr < len(ENV[who]): ENV[who][fr] = np.sqrt((x[k * hop:(k + 1) * hop] ** 2).mean())
for w in ENV: ENV[w] = np.clip(ENV[w] / (ENV[w].max() * .5 + 1e-9), 0, 1)

def frame_for(who, t):
    ph = t / STEP + (0 if who == "Z" else .5)
    step = int(ph); f = ph - step
    e = ENV[who][min(len(ENV[who]) - 1, int(t * FPS))]
    talking = e > .12
    lst = FR[who]["talk" if talking else "smile"]
    rend = lst[step % len(lst)]
    lift = 16 * math.sin(math.pi * f)                      # up on the passing position, down on contact
    sq = 1 - .03 * math.cos(2 * math.pi * f)               # tiny squash on contact
    ang = -2.5 * math.sin(2 * math.pi * f)
    return rend, lift, sq, ang

def render():
    SF.LAYERS = SF.make_layers()
    mp4 = os.path.join(HERE, "output", "walk_frames_test.mp4"); wav = mp4 + ".wav"
    mix = VO[:int(DUR * SR)].copy()
    xx = np.arange(int(.15 * SR)) / SR; stepsnd = np.sin(2 * np.pi * (90 + 40 * np.exp(-xx * 30)) * xx) * np.exp(-xx * 25)
    t = 0
    while t < DUR - .2:
        s = int(t * SR); mix[s:s + len(stepsnd)] += stepsnd * .15; t += STEP / 2
    mix = mix / np.abs(mix).max() * .9
    with wave.open(wav, "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((mix * 32767).astype(np.int16).tobytes())
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-i", wav, "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                           "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        t = i / FPS
        fr = SF.background(220 * t)                        # world scrolls steadily: they are walking right
        for who in ("Z", "T"):
            (img, (fx, fy)), lift, sq, ang = frame_for(who, t)
            SF.draw_shadow(fr, POS[who], lift, 120)
            SF.draw_char(fr, (img, (fx, fy)), POS[who], lift, 1 / sq, sq, ang)
        ff.stdin.write(fr.convert("RGB").tobytes())
        if i in (45, 52): fr.convert("RGB").save(os.path.join(HERE, "output", f"_wf_{i}.png"))
    ff.stdin.close(); ff.wait(); os.remove(wav); print("wrote", mp4)

if __name__ == "__main__":
    render()
