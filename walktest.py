"""Test reel for the new code-drawn Zawi & Tawi: idle -> natural walk across the savanna -> stop -> lip-synced talk."""
import math, os, subprocess, sys, wave
import numpy as np, soundfile as sf
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cartoon import Character, ZAWI, TAWI, walk_pose
import safari as SF   # reuse the safari background layers

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, SR = 1080, 1920, 30, 44100
GROUND = 1585
SCALE = .52
CH = {"Z": Character(ZAWI, SCALE), "T": Character(TAWI, SCALE)}
POS = {"Z": 300, "T": 760}
WALK0, WALK1 = 1.5, 7.5
LINES = [("T", 8.4, os.path.join(HERE, "assets/voice/01_T.wav")), ("Z", 11.4, os.path.join(HERE, "assets/voice/02_Z.wav"))]
DUR = 14.6

# voice envelopes
ENV = {w: np.zeros(int(DUR * FPS) + 2) for w in "ZT"}
VO = np.zeros(int(DUR * SR) + SR)
for who, t0, f in LINES:
    x, sr = sf.read(f); x = x if x.ndim == 1 else x.mean(1)
    n = int(len(x) * SR / sr); x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
    s = int(t0 * SR); VO[s:s + n] += x
    hop = SR // FPS
    for k in range(n // hop):
        fr = int(t0 * FPS) + k
        if fr < len(ENV[who]): ENV[who][fr] = np.sqrt((x[k * hop:(k + 1) * hop] ** 2).mean())
for w in ENV:
    ENV[w] = np.clip(ENV[w] / (ENV[w].max() * .55 + 1e-9), 0, 1)

def env(w, t): return float(ENV[w][min(len(ENV[w]) - 1, max(0, int(t * FPS)))])
def mouth_shape(e, i):
    if e < .07: return "smile"
    if e < .28: return "oo" if i % 9 == 0 else "small"
    if e < .6: return "mid"
    return "wide"

def pose(t, who, i):
    ph = 0 if who == "Z" else .5
    other = "T" if who == "Z" else "Z"
    if WALK0 <= t < WALK1:
        k = min(1, (t - WALK0) / .4, (WALK1 - t) / .4)       # ease in/out of the walk
        p = walk_pose(t, 1.0, .6 * k, ph)
        for key in ("leg_l", "leg_r", "foot_l", "foot_r", "arm_l", "arm_r", "body_lift"): p[key] *= k
    else:
        b = math.sin(t * 2 * math.pi * .7 + ph)
        p = dict(squash=(1 + .012 * b, 1 - .015 * b), arm_l=4 * b, arm_r=-4 * b,
                 ear_l=3 * math.sin(t * 2.1 + ph), ear_r=3 * math.sin(t * 2.3 + ph), hair=3 * math.sin(t * 2.7),
                 tail=8 * math.sin(t * 4 + ph), head_tilt=2 * math.sin(t * 1.3 + ph))
        e = env(who, t)
        if e > .02:   # talking gestures
            p["arm_r"] += -26 * e * abs(math.sin(t * 6)); p["head_tilt"] += 5 * e * math.sin(t * 9)
            p["body_lift"] = 8 * e
        if env(other, t) > .02:   # listener looks at the speaker
            p["look"] = (.7 if POS[other] > POS[who] else -.7, 0); p["turn"] = .25 if POS[other] > POS[who] else -.25
    e = env(who, t); p["mouth"] = mouth_shape(e, i)
    ph_b = (t + (0 if who == "Z" else 1.3)) % 3.4
    p["blink"] = 1.0 if ph_b < .07 else (.5 if ph_b < .11 else 0)
    if who == "T" and 13.3 < t < 13.9 or who == "Z" and 13.5 < t < 14.1: p["happy"] = True; p["mouth"] = "mid"
    return p

def render():
    SF.LAYERS = SF.make_layers()
    mp4 = os.path.join(HERE, "output", "new_characters_walk_talk_test.mp4")
    wav = os.path.join(HERE, "output", "_wt.wav")
    # audio: voices + footsteps + soft kalimba
    mix = VO[:int(DUR * SR)].copy()
    x = np.arange(int(.2 * SR)) / SR; step = np.sin(2 * np.pi * (80 + 50 * np.exp(-x * 30)) * x) * np.exp(-x * 20)
    t = WALK0
    while t < WALK1:
        s = int(t * SR); mix[s:s + len(step)] += step * .25; t += 1 / (1.8 * 2)
    for k, m in enumerate([72, 76, 79, 76, 74, 72, 67, 69] * 6):
        f = 440 * 2 ** ((m - 69) / 12); xx = np.arange(int(.8 * SR)) / SR
        kal = (np.sin(2 * np.pi * f * xx) * np.exp(-xx / .35) + .3 * np.sin(2 * np.pi * f * 5.9 * xx) * np.exp(-xx / .04))
        s = int(k * .58 * SR)
        if s + len(kal) < len(mix): mix[s:s + len(kal)] += kal * .07
    mix = mix / np.abs(mix).max() * .9
    with wave.open(wav, "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((mix * 32767).astype(np.int16).tobytes())
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-i", wav, "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                           "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        t = i / FPS
        cam = SF.CAM_TRAVEL * SF.ease((t - WALK0) / (WALK1 - WALK0)) if t > WALK0 else 0
        fr = SF.background(cam)
        for who in ("Z", "T"):
            im = CH[who].draw(pose(t, who, i))
            SF.draw_shadow(fr, POS[who], 0, 120)
            fx, fy = im.width / 2, (1500 - 60) * SCALE
            fr.alpha_composite(im, (int(POS[who] - fx), int(GROUND - fy)))
        ff.stdin.write(fr.convert("RGB").tobytes())
        if i == int(4.2 * FPS): fr.convert("RGB").save(os.path.join(HERE, "output", "_walk_still.png"))
        if i == int(9.0 * FPS): fr.convert("RGB").save(os.path.join(HERE, "output", "_talk_still.png"))
    ff.stdin.close(); ff.wait(); os.remove(wav); print("wrote", mp4)

if __name__ == "__main__":
    render()
