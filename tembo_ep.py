"""Zawi & Tawi Safari Adventures - Ep.2 "Meet Tembo!"  (built on the Ep.1 engine, overrides at the bottom)   1080x1920 @30fps
Run voices.py first (creates assets/voice/*.wav). Then: python3 safari.py [--preview t1 t2 ...]
"""
import math, os, random, subprocess, sys, wave
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from tembo_script import BEATS, FACT

HERE = os.path.dirname(os.path.abspath(__file__))
A = lambda *p: os.path.join(HERE, "assets", *p)
W, H, FPS, SR = 1080, 1920, 30, 44100
GROUND, CHAR_H = 1585, 450
ZX, TX = 175, 470
TEMBO_X = 830
CAM_TRAVEL = 1500
random.seed(11)

# ------------------------------------------------------------ helpers
def clamp(v, a=0.0, b=1.0): return max(a, min(b, v))
def lerp(a, b, t): return a + (b - a) * t
def ease(t): t = clamp(t); return t * t * (3 - 2 * t)
def ease_out(t): t = clamp(t); return 1 - (1 - t) ** 3
def ease_back(t):
    t = clamp(t); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
def seg(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def lerp2(p, q, k): return (lerp(p[0], q[0], k), lerp(p[1], q[1], k))
_fc = {}
def font(size, weight="Bold"):
    key = (size, weight)
    if key not in _fc:
        f = ImageFont.truetype(A("fonts", "Fredoka.ttf"), max(4, size))
        try: f.set_variation_by_name(weight)
        except Exception: pass
        _fc[key] = f
    return _fc[key]

# ------------------------------------------------------------ timeline
LINES, SEC = [], {}
def build_timeline():
    t = 0.0
    for i, b in enumerate(BEATS):
        if b[0] == "line":
            _, who, cap, _ = b
            files = [A("voice_ep2", f"{i:02d}_{w}.wav") for w in who]
            dur = max(sf.info(f).duration for f in files)
            LINES.append(dict(i=i, who=who, text=cap, files=files, t0=t, t1=t + dur))
            SEC[f"L{i}"] = (t, t + dur)
            t += dur + 0.35
        else:
            SEC[b[0]] = (t, t + b[1]); t += b[1]
    return t
DUR = build_timeline()
S = lambda k: SEC[k][0]
E = lambda k: SEC[k][1]
def inside(t, k): return SEC[k][0] <= t < SEC[k][1]

# Swahili word cards shown with the lines that teach them
WORDS = [("L2", "MAJI", "Water"), ("L3", "TWENDE", "Let's go"), ("L10", "TEMBO", "Elephant"),
         ("L19", "RAFIKI", "Friend"), ("L21", "KWAHERI", "Goodbye")]

# ------------------------------------------------------------ voice envelopes (for talking animation)
NFR = int(DUR * FPS) + 2
ENV = {w: np.zeros(NFR) for w in "ZTGE"}
VOICE_TRACK = np.zeros(int(DUR * SR) + SR)
def load_voices():
    for L in LINES:
        for f, w in zip(L["files"], L["who"]):
            x, sr = sf.read(f)
            if x.ndim > 1: x = x.mean(1)
            # resample to 44.1k
            n = int(len(x) * SR / sr); x44 = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
            s = int(L["t0"] * SR); VOICE_TRACK[s:s + n] += x44 * (0.75 if len(L["who"]) > 1 else 1.0)
            hop = SR // FPS
            for k in range(n // hop):
                fr = int(L["t0"] * FPS) + k
                if fr < NFR: ENV[w][fr] = max(ENV[w][fr], np.sqrt((x44[k * hop:(k + 1) * hop] ** 2).mean()))
    for w in ENV:
        m = ENV[w].max() or 1; e = np.clip(ENV[w] / (m * 0.6), 0, 1)
        ENV[w] = np.convolve(e, [0.25, 0.5, 0.25], "same")
load_voices()
def env(w, t): return float(ENV[w][min(NFR - 1, int(t * FPS))])

# ------------------------------------------------------------ background layers (parallax)
def gradient(w, h, stops):
    ys = np.linspace(0, 1, h)
    cols = np.zeros((h, 3))
    for c in range(3):
        cols[:, c] = np.interp(ys, [s[0] for s in stops], [s[1][c] for s in stops])
    arr = np.zeros((h, w, 4), np.uint8); arr[..., :3] = cols[:, None, :].astype(np.uint8); arr[..., 3] = 255
    return Image.fromarray(arr, "RGBA")

def elephant(d, x, y, s, col, facing=1):
    f = facing
    d.ellipse((x - 70 * s, y - 55 * s, x + 70 * s, y + 35 * s), fill=col)                 # body
    for lx in (-50, -20, 25, 50): d.rounded_rectangle((x + lx * s - 11 * s, y, x + lx * s + 11 * s, y + 60 * s), 6 * s, fill=col)
    hx = x - f * 72 * s
    d.ellipse((hx - 36 * s, y - 60 * s, hx + 36 * s, y + 5 * s), fill=col)                 # head
    d.ellipse((hx + f * 5 * s - 30 * s, y - 62 * s, hx + f * 5 * s + 30 * s, y - 2 * s), fill=col)  # ear
    d.line((hx - f * 28 * s, y - 20 * s, hx - f * 40 * s, y + 30 * s, hx - f * 30 * s, y + 55 * s), fill=col, width=int(15 * s), joint="curve")

def far_giraffe(d, x, y, s, col):
    d.ellipse((x - 40 * s, y - 25 * s, x + 40 * s, y + 20 * s), fill=col)
    for lx in (-30, -15, 18, 32): d.line((x + lx * s, y, x + lx * s, y + 80 * s), fill=col, width=int(7 * s))
    d.line((x - 30 * s, y - 10 * s, x - 60 * s, y - 110 * s), fill=col, width=int(12 * s))
    d.ellipse((x - 78 * s, y - 125 * s, x - 50 * s, y - 105 * s), fill=col)

def acacia(d, x, ground, h, s, trunk, leaf, leaf2):
    top = ground - h
    d.polygon([(x - 12 * s, ground), (x + 12 * s, ground), (x + 6 * s, top + 40 * s), (x - 6 * s, top + 40 * s)], fill=trunk)
    d.line((x, top + 90 * s, x - 70 * s, top + 25 * s), fill=trunk, width=int(9 * s))
    d.line((x, top + 110 * s, x + 80 * s, top + 25 * s), fill=trunk, width=int(9 * s))
    d.ellipse((x - 190 * s, top - 10 * s, x + 190 * s, top + 50 * s), fill=leaf)
    d.ellipse((x - 140 * s, top - 40 * s, x + 120 * s, top + 25 * s), fill=leaf2)

def baobab(d, x, ground, s, trunk, dark, leaf):
    w0, w1, h = 95 * s, 60 * s, 330 * s
    d.polygon([(x - w0, ground), (x + w0, ground), (x + w1, ground - h), (x - w1, ground - h)], fill=trunk)
    d.ellipse((x - w0 - 10 * s, ground - 30 * s, x + w0 + 10 * s, ground + 15 * s), fill=trunk)
    for k in range(-2, 3):
        d.line((x + k * 22 * s, ground - h + 10 * s, x + k * 45 * s, ground - h - 70 * s - abs(k) * -10 * s), fill=trunk, width=int(20 * s))
        cx, cy = x + k * 48 * s, ground - h - 80 * s + abs(k) * 12 * s
        d.ellipse((cx - 38 * s, cy - 24 * s, cx + 38 * s, cy + 22 * s), fill=leaf)
    d.line((x - 30 * s, ground - 40 * s, x - 25 * s, ground - h + 30 * s), fill=dark, width=int(5 * s))
    d.line((x + 25 * s, ground - 30 * s, x + 30 * s, ground - h + 40 * s), fill=dark, width=int(5 * s))

def make_layers():
    rnd = random.Random(5)
    # L0: sky + sun + Kilimanjaro (slow)
    w0 = W + int(CAM_TRAVEL * .12)
    sky = gradient(w0, H, [(0, (92, 150, 235)), (0.35, (170, 190, 240)), (0.55, (255, 200, 150)), (0.66, (255, 180, 120)), (1, (255, 180, 120))])
    g = Image.new("RGBA", sky.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    sx_, sy_ = 640, 1010
    gd.ellipse((sx_ - 330, sy_ - 330, sx_ + 330, sy_ + 330), fill=(255, 220, 150, 170))
    sky.alpha_composite(g.filter(ImageFilter.GaussianBlur(90)))
    d = ImageDraw.Draw(sky)
    d.ellipse((sx_ - 120, sy_ - 120, sx_ + 120, sy_ + 120), fill=(255, 236, 170))
    # Kilimanjaro: broad flat top with snow cap
    km = [(-100, 1230), (180, 1060), (330, 930), (420, 880), (560, 870), (650, 900), (800, 1010), (1000, 1130), (w0 + 100, 1230)]
    d.polygon(km + [(w0, 1400), (0, 1400)], fill=(150, 128, 175))
    d.polygon([(330, 930), (420, 880), (560, 870), (650, 900), (610, 915), (570, 902), (530, 925), (480, 905), (430, 930), (380, 920)], fill=(250, 250, 255))
    clouds = Image.new("RGBA", sky.size, (0, 0, 0, 0)); c = ImageDraw.Draw(clouds)
    for cx, cy, s in [(150, 330, 1.0), (600, 200, 0.8), (980, 430, 0.9), (380, 600, .55), (1150, 250, .7)]:
        for dx, dy, r in [(-70, 10, 50), (-20, -20, 65), (45, 0, 55), (90, 15, 40)]:
            c.ellipse((cx + (dx - r) * s, cy + (dy - r) * s, cx + (dx + r) * s, cy + (dy + r) * s), fill=(255, 245, 240, 220))
    sky.alpha_composite(clouds.filter(ImageFilter.GaussianBlur(3)))

    # L1: far savanna with herds (medium-slow)
    w1 = W + int(CAM_TRAVEL * .35)
    L1 = Image.new("RGBA", (w1, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L1)
    d.polygon([(x, 1200 + 20 * math.sin(x / 140)) for x in range(0, w1 + 20, 20)] + [(w1, H), (0, H)], fill=(196, 170, 110))
    sil = (150, 118, 120)
    for x in (120, 210, 260, 900, 980): elephant(d, x, 1185, .45 if x not in (260, 980) else .3, sil)
    for x in (560, 640, 1350): far_giraffe(d, x, 1170, .55, sil)
    for x in range(30, w1, 230): acacia(d, x + rnd.randint(-40, 40), 1205, 120, .45, sil, sil, sil)
    # L2: mid trees (baobab + acacias)
    w2 = W + int(CAM_TRAVEL * .7)
    L2 = Image.new("RGBA", (w2, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L2)
    d.polygon([(x, 1290 + 25 * math.sin(x / 230 + 1)) for x in range(0, w2 + 20, 20)] + [(w2, H), (0, H)], fill=(178, 176, 82))
    off2 = int(CAM_TRAVEL * .7)
    baobab(d, 200, 1300, 1.0, (160, 120, 100), (130, 95, 80), (110, 150, 70))
    baobab(d, 980, 1310, 0.7, (165, 125, 105), (130, 95, 80), (110, 150, 70))
    acacia(d, 600, 1300, 300, .9, (110, 80, 60), (100, 150, 60), (125, 170, 70))
    # the acacia that Twiga eats from (ends up top-right in the final view)
    acacia(d, off2 + 930, 1310, 860, 1.5, (115, 82, 60), (95, 150, 60), (120, 172, 72))
    for x in range(0, w2, 160):
        bx = x + rnd.randint(-30, 30)
        d.ellipse((bx - 60, 1280, bx + 60, 1330), fill=(120, 150, 60))
    # L3: ground (moves 1:1) - savanna grass, red earth path, rocks, flowers
    w3 = W + CAM_TRAVEL
    L3 = Image.new("RGBA", (w3, H), (0, 0, 0, 0))
    gr = gradient(w3, H - 1330, [(0, (200, 190, 85)), (0.5, (170, 175, 70)), (1, (130, 150, 55))])
    mask = Image.new("L", (w3, H), 0); md = ImageDraw.Draw(mask)
    md.polygon([(x, 1345 + 12 * math.sin(x / 120)) for x in range(0, w3 + 20, 20)] + [(w3, H), (0, H)], fill=255)
    L3.paste(gr, (0, 1330), mask.crop((0, 1330, w3, H)))
    d = ImageDraw.Draw(L3)
    path = [(x, 1500 + 18 * math.sin(x / 300)) for x in range(0, w3 + 20, 20)] + [(x, 1680 + 22 * math.sin(x / 260 + 2)) for x in range(w3, -20, -20)]
    d.polygon(path, fill=(205, 120, 75))
    for _ in range(160):
        x = rnd.randint(0, w3); y = rnd.randint(1520, 1660)
        d.ellipse((x - 3, y - 2, x + 3, y + 2), fill=(180, 100, 60))
    for _ in range(14):
        x = rnd.randint(0, w3); y = rnd.choice([rnd.randint(1400, 1480), rnd.randint(1720, 1850)])
        r = rnd.randint(20, 45)
        d.ellipse((x - r, y - r * .6, x + r, y + r * .5), fill=(150, 135, 130)); d.ellipse((x - r * .7, y - r * .55, x + r * .3, y - r * .1), fill=(180, 168, 160))
    for _ in range(420):
        x = rnd.randint(0, w3); y = rnd.randint(1350, H)
        if 1490 < y < 1690: continue
        h = rnd.randint(18, 40) * (0.6 + (y - 1350) / 700)
        d.line((x, y, x + rnd.randint(-10, 10), y - h), fill=rnd.choice([(150, 160, 55), (220, 200, 100), (120, 140, 50)]), width=3)
    for _ in range(40):
        x = rnd.randint(20, w3 - 20); y = rnd.choice([rnd.randint(1380, 1480), rnd.randint(1710, H - 40)])
        r = 8 + (y - 1350) / 60; col = rnd.choice([(255, 120, 90), (255, 200, 60), (250, 250, 240), (230, 110, 170)])
        for k in range(5):
            a = k * 2 * math.pi / 5; px, py = x + math.cos(a) * r, y + math.sin(a) * r
            d.ellipse((px - r * .7, py - r * .7, px + r * .7, py + r * .7), fill=col)
        d.ellipse((x - r * .5, y - r * .5, x + r * .5, y + r * .5), fill=(250, 210, 60))
    return [(sky, .12), (L1, .35), (L2, .7), (L3, 1.0)]

LAYERS = None
_bg_cache = {}
def background(cam):
    key = round(cam, 1)
    if key in _bg_cache: return _bg_cache[key].copy()
    fr = Image.new("RGBA", (W, H))
    for im, f in LAYERS:
        ox = int(cam * f); fr.alpha_composite(im.crop((ox, 0, ox + W, H)))
    if len(_bg_cache) < 4: _bg_cache[key] = fr
    return fr.copy()

def camera(t):
    return CAM_TRAVEL * ease(seg(t, S("walk"), E("walk")))

# ------------------------------------------------------------ characters
from puppet2 import Puppet, walk_pose as p_walk
PUP_SCALE = .41
RIGS_ = {"Z": Puppet("zawi", A("v2"), PUP_SCALE), "T": Puppet("tawi", A("v2"), PUP_SCALE)}

def _blink(t, who):
    """1 = eyes closed. Natural blinks every few seconds, plus happy closed eyes on laughs/cheers."""
    off = 0.0 if who == "Z" else 1.7
    period = 3.1 if who == "Z" else 3.7
    ph = (t + off) % period
    b = 1.0 if ph < 0.1 else (0.4 if ph < 0.14 else 0.0)
    if who == "Z" and inside(t, "L17"): b = 1.0                                   # laughing
    if who == "T" and S("L12") + .1 < t < S("L12") + .9: b = 1.0                 # "Ewww!" squint
    if who == "T" and S("nibble") + .9 < t < E("nibble"): b = 1.0               # ticklish!
    if S("L18") + .1 < t < S("L18") + .7: b = 1.0                                  # happy hop
    return b

def kid_pose(t, who):
    """angles for every body part + blink + mouth, layered: idle, talking, walking, jumping, reactions"""
    ph = 0.0 if who == "Z" else 1.3
    e = env(who, t)
    x, lift, _, _, _ = kid_state(t, who)
    _, lift0, _, _, _ = kid_state(t - 1 / FPS, who)
    vel = (lift - lift0) * FPS if lift0 > -200 and lift > -200 else 0
    spread = clamp(-vel * .014, -9, 12)              # ears flap up when falling, droop when rising
    a = {}
    sway = 3 * math.sin(2 * math.pi * .8 * t + ph)
    a["ear_l"] = sway + spread; a["ear_r"] = -sway * .8 - spread
    a["head"] = 2.2 * math.sin(2 * math.pi * .55 * t + ph) + 4 * e * math.sin(t * 10 + ph)
    a["sprout"] = -1.6 * a["head"] + 4 * math.sin(2 * math.pi * 1.1 * t + ph) + spread * .5
    a["arm_r"] = 7 * math.sin(2 * math.pi * .9 * t + ph) + 19 * e * math.sin(t * 7 + ph)
    a["arm_l"] = -7 * math.sin(2 * math.pi * .9 * t + ph + 1) - 16 * e * math.sin(t * 6 + 1 + ph)
    a["leg_l"] = 5 * math.sin(2 * math.pi * 1.4 * t + ph); a["leg_r"] = -a["leg_l"] + 7 * e * math.sin(t * 8 + ph)  # little dance + foot tap while talking
    a["tail"] = 9 * math.sin(2 * math.pi * 1.5 * t + ph)
    walking = inside(t, "walk") or (inside(t, "L3") and t > E("L3") - .6)
    if walking:
        k = t * 2 * math.pi * 2.0 + ph
        a["leg_l"] = 18 * math.sin(k); a["leg_r"] = -18 * math.sin(k)
        a["arm_r"] += -15 * math.sin(k); a["arm_l"] += 15 * math.sin(k)
        a["tail"] += 8 * math.sin(2 * k)
    air = clamp(lift / 140) if lift > 0 and not walking else 0
    if air:                                           # jump: arms up, legs tucked
        a["arm_r"] += -12 * air; a["arm_l"] += 14 * air
        a["leg_l"] += 9 * air; a["leg_r"] += -9 * air
    if who == "Z" and inside(t, "L17"):                # giggle
        a["head"] += 5 * math.sin(t * 16); a["arm_l"] += 10 * math.sin(t * 16)
        a["tail"] += 12 * math.sin(t * 20)
    if who == "T" and inside(t, "L12"):                # "Ewww!" recoil
        a["head"] += -6; a["arm_l"] += 15; a["arm_r"] += -10
    if who == "T" and S("nibble") + .8 < t < E("nibble"):
        a["head"] += 4 * math.sin(t * 30); a["arm_r"] += 10 * math.sin(t * 22); a["arm_l"] += 10 * math.sin(t * 22 + 1)
        a["sprout"] += 10 * math.sin(t * 26)
    if who == "T" and inside(t, "L16"):                # "Those are MY leaves!" - arms flail
        a["arm_r"] += 14 * math.sin(t * 15); a["arm_l"] += 14 * math.sin(t * 15 + 2)
    if who == "Z" and inside(t, "L5"):                  # "Ooh, look!" - point / reach
        a["arm_r"] += -14 * ease(seg(t, S("L5"), S("L5") + .4)); a["head"] += -4
    if S("tongue") + .3 < t < S("tongue") + 1.0:      # surprise
        a["ear_l"] += 9; a["ear_r"] -= 9; a["arm_l"] += 10; a["arm_r"] -= 8
    a["ear_l"] = clamp(a["ear_l"], -12, 12); a["ear_r"] = clamp(a["ear_r"], -12, 12); a["tail"] = clamp(a["tail"], -14, 14)
    for b_ in ("arm_r", "arm_l", "leg_l", "leg_r"): a[b_] = clamp(a[b_], -24, 24)
    # mouth: talks with the voice, small smile while listening, big open on reactions
    if e > .02: mouth = clamp((.08 + 1.15 * e) * (.55 + .45 * abs(math.sin(t * 13 + ph))))  # chatter on syllables
    else: mouth = .32
    if (who == "Z" and inside(t, "L17")) or (S("L18") <= t < E("L18") + .3): mouth = max(mouth, .9)
    if S("tongue") + .3 < t < S("tongue") + 1.0: mouth = 1.0
    if who == "T" and S("nibble") + .8 < t < E("nibble"): mouth = .6 + .4 * abs(math.sin(t * 12))
    return dict(angles=a, blink=_blink(t, who), mouth=mouth)

# ---- hand-drawn key poses (assets/v3): 0 wave/talk, 1 stride, 2 stand, 3 cheer, 4 surprised, 5 shy lean, 6 skip-kick, 7 sing, 8 clap
def _load_sprites():
    out = {}
    for who, n in (("Z", "zawi"), ("T", "tawi")):
        ref, _ = RIGS_[who].draw({})
        bb = ref.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox(); ph = bb[3] - bb[1]
        files = [A(f"v3/{n}_{k}.png") for k in range(9)]
        if who == "T": files[3] = A("v3/tawi_3_nowink.png")             # no wink in the videos
        ims = [Image.open(f).convert("RGBA") for f in files]
        k = ph / ims[2].height * 1.02                                     # stand pose matches the puppet height
        lst = []
        for j, im in enumerate(ims):
            kk = k / 1.15 if j >= 5 else k                                   # 2nd sheet is drawn a bit larger
            im = im.resize((int(im.width * kk), int(im.height * kk)), Image.LANCZOS)
            pad = 60; c = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0)); c.alpha_composite(im, (pad, pad))
            lst.append((c, (c.width / 2, pad + im.height - 4)))
        out[who] = lst
    return out
SPR = _load_sprites()

KEYPOSES = {   # who: [(start, end, pose)]  - times are lambdas so they follow the voice timing
    "T": [lambda: (S("L1"), S("L1") + 1.0, 0), lambda: (S("L3"), E("L3") - .6, 3),
          lambda: (E("giraffe_enter") - .9, S("L7") + .55, 4), lambda: (S("tongue") + .3, S("tongue") + 1.1, 4),
          lambda: (S("L18"), E("L18") + .2, 3), lambda: (S("end") + .2, S("end") + 1.3, 3),
          lambda: (S("giraffe_lower"), E("giraffe_lower"), 5), lambda: (S("fact"), E("fact"), 7),
          lambda: (S("L10"), S("L10") + 1.3, 8), lambda: (S("L19"), S("L19") + 1.0, 6),
          lambda: (S("L20") + 1.0, E("L20") + .2, 0), lambda: (S("end") + 1.3, S("end") + 2.6, 6)],
    "Z": [lambda: (S("L2"), S("L2") + 1.0, 0), lambda: (S("L5"), S("L5") + .8, 4),
          lambda: (E("giraffe_enter") - .9, S("L7") + .3, 4), lambda: (S("tongue") + .3, S("tongue") + 1.1, 4),
          lambda: (S("L17"), E("L17"), 3), lambda: (S("L18"), E("L18") + .2, 3), lambda: (S("end") + .2, S("end") + 1.3, 3),
          lambda: (S("giraffe_lower"), E("giraffe_lower"), 5), lambda: (S("fact"), E("fact"), 7),
          lambda: (S("L1") + 1.2, S("L1") + 2.4, 8), lambda: (S("L20") + 1.0, E("L20") + .2, 0),
          lambda: (S("end") + 1.3, S("end") + 2.6, 6)],
}
def key_pose(t, who):
    """(sprite rend, pop) if a hand-drawn pose is shown now, else None"""
    for f in KEYPOSES[who]:
        a, b, k = f()
        if a <= t < b:
            img, feet = SPR[who][k]
            d = min(t - a, b - t)
            pop = 1 + .07 * max(0, 1 - d / .12)                            # little squash-pop on the swap
            return (img, feet), pop, k
    return None

def is_walking(t):
    return inside(t, "walk") or (inside(t, "L3") and t > E("L3") - .6)

def pup_pose(t, who):
    """pose for the v2 puppets. Angles: + = counter-clockwise. arm out: arm_l +, arm_r -. ears up: ear_l +, ear_r -"""
    ph = 0.0 if who == "Z" else 1.3
    e = env(who, t)
    x, lift, _, _, _ = kid_state(t, who)
    _, lift0, _, _, _ = kid_state(t - 1 / FPS, who)
    vel = (lift - lift0) * FPS if lift0 > -200 and lift > -200 else 0
    spread = clamp(-vel * .014, -9, 12)              # ears flap up when falling
    p = {}
    sway = 3 * math.sin(2 * math.pi * .8 * t + ph)
    p["ear_l"] = sway + spread; p["ear_r"] = sway - spread
    p["head_tilt"] = 2.2 * math.sin(2 * math.pi * .55 * t + ph) + 4 * e * math.sin(t * 10 + ph)
    p["top"] = -1.4 * p["head_tilt"] + 4 * math.sin(2 * math.pi * 1.1 * t + ph) + spread * .5
    p["arm_r"] = 4 * math.sin(2 * math.pi * .9 * t + ph) - 16 * e * abs(math.sin(t * 7 + ph))     # talking gestures
    p["arm_l"] = -4 * math.sin(2 * math.pi * .9 * t + ph + 1) + 12 * e * abs(math.sin(t * 6 + 1 + ph))
    p["tail"] = 9 * math.sin(2 * math.pi * 1.5 * t + ph)
    p["leg_r"] = 3 * e * math.sin(t * 8 + ph); p["foot_r"] = 10 * e * max(0, math.sin(t * 8 + ph))  # foot tap
    p["head_dy"] = 0
    if is_walking(t):
        k = clamp(min(t - S("walk") + .6, E("walk") - t) / .35) if t >= S("walk") else clamp((t - (E("L3") - .6)) / .35)
        w = p_walk(t, ph / (2 * math.pi), rate=2.0)
        for key, v in w.items(): p[key] = p.get(key, 0) * (1 - k) + v * k
    air = clamp(lift / 140) if lift > 0 and not is_walking(t) else 0
    if air:                                           # jump: arms up and out, legs tucked
        p["arm_l"] += 34 * air; p["arm_r"] -= 34 * air
        p["leg_l"] = p.get("leg_l", 0) - 8 * air; p["leg_r"] = p.get("leg_r", 0) + 8 * air
        p["ear_l"] += 8 * air; p["ear_r"] -= 8 * air
    if who == "Z" and inside(t, "L17"):                # giggle
        p["head_tilt"] += 5 * math.sin(t * 16); p["arm_l"] += 8 * math.sin(t * 16); p["tail"] += 12 * math.sin(t * 20)
    if who == "T" and inside(t, "L12"):                # "Ewww!" recoil
        p["head_tilt"] += 6; p["arm_l"] += 18; p["arm_r"] -= 18; p["head_dy"] = 10
    if who == "T" and S("nibble") + .8 < t < E("nibble"):   # ticklish
        p["head_tilt"] += 4 * math.sin(t * 30); p["arm_r"] += 12 * math.sin(t * 22); p["arm_l"] += 12 * math.sin(t * 22 + 1)
        p["top"] += 12 * math.sin(t * 26)
    if who == "T" and inside(t, "L16"):                # "Those are MY leaves!" - arms flail
        p["arm_r"] -= 22 * abs(math.sin(t * 15)); p["arm_l"] += 22 * abs(math.sin(t * 15 + 2))
    if who == "Z" and inside(t, "L5"):                  # "Ooh, look!" - reach toward the spots
        p["arm_r"] -= 34 * ease(seg(t, S("L5"), S("L5") + .4)); p["head_tilt"] -= 4
    if S("tongue") + .3 < t < S("tongue") + 1.0:      # surprise
        p["ear_l"] += 10; p["ear_r"] -= 10; p["arm_l"] += 14; p["arm_r"] -= 14
    # listeners turn their head toward whoever talks
    other = "T" if who == "Z" else "Z"
    if e < .02 and env(other, t) > .02: p["head_tilt"] += -3 if who == "Z" else 3
    if e < .02 and env("G", t) > .02: p["head_tilt"] -= 4
    p["ear_l"] = clamp(p["ear_l"], -14, 16); p["ear_r"] = clamp(p["ear_r"], -16, 14); p["tail"] = clamp(p["tail"], -16, 16)
    for b_ in ("arm_r", "arm_l"): p[b_] = clamp(p[b_], -40, 40)
    # mouth
    if e > .02: mouth = clamp((.12 + 1.1 * e) * (.5 + .5 * abs(math.sin(t * 13 + ph))))
    else: mouth = 0.0
    happy = False
    if (who == "Z" and inside(t, "L17")) or (S("L18") <= t < E("L18") + .3): mouth = max(mouth, .8); happy = True
    if S("tongue") + .3 < t < S("tongue") + 1.0: mouth = 1.0
    if who == "T" and S("nibble") + .8 < t < E("nibble"): mouth = .5 + .4 * abs(math.sin(t * 12)); happy = True
    if who == "T" and S("L12") + .1 < t < S("L12") + .9: happy = True
    p["blink"] = _blink(t, who); p["happy"] = happy
    p["mouth"] = mouth
    return p

def draw_shadow(fr, x, lift, w):
    if lift < -200: return
    k = 1 / (1 + max(0, lift) / 250)
    sh = Image.new("RGBA", (int(w * 2.6), 100), (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
    c = sh.width / 2; d.ellipse((c - w * k, 50 - 20 * k, c + w * k, 50 + 20 * k), fill=(90, 40, 20, int(110 * k)))
    fr.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (int(x - c), GROUND - 50))

def draw_char(fr, rend, x, lift=0, sx=1, sy=1, angle=0):
    """rend = (img, feet point) from the puppet; feet sit at (x, GROUND - lift)"""
    img, (fx, fy) = rend
    if abs(sx - 1) > .002 or abs(sy - 1) > .002:
        w, h = max(1, int(img.width * sx)), max(1, int(img.height * sy))
        img = img.resize((w, h), Image.BILINEAR); fx, fy = fx * sx, fy * sy
    if abs(angle) > .2:
        img = img.rotate(angle, resample=Image.BICUBIC, center=(fx, fy))
    fr.alpha_composite(img, (int(x - fx), int(GROUND - lift - fy)))

def hop(t, t0, t1, peak):
    k = seg(t, t0, t1); return 4 * peak * k * (1 - k) if t0 <= t <= t1 else 0
def squash(t, t0, d=.22, amt=.13):
    if not (t0 <= t <= t0 + d): return 1, 1
    s = math.sin(math.pi * (t - t0) / d); return 1 + amt * s, 1 - amt * s

def kid_state(t, who):
    """x, lift, sx, sy, angle"""
    base = ZX if who == "Z" else TX
    ph = 0 if who == "Z" else 1.3
    t_in = .2 if who == "Z" else .5
    if t < t_in: return base, -900, 1, 1, 0
    if t < t_in + .8:
        k = seg(t, t_in, t_in + .8); return base, -700 * (1 - ease_out(k)) + 130 * math.sin(math.pi * k), 1, 1, 0
    bob = math.sin(t * 2 * math.pi * 1.4 + ph)
    x, lift, sx, sy, ang = base, 0, 1 + .012 * bob, 1 - .018 * bob, 0
    a, b = squash(t, t_in + .8)
    sx, sy = sx * a, sy * b
    e = env(who, t)
    sy *= 1 + .025 * e; sx *= 1 - .015 * e; lift += 8 * e; ang += 1.5 * e * math.sin(t * 9 + ph)
    # walking: hop-steps while the world scrolls
    if inside(t, "walk") or inside(t, "L3") and t > E("L3") - .6:
        k = t * 2 * math.pi * 2.0 + ph
        ang += 1.5 * math.sin(k)
    # reactions
    if who == "T":
        lift += hop(t, S("L7"), S("L7") + .55, 120)
        if inside(t, "L12"): ang += 6 * math.sin(t * 40); sx *= 1.02
        if inside(t, "nibble") and t > S("nibble") + .8: ang += 7 * math.sin(t * 34); lift += 8 * abs(math.sin(t * 20))
        lift += hop(t, S("L16"), S("L16") + .5, 90)
    if who == "Z":
        if inside(t, "L17"): lift += 22 * abs(math.sin(t * 14)); ang += 5 * math.sin(t * 14)
    for key in ("tongue",):
        a, b = squash(t, S(key) + .35, .3, .18); sx *= a; sy *= b
    lift += hop(t, S("L18"), S("L18") + .6, 170)
    lift += hop(t, S("end") + .3, S("end") + .9, 150)
    return x, lift, sx, sy, ang

# ------------------------------------------------------------ Twiga the giraffe
G_BODY = (255, 196, 92); G_SPOT = (196, 112, 48); G_LINE = (120, 66, 30); G_SNOUT = (255, 226, 165)
TONGUE = (92, 78, 180)
TALL, LOW, ACACIA, NIBBLE = (-230, 370), (-215, 880), (-165, 505), (-250, 1080)
HS = 1.45  # head scale
rs = random.Random(9)
BODY_SPOTS = [(rs.uniform(-120, 120), rs.uniform(-55, 50), rs.uniform(22, 32)) for _ in range(9)]
NECK_SPOTS = [(0.12 + i * 0.085, (-1) ** i * 0.28, 0.32) for i in range(9)]

def giraffe_state(t):
    """returns dict: bx (body x), head offset (dx, y), walk phase, tongue 0..1, mouth 0..1, blink, leaf_in_mouth"""
    st = dict(bx=1700, head=TALL, walk=0, tongue=0, mouth=0, blink=False, leaf=False, chomp=0, visible=False, tail=math.sin(t * 2.2))
    if t < S("L5"): return st
    st["visible"] = True
    # walk in
    if t < E("giraffe_enter"):
        k = seg(t, S("L5"), E("giraffe_enter"))
        st["bx"] = lerp(1500, 900, ease_out(k)); st["walk"] = t * 5 * (1 - k)
        return st
    st["bx"] = 900
    # leaving at the end
    if t >= S("end"):
        k = seg(t, S("end") + .6, E("end"))
        st["bx"] = lerp(900, 1700, ease(k) ** 1.2); st["walk"] = t * 5 * (k > 0)
        st["head"] = lerp2(LOW, TALL, ease(seg(t, S("end"), S("end") + .9)))
        st["tail"] = math.sin(t * 5)
        return st
    head = TALL
    if t >= S("giraffe_lower"): head = lerp2(TALL, LOW, ease(seg(t, S("giraffe_lower"), E("giraffe_lower"))))
    if t >= S("fact"): head = lerp2(LOW, ACACIA, ease(seg(t, S("fact"), S("fact") + 1.0)))
    if t >= S("nibble"): head = lerp2(ACACIA, NIBBLE, ease(seg(t, S("nibble"), S("nibble") + .8)))
    if t >= S("L16"): head = lerp2(NIBBLE, LOW, ease(seg(t, S("L16"), S("L16") + .6)))
    st["head"] = (head[0], head[1] + 6 * math.sin(t * 2.4))
    # tongue: out for the blue-tongue gag, and to grab acacia leaves
    tg = ease(seg(t, S("tongue"), S("tongue") + .5)) * (1 - ease(seg(t, S("L13"), S("L13") + .4)))
    tg = max(tg, ease(seg(t, S("fact") + .8, S("fact") + 1.2)) * (1 - ease(seg(t, S("fact") + 1.9, S("fact") + 2.3))))
    st["tongue"] = tg
    st["mouth"] = env("G", t)
    if S("fact") + 2.0 < t < E("fact") or (S("nibble") + .8 < t < E("nibble")):
        st["chomp"] = abs(math.sin(t * 16)); st["mouth"] = max(st["mouth"], .5 * st["chomp"])
    st["leaf"] = S("L16") <= t < S("L18")
    st["blink"] = (t % 3.3) < .12
    return st

def _neck_pts(p0, p1, p2, n=26):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
             (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]) for u in np.linspace(0, 1, n)]

def draw_giraffe(fr, t, st):
    if not st["visible"]: return
    SS = 2  # supersample for smooth edges
    bx = st["bx"]; by = GROUND - 445
    hx, hy = bx + st["head"][0], st["head"][1]
    x0 = int(min(hx - 330, bx - 260)); x1 = int(bx + 300); y0 = int(min(hy - 200, 300)); y1 = GROUND + 20
    if x0 >= W or x1 <= 0: return
    Lw, Lh = (x1 - x0) * SS, (y1 - y0) * SS
    lay = Image.new("RGBA", (Lw, Lh), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    P = lambda x, y: ((x - x0) * SS, (y - y0) * SS)
    def ell(cx, cy, rx, ry, fill, ol=5):
        if ol: d.ellipse((*P(cx - rx - ol, cy - ry - ol), *P(cx + rx + ol, cy + ry + ol)), fill=G_LINE)
        d.ellipse((*P(cx - rx, cy - ry), *P(cx + rx, cy + ry)), fill=fill)
    def thick(pts, w, fill):
        d.line([P(*p) for p in pts], fill=fill, width=int(w * SS), joint="curve")
        for p in (pts[0], pts[-1]): d.ellipse((*P(p[0] - w / 2, p[1] - w / 2), *P(p[0] + w / 2, p[1] + w / 2)), fill=fill)
    # tail
    tw = st["tail"]
    thick([(bx + 160, by - 30), (bx + 190 + 10 * tw, by + 40), (bx + 200 + 18 * tw, by + 110)], 8, G_LINE)
    ell(bx + 202 + 18 * tw, by + 125, 12, 20, (110, 60, 30), 0)
    # legs (back pair darker, behind)
    for i, (lx, dark) in enumerate([(95, True), (-95, True), (125, False), (-60, False)]):
        sw = 26 * math.sin(st["walk"] * 2 * math.pi * .5 + i * math.pi / 2 + (math.pi if i % 2 else 0)) if st["walk"] else 0
        top = (bx + lx, by + 40); foot = (bx + lx + sw, GROUND - 8)
        col = (235, 175, 80) if dark else G_BODY
        thick([top, foot], 46, G_LINE); thick([top, foot], 36, col)
        d.rounded_rectangle((*P(foot[0] - 22, foot[1] - 22), *P(foot[0] + 22, foot[1] + 10)), 8 * SS, fill=(100, 60, 35))
    # neck (behind body edge but drawn first so body overlaps base)
    p0 = (bx - 115, by - 40); p2 = (hx + 25 * HS, hy + 30 * HS); p1 = (bx - 150, lerp(by, hy, .45))
    pts = _neck_pts(p0, p1, p2)
    for k, p in enumerate(pts):
        r = lerp(64, 42, k / (len(pts) - 1)) + 5
        d.ellipse((*P(p[0] - r, p[1] - r), *P(p[0] + r, p[1] + r)), fill=G_LINE)
    # mane
    for k, p in enumerate(pts[2:-2]):
        u = (k + 2) / (len(pts) - 1)
        q = pts[min(len(pts) - 1, k + 3)]; dx, dy = q[0] - p[0], q[1] - p[1]; n = math.hypot(dx, dy) or 1
        nx, ny = dy / n, -dx / n
        if nx < 0: nx, ny = -nx, -ny
        r = lerp(64, 42, u)
        ell(p[0] + nx * r * .95, p[1] + ny * r * .95, 13, 13, (170, 90, 40), 0)
    for k, p in enumerate(pts):
        r = lerp(64, 42, k / (len(pts) - 1))
        d.ellipse((*P(p[0] - r, p[1] - r), *P(p[0] + r, p[1] + r)), fill=G_BODY)
    for (u, side, rr) in NECK_SPOTS:
        i = int(u * (len(pts) - 1)); p = pts[i]; q = pts[min(len(pts) - 1, i + 1)]
        dx, dy = q[0] - p[0], q[1] - p[1]; n = math.hypot(dx, dy) or 1
        r = lerp(64, 42, u)
        cx, cy = p[0] + dy / n * side * r, p[1] - dx / n * side * r
        ell(cx, cy, r * rr * 1.1, r * rr, G_SPOT, 0)
    # body
    ell(bx, by, 175, 98, G_BODY)
    ell(bx - 10, by + 45, 120, 35, (255, 214, 130), 0)
    for (sx_, sy_, r) in BODY_SPOTS: ell(bx + sx_, by + sy_ - 8, r * 1.2, r * .9, G_SPOT, 0)
    # head (all head geometry scaled by HS)
    _ell = ell
    def ell(cx, cy, rx, ry, fill, ol=5): _ell(cx, cy, rx * HS, ry * HS, fill, ol)
    _thick = thick
    def thick(pts, w, fill): _thick(pts, w * HS, fill)
    ell(hx + 55 * HS, hy - 35 * HS, 30, 16, G_BODY)                                # ear
    ell(hx + 55 * HS, hy - 35 * HS, 18, 8, (255, 170, 140), 0)
    for ox in (-8, 22):                                                  # ossicones
        thick([(hx + ox * HS, hy - 40 * HS), (hx + ox * HS + 4, hy - 88 * HS)], 18, G_LINE); thick([(hx + ox * HS, hy - 40 * HS), (hx + ox * HS + 4, hy - 86 * HS)], 11, G_BODY)
        ell(hx + ox * HS + 4, hy - 92 * HS, 12, 12, (110, 60, 30), 0)
    ell(hx, hy, 66, 52, G_BODY)
    ell(hx - 50 * HS, hy + 22 * HS, 50, 38, G_SNOUT)
    ell(hx + 30 * HS, hy - 30 * HS, 14, 10, G_SPOT, 0)
    ell(hx - 72 * HS, hy + 10 * HS, 5, 7, (120, 70, 40), 0); ell(hx - 50 * HS, hy + 8 * HS, 5, 7, (120, 70, 40), 0)   # nostrils
    # eyes
    for ex in (-26, 14):
        if st["blink"]:
            d.arc((*P(hx + ex * HS - 15, hy - 22 * HS), *P(hx + ex * HS + 15, hy - 2 * HS)), 20, 160, fill=(40, 25, 20), width=4 * SS)
        else:
            ell(hx + ex * HS, hy - 16 * HS, 16, 19, (255, 255, 255), 3)
            ell(hx + ex * HS - 3, hy - 13 * HS, 11, 13, (40, 25, 20), 0)
            ell(hx + ex * HS - 7, hy - 19 * HS, 4.5, 4.5, (255, 255, 255), 0)
            d.line((*P(hx + ex * HS - 14, hy - 33 * HS), *P(hx + ex * HS - 20, hy - 40 * HS)), fill=(40, 25, 20), width=3 * SS)
    ell(hx + 34 * HS, hy + 8 * HS, 13, 8, (255, 150, 140), 0)                     # blush
    # mouth / tongue
    mx, my = hx - 58 * HS, hy + 42 * HS; mo = st["mouth"]
    if mo > .08 or st["tongue"] > .02:
        ell(mx, my, 20, 5 + 12 * max(mo, st["tongue"] * .6), (110, 40, 50), 0)
    else:
        d.arc((*P(mx - 22, my - 14), *P(mx + 22, my + 8)), 20, 160, fill=(110, 60, 40), width=4 * SS)
    tg = st["tongue"]
    if tg > .02:
        L = 170 * tg
        tp = [(mx - 6, my + 4)]
        for k in range(1, 9):
            u = k / 8; tp.append((mx - 6 - L * u * .55 + 8 * math.sin(t * 9 + u * 4) * u, my + 4 + L * u * .85))
        thick(tp, 22, TONGUE); thick(tp[:-1], 10, (120, 105, 210))
    if st["leaf"]:
        d.polygon([P(mx - 10, my), P(mx - 70, my - 20), P(mx - 95, my + 5), P(mx - 60, my + 22)], fill=(80, 190, 70))
        d.line((*P(mx - 10, my), *P(mx - 90, my + 3)), fill=(50, 140, 50), width=3 * SS)
    lay = lay.resize((Lw // SS, Lh // SS), Image.LANCZOS)
    fr.alpha_composite(lay, (x0, y0))
    return (hx, hy)

# ------------------------------------------------------------ particles
class Particles:
    def __init__(self): self.p = []
    def emit(self, x, y, n, colors, speed=4, life=1.0, size=10, gravity=0.0, kind="star", up=0):
        for _ in range(n):
            a = random.uniform(0, 2 * math.pi); v = random.uniform(.3, 1) * speed
            self.p.append(dict(x=x, y=y, vx=math.cos(a) * v, vy=math.sin(a) * v - up, life=life, age=0,
                               col=random.choice(colors), size=size * random.uniform(.6, 1.2), g=gravity, kind=kind, rot=random.uniform(0, 6)))
    def step(self):
        for q in self.p: q["x"] += q["vx"]; q["y"] += q["vy"]; q["vy"] += q["g"]; q["age"] += 1 / FPS; q["rot"] += .2
        self.p = [q for q in self.p if q["age"] < q["life"]]
    def draw(self, fr):
        if not self.p: return
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for q in self.p:
            k = 1 - q["age"] / q["life"]; s = q["size"] * (.4 + .6 * k); col = q["col"] + (int(255 * min(1, k * 1.5)),)
            if q["kind"] == "heart": heart(d, q["x"], q["y"], s, col)
            elif q["kind"] == "leaf":
                c, sn = math.cos(q["rot"]), math.sin(q["rot"])
                pts = [(q["x"] + c * dx - sn * dy, q["y"] + sn * dx + c * dy) for dx, dy in [(-s, 0), (0, -s * .45), (s, 0), (0, s * .45)]]
                d.polygon(pts, fill=col)
            elif q["kind"] == "dust": d.ellipse((q["x"] - s, q["y"] - s, q["x"] + s, q["y"] + s), fill=col)
            else: star(d, q["x"], q["y"], s, col)
        fr.alpha_composite(lay)

def star(d, x, y, r, col, pts=4):
    poly = []
    for i in range(pts * 2):
        a = i * math.pi / pts - math.pi / 2; rr = r if i % 2 == 0 else r * .38
        poly.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    d.polygon(poly, fill=col)
def heart(d, x, y, s, col):
    d.ellipse((x - s, y - s * .6, x, y + s * .3), fill=col); d.ellipse((x, y - s * .6, x + s, y + s * .3), fill=col)
    d.polygon([(x - s * .97, y - s * .05), (x + s * .97, y - s * .05), (x, y + s)], fill=col)

# ------------------------------------------------------------ UI: bubbles, cards, titles
WHO = {"Z": ("Zawi", (142, 72, 220)), "T": ("Tawi", (214, 110, 20)), "G": ("Twiga", (196, 112, 48)), "E": ("Tembo", (150, 100, 200)), "ZT": ("Zawi & Tawi", (60, 160, 70))}
F_BUB, F_NAME = font(58, "SemiBold"), font(38, "Bold")
BUBBLE_Y = 700   # bottom of caption bubbles

def wrap(text, f, maxw, d):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=f) <= maxw: cur = test
        else: lines.append(cur); cur = w
    lines.append(cur); return lines

def draw_bubble(fr, t, L, target):
    sc = ease_back(seg(t, L["t0"], L["t0"] + .22)) * (1 - ease(seg(t, L["t1"] + .15, L["t1"] + .33)))
    if sc <= .01: return
    tmp = ImageDraw.Draw(fr)
    lines = wrap(L["text"], F_BUB, 700, tmp); lh = 70
    tw = max(tmp.textlength(l, font=F_BUB) for l in lines)
    bw, bh = int(tw + 90), int(lh * len(lines) + 56)
    name, col = WHO[L["who"]]
    bx = clamp(target[0], bw / 2 + 40, W - bw / 2 - 40)
    Sx = Image.new("RGBA", (bw + 40, bh + 160), (0, 0, 0, 0)); d = ImageDraw.Draw(Sx)
    ox, oy = 20, 40
    tail_x = ox + bw / 2 + clamp(target[0] - bx, -bw / 2 + 60, bw / 2 - 60)
    tip = (ox + bw / 2 + clamp(target[0] - bx, -bw / 2 + 20, bw / 2 - 20), oy + bh + 90)
    d.rounded_rectangle((ox + 4, oy + 8, ox + bw + 4, oy + bh + 8), 40, fill=(60, 20, 0, 60))
    d.polygon([(tail_x - 30, oy + bh - 6), (tail_x + 30, oy + bh - 6), tip], fill=col)
    d.rounded_rectangle((ox, oy, ox + bw, oy + bh), 40, fill=col)
    d.polygon([(tail_x - 21, oy + bh - 10), (tail_x + 21, oy + bh - 10), (tip[0] + (tail_x - tip[0]) * .25, tip[1] - 22)], fill="white")
    d.rounded_rectangle((ox + 7, oy + 7, ox + bw - 7, oy + bh - 7), 34, fill="white")
    # karaoke-style: words light up as they're spoken
    words_total = len(L["text"].split()); prog = seg(t, L["t0"], L["t1"] - .1) * words_total
    wi = 0
    for i, l in enumerate(lines):
        x = ox + bw / 2 - tmp.textlength(l, font=F_BUB) / 2; y = oy + 28 + lh * i + lh / 2
        for wd in l.split():
            c = (60, 45, 80) if wi < prog + .5 else (175, 165, 185)
            d.text((x, y), wd, font=F_BUB, fill=c, anchor="lm"); x += tmp.textlength(wd + " ", font=F_BUB); wi += 1
    nw = tmp.textlength(name, font=F_NAME) + 44
    d.rounded_rectangle((ox + 30, oy - 30, ox + 30 + nw, oy + 22), 26, fill=col)
    d.text((ox + 30 + nw / 2, oy - 4), name, font=F_NAME, fill="white", anchor="mm")
    Sx = Sx.resize((max(1, int(Sx.width * sc)), max(1, int(Sx.height * sc))), Image.BILINEAR)
    fr.alpha_composite(Sx, (int(bx - Sx.width / 2), int(BUBBLE_Y - (bh + 40) * sc)))

def word_card(fr, t, t0, t1, word, meaning, y=330):
    sc = ease_back(seg(t, t0, t0 + .3)) * (1 - ease(seg(t, t1 - .25, t1)))
    if sc <= .01: return
    C = Image.new("RGBA", (760, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(C)
    d.rounded_rectangle((8, 14, 752, 222), 50, fill=(80, 30, 0, 70))
    d.rounded_rectangle((0, 0, 744, 208), 50, fill=(255, 248, 225), outline=(230, 120, 40), width=8)
    # little kanga-pattern stripe
    for i in range(14):
        d.polygon([(60 + i * 46, 0), (83 + i * 46, 22), (106 + i * 46, 0)], fill=[(230, 120, 40), (60, 160, 70), (142, 72, 220)][i % 3])
    d.text((372, 46), "SWAHILI WORD", font=font(34, "Bold"), fill=(60, 160, 70), anchor="mm")
    d.text((372, 118), word, font=font(84, "Bold"), fill=(214, 90, 20), anchor="mm", stroke_width=3, stroke_fill="white")
    d.text((372, 178), "= " + meaning, font=font(46, "SemiBold"), fill=(110, 60, 190), anchor="mm")
    C = C.resize((max(1, int(760 * sc)), max(1, int(230 * sc))), Image.BILINEAR)
    fr.alpha_composite(C, (int(W / 2 - C.width / 2), int(y - C.height / 2)))

def fact_card(fr, t):
    t0, t1 = S("fact") + .9, E("fact") + .3
    sc = ease_back(seg(t, t0, t0 + .35)) * (1 - ease(seg(t, t1 - .3, t1)))
    if sc <= .01: return
    C = Image.new("RGBA", (860, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(C)
    d.rounded_rectangle((10, 16, 850, 296), 50, fill=(60, 20, 0, 70))
    d.rounded_rectangle((0, 0, 840, 280), 50, fill=(255, 220, 90), outline="white", width=8)
    d.rounded_rectangle((260, -30, 580, 50), 36, fill=(230, 70, 60))
    d.text((420, 12), "FUN FACT!", font=font(44, "Bold"), fill="white", anchor="mm")
    d.text((420, 120), "A giraffe's tongue is", font=font(54, "SemiBold"), fill=(90, 50, 20), anchor="mm")
    d.text((420, 195), "up to 50 cm long!", font=font(66, "Bold"), fill=(92, 78, 180), anchor="mm", stroke_width=3, stroke_fill="white")
    star(d, 70, 70, 30, (255, 255, 255)); star(d, 780, 220, 26, (255, 255, 255))
    C = C.resize((max(1, int(860 * sc)), max(1, int(330 * sc))), Image.BILINEAR)
    fr.alpha_composite(C, (int(W / 2 - C.width / 2), int(800 - C.height / 2)))

def title_block(fr, cy, sc, alpha=1.0, ep=True):
    Lb = Image.new("RGBA", (1040, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(Lb)
    d.text((300, 140), "Zawi", font=font(150), fill=(142, 72, 220), stroke_width=14, stroke_fill="white", anchor="mm")
    d.text((515, 150), "&", font=font(110), fill=(60, 160, 70), stroke_width=12, stroke_fill="white", anchor="mm")
    d.text((735, 140), "Tawi", font=font(150), fill=(225, 115, 20), stroke_width=14, stroke_fill="white", anchor="mm")
    d.rounded_rectangle((180, 255, 860, 355), 50, fill=(230, 110, 40), outline="white", width=7)
    for i in range(12):
        d.polygon([(230 + i * 52, 255), (256 + i * 52, 277), (282 + i * 52, 255)], fill=(255, 210, 80))
    d.text((520, 314), "SAFARI ADVENTURES", font=font(58), fill="white", anchor="mm")
    if ep: d.text((520, 430), "Ep. 2: Meet Tembo!", font=font(64, "SemiBold"), fill="white", stroke_width=8, stroke_fill=(110, 60, 190), anchor="mm")
    Lb = Lb.resize((max(1, int(1040 * sc)), max(1, int(520 * sc))), Image.BILINEAR)
    if alpha < 1: Lb.putalpha(Lb.getchannel("A").point(lambda v: int(v * alpha)))
    fr.alpha_composite(Lb, (int(W / 2 - Lb.width / 2), int(cy - Lb.height / 2)))

def draw_title(fr, t):
    if t > E("title") + .5: return
    title_block(fr, 380, ease_back(seg(t, .1, .6)), 1 - ease(seg(t, E("title"), E("title") + .5)))

def draw_endcard(fr, t):
    if t < S("end") + 1.0: return
    k = ease(seg(t, S("end") + 1.0, S("end") + 1.5))
    fr.alpha_composite(Image.new("RGBA", (W, H), (70, 30, 90, int(140 * k))))
    title_block(fr, 330, ease_back(seg(t, S("end") + 1.1, S("end") + 1.6)), 1, ep=False)
    kk = ease_back(seg(t, S("end") + 1.5, S("end") + 1.9))
    if kk > .01:
        C = Image.new("RGBA", (820, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(C)
        d.rounded_rectangle((0, 0, 820, 520), 50, fill=(255, 248, 225), outline=(230, 120, 40), width=8)
        d.text((410, 60), "Words we learned today", font=font(50), fill=(60, 160, 70), anchor="mm")
        for i, (_, w_, m) in enumerate(WORDS):
            y = 140 + i * 78
            d.text((380, y), w_, font=font(58), fill=(214, 90, 20), anchor="rm")
            d.text((410, y), "= " + m, font=font(52, "SemiBold"), fill=(110, 60, 190), anchor="lm")
        d.rounded_rectangle((110, 550, 710, 640), 45, fill=(235, 70, 60))
        d.text((410, 595), "Follow for more safaris!", font=font(50), fill="white", anchor="mm")
        C = C.resize((max(1, int(820 * kk)), max(1, int(640 * kk))), Image.BILINEAR)
        fr.alpha_composite(C, (int(W / 2 - C.width / 2), int(900 - C.height / 2)))

def birds(fr, t):
    d = ImageDraw.Draw(fr)
    for i in range(4):
        x = (t * 55 + i * 260) % (W + 200) - 100; y = 520 + 40 * i + 15 * math.sin(t * 2 + i)
        f = 10 * math.sin(t * 10 + i)
        d.line((x - 18, y - f, x, y, x + 18, y - f), fill=(110, 70, 90), width=4, joint="curve")

# ------------------------------------------------------------ render
def render(sink, preview=None):
    global LAYERS
    LAYERS = make_layers()
    parts = Particles(); done = set()
    n = int(DUR * FPS)
    for i in range(n):
        t = i / FPS
        if preview is not None and not any(abs(t - p) < .5 / FPS for p in preview):
            # still advance particles for previews to stay representative-ish
            continue
        fr = background(camera(t))
        birds(fr, t)
        zs, ts, gs = kid_state(t, "Z"), kid_state(t, "T"), giraffe_state(t)
        draw_shadow(fr, zs[0], zs[1], 140); draw_shadow(fr, ts[0], ts[1], 140)
        if gs["visible"]:
            for lx in (95, -95, 125, -60): draw_shadow(fr, gs["bx"] + lx, 0, 45)
        head = draw_giraffe(fr, t, gs)
        for who, st in (("Z", zs), ("T", ts)):
            kp = key_pose(t, who)
            if kp:
                (rend, pop, kidx) = kp; x, lift, sx, sy, ang = st
                br = 1 + .015 * math.sin(t * 7 + (0 if who == "Z" else 2))      # keep the held pose alive
                if kidx == 7: ang += 6 * math.sin(t * 2 * math.pi * .85 + (0 if who == "Z" else math.pi))   # sway to the music
                if kidx == 8: lift += 10 * abs(math.sin(t * 12))                                     # bouncy claps
                if kidx == 6: lift += 25 * abs(math.sin(t * 6))                                      # happy skip
                draw_char(fr, rend, x, lift, sx * pop * br, sy / pop / br, ang + 2.5 * math.sin(t * 5))
            else:
                draw_char(fr, RIGS_[who].draw(pup_pose(t, who)), *st)

        # particle events
        def ev(name, at, fn):
            if name not in done and t >= at: done.add(name); fn()
        ev("zin", 1.0, lambda: parts.emit(ZX, GROUND - 10, 14, [(200, 160, 255), (255, 255, 255)], 8, .6, 14, up=2))
        ev("tin", 1.3, lambda: parts.emit(TX, GROUND - 10, 14, [(255, 210, 90), (255, 255, 255)], 8, .6, 14, up=2))
        if inside(t, "walk") and i % 3 == 0:
            for x in (ZX, TX): parts.emit(x - 40, GROUND - 5, 1, [(215, 150, 100)], 2, .6, 12, kind="dust", up=1)
        if gs["visible"] and gs["walk"] and i % 4 == 0:
            parts.emit(gs["bx"] + random.choice([-95, 125]), GROUND - 5, 2, [(215, 150, 100)], 3, .7, 14, kind="dust", up=1)
        if head is not None:
            if (S("fact") + 1.0 < t < S("fact") + 2.2) and i % 3 == 0:
                parts.emit(head[0] - 70, head[1] + 40, 2, [(90, 170, 60), (130, 200, 80)], 4, 1.0, 16, .25, kind="leaf")
            if S("nibble") + .8 < t < E("nibble") and i % 2 == 0:
                parts.emit(TX - 10, GROUND - CHAR_H + 30, 2, [(80, 190, 70), (140, 220, 90)], 6, 1.0, 18, .3, kind="leaf", up=3)
        ev("tongue", S("tongue") + .3, lambda: parts.emit(gs["bx"] - 290, 950, 12, [(140, 120, 230), (255, 255, 255)], 7, .8, 16))
        ev("yay", S("L18") + .3, lambda: [parts.emit(x, GROUND - 350, 18, [(255, 120, 180), (255, 220, 80), (150, 120, 255)], 9, 1.2, 18, .25, kind="heart") for x in (ZX, TX)])
        ev("end", S("end") + 1.5, lambda: parts.emit(W / 2, 900, 40, [(255, 220, 80), (255, 255, 255), (230, 120, 40)], 14, 1.4, 20, .3))
        parts.step(); parts.draw(fr)

        # UI
        for L in LINES:
            if L["t0"] <= t < L["t1"] + .35:
                if L["who"] == "ZT": tgt = ((ZX + TX) / 2, GROUND - CHAR_H)
                elif L["who"] == "G": tgt = (head[0] - 60, head[1] - 60) if head else (W - 100, 400)
                else: tgt = (ZX if L["who"] == "Z" else TX, GROUND - CHAR_H)
                draw_bubble(fr, t, L, tgt)
        for key, w_, m in WORDS:
            word_card(fr, t, S(key) + .2, (E(key) + .35) if key != "L20" else S("end") + 1.0, w_, m)
        fact_card(fr, t)
        draw_title(fr, t); draw_endcard(fr, t)

        if preview is not None: fr.convert("RGB").save(os.path.join(HERE, "output", f"sp_{t:05.2f}.png"))
        else: sink.write(fr.convert("RGB").tobytes())

# ------------------------------------------------------------ audio: kalimba + drums + sfx, ducked under voices
def make_audio(path):
    n = int(DUR * SR); mix = np.zeros(n); tt = np.arange(n) / SR
    rnd = np.random.default_rng(1)
    note = lambda m: 440 * 2 ** ((m - 69) / 12)
    def envl(L, a=.004, r=.3): x = np.arange(L) / SR; return np.minimum(1, x / a) * np.exp(-x / r)
    def put(buf, sig, at, g=1.0):
        s = int(at * SR)
        if s >= len(buf) or s < 0: return
        e = min(len(buf), s + len(sig)); buf[s:e] += sig[:e - s] * g
    def kalimba(f, L=.9):
        x = np.arange(int(L * SR)) / SR
        s = np.sin(2 * np.pi * f * x) * np.exp(-x / .45) + .35 * np.sin(2 * np.pi * f * 5.95 * x) * np.exp(-x / .05) + .15 * np.sin(2 * np.pi * f * 3 * x) * np.exp(-x / .12)
        return s * np.minimum(1, x / .002)
    def drum(f0, L=.35, decay=.12):
        x = np.arange(int(L * SR)) / SR
        return np.sin(2 * np.pi * np.cumsum(f0 * (1 + 1.5 * np.exp(-x * 40))) / SR) * np.exp(-x / decay)
    def slap():
        x = int(.06 * SR); return rnd.standard_normal(x) * envl(x, .001, .012)
    music = np.zeros(n)
    bpm = 104; beat = 60 / bpm
    # pentatonic kalimba riff (C major pentatonic), call-and-response feel
    riff = [72, 76, 79, 76, 81, 79, 76, 74, 72, 74, 76, 79, 76, 74, 72, 67]
    bass = [48, 48, 45, 45, 41, 41, 43, 43]
    b, t = 0, 0.0
    while t < DUR:
        put(music, kalimba(note(riff[b % 16]), .9), t, .30)
        if b % 2 == 1: put(music, kalimba(note(riff[(b + 5) % 16] - 12), .7), t + beat / 2, .16)
        if b % 2 == 0: put(music, drum(note(bass[(b // 2) % 8] - 12) , .6, .25), t, .55)
        # djembe pattern: bass on 1, tones/slaps around it
        if b % 4 == 0: put(music, drum(85, .4, .15), t, .55)
        if b % 4 == 2: put(music, drum(180, .25, .07), t, .35)
        put(music, drum(240, .2, .05), t + beat * .75, .22)
        if b % 2 == 1: put(music, slap(), t + beat * .5, .25)
        sh = rnd.standard_normal(int(.04 * SR)) * envl(int(.04 * SR), .001, .01)
        put(music, sh, t + beat * .25, .07); put(music, sh, t + beat * .75, .07)
        b += 1; t += beat
    # duck music under voices
    v = VOICE_TRACK[:n]
    venv = np.convolve(np.abs(v), np.ones(4410) / 4410, "same")
    duck = 1 - .6 * np.clip(venv / (venv.max() * .25 + 1e-9), 0, 1)
    fade = np.clip(tt / .4, 0, 1) * np.clip((DUR - tt) / 1.8, 0, 1)
    mix += music * duck * fade * .5
    mix += v * 1.0

    # SFX
    def sweep(f0, f1, L, r=.15, vib=0):
        x = np.arange(int(L * SR)) / SR
        f = f0 + (f1 - f0) * (x / L) + vib * np.sin(2 * np.pi * 28 * x) * f0 * .1
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * envl(len(x), .003, r)
    pop = lambda: sweep(500, 1400, .09, .05)
    boing = lambda: sweep(180, 620, .35, .2, vib=1)
    def chime(base=84):
        s = np.zeros(int(1.6 * SR))
        for k, m in enumerate([base, base + 4, base + 7, base + 12]): put(s, kalimba(note(m), 1.2), k * .08, 1)
        return s
    def thump():
        x = np.arange(int(.25 * SR)) / SR; return np.sin(2 * np.pi * (70 + 40 * np.exp(-x * 30)) * x) * np.exp(-x * 18)
    def chomp():
        x = int(.07 * SR); return rnd.standard_normal(x) * envl(x, .001, .02) + .5 * sweep(300, 150, .07, .03)
    def slurp():
        return sweep(900, 250, .45, .3) * .6 + sweep(1200, 400, .45, .25) * .3
    add = lambda sig, at, g: put(mix, sig, at, g)
    def splash():
        x = int(1.0 * SR); nz = rnd.standard_normal(x)
        nz = np.convolve(nz, np.ones(6) / 6, "same"); return nz * envl(x, .01, .35)
    add(boing(), .25, .3); add(boing(), .55, .3); add(pop(), .1, .3)
    for L in LINES: add(pop(), L["t0"], .25)
    for key, _, _ in WORDS: add(chime(88), S(key) + .2, .22)
    for k in range(int((E("walk") - S("walk")) * 4)): add(thump(), S("walk") + k * .25, .25)
    for k in range(4): add(thump(), S("rumble") + .1 + k * .4, 1.0)                       # BOOM BOOM
    for k in range(3): add(thump(), S("L7") + .3 + k * .45, .8)
    for k in range(8): add(thump(), S("tembo_enter") + k * .2, .9)                        # Tembo running in
    add(boing(), S("tembo_enter") + 1.6, .4); add(thump(), S("tembo_enter") + 2.15, 1.0)
    add(slurp(), S("L11") + .9, .5); add(slurp(), S("drink") + .1, .6); add(slurp(), S("drink") + .7, .5)
    add(splash(), S("L13") + .5, .7); add(splash(), S("splash") + .2, .5)
    add(boing(), S("L15"), .3); add(chime(79), S("L16") + .6, .3)
    add(boing(), S("L20") + .2, .35); add(chime(84), S("L20") + .3, .3)
    add(chime(84), S("end") + 1.5, .35)
    for k in range(6): add(thump(), S("end") + .6 + k * .5, .35)
    mix = mix / max(1e-6, np.abs(mix).max()) * .9
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())

# ============================================================ Episode 2 overrides
from tembo_rig import Tembo
TEMBO = Tembo(540)
from limbwarp import WalkRig
TEMBO_WALK = WalkRig("tembo", 361 * TEMBO.k)
DANCE_TIP = (235, 108)   # trunk tip in tembo_dance.png (before mirroring)
POND_X = CAM_TRAVEL + 800

_make_layers_ep1 = make_layers
def make_layers():
    L = _make_layers_ep1()
    g, f = L[3]; d = ImageDraw.Draw(g); cx = POND_X
    d.ellipse((cx - 370, 1366, cx + 370, 1502), fill=(150, 112, 78))          # muddy rim
    d.ellipse((cx - 345, 1376, cx + 345, 1492), fill=(64, 142, 200))
    d.ellipse((cx - 310, 1386, cx + 310, 1470), fill=(96, 176, 228))
    d.ellipse((cx - 220, 1394, cx + 60, 1420), fill=(150, 210, 245))           # sky reflection
    for rx in (cx - 360, cx - 330, cx + 330, cx + 352):                       # reeds
        for k in range(5):
            d.line((rx + k * 6, 1440, rx + k * 6 + (k - 2) * 6, 1340 - k * 8), fill=(90, 140, 50), width=5)
    return L

def _load_walk():
    out = {}
    for who, n, nt in (("Z", "zawi", 3), ("T", "tawi", 4)):
        ref, _ = RIGS_[who].draw({}); bb = ref.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox(); ph = bb[3] - bb[1]
        def ld(f):
            im = Image.open(A("walk", f)).convert("RGBA"); k = ph * 1.04 / im.height
            im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS); pad = 50
            c = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0)); c.alpha_composite(im, (pad, pad))
            return c, (c.width / 2, pad + im.height - 6)
        out[who] = {"smile": [ld(f"{n}_walk_smile_{i}.png") for i in range(2)], "talk": [ld(f"{n}_walk_talk_{i}.png") for i in range(nt)]}
    return out
WALKF = _load_walk()
STEP = .24
def _kid_h(who):
    ref, _ = RIGS_[who].draw({}); bb = ref.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox(); return bb[3] - bb[1]
KID_WALK = {"Z": WalkRig("zawi", _kid_h("Z") * 1.04), "T": WalkRig("tawi", _kid_h("T") * 1.04)}
STRIDE = .5
def walk_frame(t, who):
    ph = t / STEP + (0 if who == "Z" else .5); step = int(ph); f = ph - step
    lst = WALKF[who]["talk" if env(who, t) > .12 else "smile"]
    return lst[step % len(lst)], 16 * math.sin(math.pi * f), 1 - .03 * math.cos(2 * math.pi * f), -2.5 * math.sin(2 * math.pi * f)

KEYPOSES = {
    "T": [lambda: (S("L5"), S("L5") + 1.0, 0), lambda: (S("rumble"), E("L7"), 4),
          lambda: (S("tembo_enter"), S("tembo_enter") + 1.4, 5), lambda: (S("tembo_enter") + 1.4, E("tembo_enter") + .2, 8),
          lambda: (S("drink"), E("drink"), 5), lambda: (S("L13") + .4, E("splash"), 4), lambda: (S("L15"), E("L15"), 6),
          lambda: (S("fact"), E("fact"), 7), lambda: (S("L19"), S("L19") + 1.3, 8), lambda: (S("L20") + .2, E("L20") + .2, 3),
          lambda: (S("L21"), E("L21") + .2, 0), lambda: (S("end") + .2, S("end") + 1.3, 3), lambda: (S("end") + 1.3, S("end") + 2.6, 6)],
    "Z": [lambda: (S("L1"), S("L1") + 1.0, 0), lambda: (S("L3"), E("L3") - .6, 3), lambda: (S("rumble"), S("L7"), 4),
          lambda: (S("tembo_enter"), S("tembo_enter") + 1.4, 4), lambda: (S("tembo_enter") + 1.4, E("tembo_enter") + .2, 8),
          lambda: (S("L10"), S("L10") + 1.2, 8), lambda: (S("drink"), E("drink"), 5), lambda: (S("L13") + .4, E("splash"), 4),
          lambda: (S("L15"), E("L15"), 3), lambda: (S("fact"), E("fact"), 7), lambda: (S("L18") + .3, E("L18") + .2, 5),
          lambda: (S("L20") + .2, E("L20") + .2, 3), lambda: (S("L21"), E("L21") + .2, 0),
          lambda: (S("end") + .2, S("end") + 1.3, 3), lambda: (S("end") + 1.3, S("end") + 2.6, 6)],
}

def _blink(t, who):
    off = 0.0 if who == "Z" else 1.7; period = 3.1 if who == "Z" else 3.7
    ph = (t + off) % period; return 1.0 if ph < .1 else (.4 if ph < .14 else 0.0)

def kid_state(t, who):
    base = ZX if who == "Z" else TX; ph = 0 if who == "Z" else 1.3
    t_in = .2 if who == "Z" else .5
    if t < t_in: return base, -900, 1, 1, 0
    if t < t_in + .8:
        k = seg(t, t_in, t_in + .8); return base, -700 * (1 - ease_out(k)) + 130 * math.sin(math.pi * k), 1, 1, 0
    bob = math.sin(t * 2 * math.pi * 1.4 + ph)
    x, lift, sx, sy, ang = base, 0, 1 + .012 * bob, 1 - .018 * bob, 0
    a, b = squash(t, t_in + .8); sx, sy = sx * a, sy * b
    e = env(who, t); sy *= 1 + .025 * e; sx *= 1 - .015 * e; lift += 8 * e; ang += 1.5 * e * math.sin(t * 9 + ph)
    if who == "T": lift += hop(t, S("L5"), S("L5") + .5, 80)
    if inside(t, "rumble") or inside(t, "L7") or (inside(t, "tembo_enter") and t < S("tembo_enter") + 1.6):
        lift += 10 * abs(math.sin(t * 22 + ph))                                   # the ground shakes!
    lift += hop(t, S("L13") + .5, S("L13") + 1.0, 70)                              # splashed!
    a, b = squash(t, S("L13") + 1.0, .3, .15); sx, sy = sx * a, sy * b
    if who == "Z" and inside(t, "L15"): lift += 22 * abs(math.sin(t * 14))
    lift += hop(t, S("L20") + .2, S("L20") + .8, 160)
    lift += hop(t, S("end") + .3, S("end") + .9, 150)
    return x, lift, sx, sy, ang

def pup_pose(t, who):
    ph = 0.0 if who == "Z" else 1.3; e = env(who, t); p = {}
    sway = 3 * math.sin(2 * math.pi * .8 * t + ph)
    p["ear_l"] = sway; p["ear_r"] = sway
    p["head_tilt"] = 2.2 * math.sin(2 * math.pi * .55 * t + ph) + 4 * e * math.sin(t * 10 + ph)
    p["top"] = -1.4 * p["head_tilt"] + 4 * math.sin(2 * math.pi * 1.1 * t + ph)
    p["arm_r"] = 4 * math.sin(2 * math.pi * .9 * t + ph) - 16 * e * abs(math.sin(t * 7 + ph))
    p["arm_l"] = -4 * math.sin(2 * math.pi * .9 * t + ph + 1) + 12 * e * abs(math.sin(t * 6 + 1 + ph))
    p["tail"] = 9 * math.sin(2 * math.pi * 1.5 * t + ph)
    p["leg_r"] = 3 * e * math.sin(t * 8 + ph); p["foot_r"] = 10 * e * max(0, math.sin(t * 8 + ph))
    _, lift, *_ = kid_state(t, who)
    air = clamp(lift / 140) if lift > 0 else 0
    if air: p["arm_l"] += 34 * air; p["arm_r"] -= 34 * air; p["ear_l"] += 8 * air; p["ear_r"] -= 8 * air
    other = "T" if who == "Z" else "Z"
    if e < .02 and env(other, t) > .02: p["head_tilt"] += -3 if who == "Z" else 3
    if e < .02 and env("E", t) > .02: p["head_tilt"] -= 4
    p["blink"] = _blink(t, who); p["happy"] = False
    p["mouth"] = clamp((.12 + 1.1 * e) * (.5 + .5 * abs(math.sin(t * 13 + ph)))) if e > .02 else 0.0
    return p

def tembo_state(t):
    """(rend, x, lift, sx, sy, ang, spray_tip_or_None) or None before he arrives"""
    T0 = S("tembo_enter")
    if t < T0: return None
    x, lift, sx, sy, ang, tip = TEMBO_X, 0, 1, 1, 0, None
    if t < T0 + 1.6:                                                     # runs in from the right
        k = seg(t, T0, T0 + 1.6); x = lerp(1280, TEMBO_X + 30, k)
        rend = TEMBO_WALK.frame(t / .42, mirror=True)                     # quick happy trot
    elif t < E("tembo_enter"):                                            # happy jump to a stop
        k = seg(t, T0 + 1.6, E("tembo_enter")); x = lerp(TEMBO_X + 30, TEMBO_X, k)
        rend = TEMBO.sprite("jump"); lift = 4 * 130 * k * (1 - k)
    elif inside(t, "drink"):
        rend = TEMBO.sprite("thinking"); lift = 6 * abs(math.sin(t * 9))     # slurp!
    elif S("L13") <= t < E("splash"):                                     # trunk up - SPLASH!
        rend = TEMBO.sprite("dance", True); lift = 10 * abs(math.sin(t * 6))
        img, (fx, fy) = rend; kk = TEMBO.k
        tip = (x - fx + 40 + (int(285 * kk) - DANCE_TIP[0] * kk), GROUND - lift - fy + 40 + DANCE_TIP[1] * kk)
    elif inside(t, "L15"):
        rend = TEMBO.sprite("laugh"); ang = 3 * math.sin(t * 18)
    elif inside(t, "fact") or t >= S("end") + .2:                         # dance party, flipping on the beat
        beat = .577; rend = TEMBO.sprite("dance", int(t / beat) % 2 == 0); lift = 30 * abs(math.sin(math.pi * t / beat))
    elif inside(t, "L19"):
        rend = TEMBO.sprite("thinking")
    elif S("L20") <= t < E("L20") + .3:
        rend = TEMBO.sprite("jump"); lift = hop(t, S("L20"), E("L20") + .3, 140)
    else:
        e = env("E", t)
        p = dict(mouth=clamp((.15 + 1.1 * e) * (.5 + .5 * abs(math.sin(t * 12)))) if e > .02 else 0.0,
                 ear_l=5 * math.sin(t * 3) + 10 * e * abs(math.sin(t * 8)), ear_r=5 * math.sin(t * 3 + 1) + 10 * e * abs(math.sin(t * 8 + .5)),
                 blink=1.0 if (t % 3.4) < .1 else 0.0, happy=inside(t, "L21"))
        rend = TEMBO.draw(p); b = math.sin(t * 2 * math.pi * 1.1); sx, sy = 1 + .01 * b, (1 - .015 * b) * (1 + .02 * e); lift = 6 * e
    return rend, x, lift, sx, sy, ang, tip

def fact_card(fr, t):
    t0, t1 = S("fact") + .9, E("fact") + .3
    sc = ease_back(seg(t, t0, t0 + .35)) * (1 - ease(seg(t, t1 - .3, t1)))
    if sc <= .01: return
    C = Image.new("RGBA", (860, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(C)
    d.rounded_rectangle((10, 16, 850, 296), 50, fill=(60, 20, 0, 70))
    d.rounded_rectangle((0, 0, 840, 280), 50, fill=(170, 215, 250), outline="white", width=8)
    d.rounded_rectangle((260, -30, 580, 50), 36, fill=(230, 70, 60))
    d.text((420, 12), "FUN FACT!", font=font(44, "Bold"), fill="white", anchor="mm")
    d.text((420, 120), "An elephant's trunk has", font=font(54, "SemiBold"), fill=(40, 60, 110), anchor="mm")
    d.text((420, 195), "about 40,000 muscles!", font=font(64, "Bold"), fill=(150, 100, 200), anchor="mm", stroke_width=3, stroke_fill="white")
    star(d, 70, 70, 30, (255, 255, 255)); star(d, 780, 220, 26, (255, 255, 255))
    C = C.resize((max(1, int(860 * sc)), max(1, int(330 * sc))), Image.BILINEAR)
    fr.alpha_composite(C, (int(W / 2 - C.width / 2), int(800 - C.height / 2)))

def render(sink, preview=None):
    global LAYERS
    LAYERS = make_layers()
    parts = Particles(); done = set(); n = int(DUR * FPS)
    WATER = [(120, 190, 240), (180, 225, 255), (255, 255, 255), (90, 160, 225)]
    for i in range(n):
        t = i / FPS
        if preview is not None and not any(abs(t - p) < .5 / FPS for p in preview): continue
        T0 = S("tembo_enter")
        shaking = inside(t, "rumble") or inside(t, "L7") or (T0 <= t < T0 + 1.6) or (T0 + 2.1 < t < T0 + 2.4)
        cam = camera(t)
        fr = background(cam + (7 * math.sin(t * 60) if shaking else 0))
        birds(fr, t)
        px = POND_X - cam
        if px < W + 400:                                                      # ripples on the watering hole
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            for k in range(3):
                q = (t * .45 + k / 3) % 1; rx, ry = 40 + 220 * q, 8 + 30 * q
                for cx0 in (px - 120, px + 140):
                    d.ellipse((cx0 - rx, 1430 - ry, cx0 + rx, 1430 + ry), outline=(225, 245, 255, int(210 * (1 - q))), width=4)
            fr.alpha_composite(lay)
        zs, ts, tb = kid_state(t, "Z"), kid_state(t, "T"), tembo_state(t)
        draw_shadow(fr, zs[0], zs[1], 140); draw_shadow(fr, ts[0], ts[1], 140)
        if tb: draw_shadow(fr, tb[1], tb[2], 200); draw_char(fr, *tb[:6])
        for who, st in (("Z", zs), ("T", ts)):
            x, lift, sx, sy, ang = st
            if is_walking(t):
                draw_char(fr, KID_WALK[who].frame(t / STRIDE + (0 if who == "Z" else .5)), x, max(0, lift), 1, 1, 0); continue
            kp = key_pose(t, who)
            if kp:
                (rend, pop, kidx) = kp
                br = 1 + .015 * math.sin(t * 7 + (0 if who == "Z" else 2))
                if kidx == 7: ang += 6 * math.sin(t * 2 * math.pi * .85 + (0 if who == "Z" else math.pi))
                if kidx == 8: lift += 10 * abs(math.sin(t * 12))
                if kidx == 6: lift += 25 * abs(math.sin(t * 6))
                draw_char(fr, rend, x, lift, sx * pop * br, sy / pop / br, ang + 2.5 * math.sin(t * 5))
            else:
                draw_char(fr, RIGS_[who].draw(pup_pose(t, who)), *st)
        # particles
        def ev(name, at, fn):
            if name not in done and t >= at: done.add(name); fn()
        ev("zin", 1.0, lambda: parts.emit(ZX, GROUND - 10, 14, [(200, 160, 255), (255, 255, 255)], 8, .6, 14, up=2))
        ev("tin", 1.3, lambda: parts.emit(TX, GROUND - 10, 14, [(255, 210, 90), (255, 255, 255)], 8, .6, 14, up=2))
        if is_walking(t) and i % 3 == 0:
            for x in (ZX, TX): parts.emit(x - 40, GROUND - 5, 1, [(215, 150, 100)], 2, .6, 12, kind="dust", up=1)
        if (inside(t, "rumble") or inside(t, "L7")) and i % 2 == 0:              # dust from something big, off-screen
            parts.emit(W + 20, GROUND - 40 - random.random() * 200, 2, [(215, 160, 110), (200, 140, 95)], 5, 1.0, 30, kind="dust")
        if tb and T0 <= t < T0 + 1.6 and i % 2 == 0:
            parts.emit(tb[1] + 120, GROUND - 10, 3, [(215, 150, 100), (200, 140, 95)], 4, .8, 22, kind="dust", up=1)
        ev("land", T0 + 2.3, lambda: parts.emit(TEMBO_X, GROUND - 10, 24, [(215, 150, 100), (255, 255, 255)], 9, .8, 22, kind="dust", up=2))
        if tb and tb[6] and S("L13") + .35 < t < S("splash") + .9:               # the big SPLASH
            tx, ty = tb[6]
            for _ in range(7):
                parts.p.append(dict(x=tx, y=ty, vx=random.uniform(-25, -9), vy=random.uniform(-24, -10), life=1.4, age=0,
                                    col=random.choice(WATER), size=random.uniform(7, 14), g=1.15, kind="dust", rot=0))
        if inside(t, "drink") and i % 2 == 0 and tb:                              # slurping drops
            parts.emit(tb[1] - 40, GROUND - 330, 2, WATER, 3, .6, 8, .4, kind="dust")
        if S("splash") < t < E("L15") + .5 and i % 3 == 0:                        # dripping wet kids
            for x in (ZX, TX): parts.emit(x + random.uniform(-60, 60), GROUND - 380, 1, WATER, 1, 1.0, 9, .6, kind="dust")
        ev("yay", S("L20") + .3, lambda: [parts.emit(x, GROUND - 350, 18, [(255, 120, 180), (255, 220, 80), (150, 120, 255)], 9, 1.2, 18, .25, kind="heart") for x in (ZX, TX, TEMBO_X)])
        ev("end", S("end") + 1.5, lambda: parts.emit(W / 2, 900, 40, [(255, 220, 80), (255, 255, 255), (230, 120, 40)], 14, 1.4, 20, .3))
        parts.step(); parts.draw(fr)
        # UI
        for L in LINES:
            if L["t0"] <= t < L["t1"] + .35:
                if L["who"] == "ZT": tgt = ((ZX + TX) / 2, GROUND - CHAR_H)
                elif L["who"] == "E": tgt = (TEMBO_X, GROUND - 560)
                else: tgt = (ZX if L["who"] == "Z" else TX, GROUND - CHAR_H)
                draw_bubble(fr, t, L, tgt)
        for key, w_, m in WORDS:
            word_card(fr, t, S(key) + .2, (E(key) + .35) if key != "L21" else S("end") + 1.0, w_, m)
        fact_card(fr, t)
        draw_title(fr, t); draw_endcard(fr, t)
        if preview is not None: fr.convert("RGB").save(os.path.join(HERE, "output", f"sp_{t:05.2f}.png"))
        else: sink.write(fr.convert("RGB").tobytes())


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
    print(f"duration {DUR:.1f}s"); [print(k, f"{v[0]:.2f}-{v[1]:.2f}") for k, v in SEC.items()]
    if "--preview" in sys.argv:
        render(None, [float(x) for x in sys.argv[sys.argv.index("--preview") + 1:]]); sys.exit()
    wav = os.path.join(HERE, "output", "tembo_audio.wav"); make_audio(wav)
    mp4 = os.path.join(HERE, "output", "zawi_tawi_safari_ep2_meet_tembo.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    render(ff.stdin); ff.stdin.close(); ff.wait(); os.remove(wav)
    print("wrote", mp4)
