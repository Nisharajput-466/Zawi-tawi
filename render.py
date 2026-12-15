"""Zawi & Tawi - Short #1 "The Glowing Butterfly"  (1080x1920, 30fps)
Renders frames with Pillow, synthesizes music + SFX with numpy, muxes with ffmpeg.
Usage: python3 render.py [--preview SECONDS...]
"""
import math, random, subprocess, sys, wave, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
A = lambda *p: os.path.join(HERE, "assets", *p)
W, H, FPS, DUR = 1080, 1920, 30, 27.0
GROUND = 1540
CHAR_H = 560
random.seed(7)

# ---------------------------------------------------------------- helpers
def clamp(v, a=0.0, b=1.0): return max(a, min(b, v))
def lerp(a, b, t): return a + (b - a) * t
def ease(t): t = clamp(t); return t * t * (3 - 2 * t)
def ease_out(t): t = clamp(t); return 1 - (1 - t) ** 3
def ease_back(t):
    t = clamp(t); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
def seg(t, a, b): return clamp((t - a) / (b - a))

def font(size, weight="Bold"):
    f = ImageFont.truetype(A("fonts", "Fredoka.ttf"), size)
    try: f.set_variation_by_name(weight)
    except Exception: pass
    return f

def keypath(keys, t):
    """keys: [(t, x, y)], smooth-eased interpolation."""
    if t <= keys[0][0]: return keys[0][1:]
    for (t0, x0, y0), (t1, x1, y1) in zip(keys, keys[1:]):
        if t <= t1:
            k = ease((t - t0) / (t1 - t0))
            return lerp(x0, x1, k), lerp(y0, y1, k)
    return keys[-1][1:]

# ---------------------------------------------------------------- background
def make_background():
    bg = Image.new("RGBA", (W, H))
    px = np.zeros((H, W, 4), np.uint8)
    y = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([96, 170, 250]), np.array([214, 236, 255])
    sky = top + (bot - top) * np.clip(y / 0.62, 0, 1)
    px[..., :3] = sky.astype(np.uint8)[:, None, :] if sky.ndim == 2 else sky
    px[..., 3] = 255
    bg = Image.fromarray(px, "RGBA")

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    g.ellipse((700, 200, 1000, 500), fill=(255, 245, 190, 200))
    bg.alpha_composite(glow.filter(ImageFilter.GaussianBlur(60)))
    d = ImageDraw.Draw(bg)
    d.ellipse((770, 270, 930, 430), fill=(255, 250, 215))

    clouds = Image.new("RGBA", (W, H), (0, 0, 0, 0)); c = ImageDraw.Draw(clouds)
    for cx, cy, s in [(160, 260, 1.0), (520, 150, 0.8), (380, 470, 0.6), (980, 600, 0.7)]:
        for dx, dy, r in [(-70, 10, 50), (-20, -20, 65), (45, 0, 55), (90, 15, 40)]:
            c.ellipse((cx + dx * s - r * s, cy + dy * s - r * s, cx + dx * s + r * s, cy + dy * s + r * s), fill=(255, 255, 255, 230))
    bg.alpha_composite(clouds.filter(ImageFilter.GaussianBlur(3)))

    def hill(base, amp, freq, phase, color, blur=0):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); l = ImageDraw.Draw(layer)
        pts = [(x, base + amp * math.sin(x / W * freq * math.pi * 2 + phase)) for x in range(0, W + 10, 10)]
        l.polygon(pts + [(W, H), (0, H)], fill=color)
        bg.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)) if blur else layer)

    hill(1060, 40, 1.3, 0.5, (178, 168, 232, 255), 2)            # distant purple mountains
    # acacia trees (distant)
    trees = Image.new("RGBA", (W, H), (0, 0, 0, 0)); t = ImageDraw.Draw(trees)
    for tx, ty, s in [(140, 1100, 1.0), (640, 1120, 0.7), (420, 1135, 0.5)]:
        t.line((tx, ty, tx - 8 * s, ty - 120 * s), fill=(110, 90, 120, 255), width=int(12 * s))
        t.ellipse((tx - 110 * s, ty - 160 * s, tx + 100 * s, ty - 105 * s), fill=(96, 150, 110, 255))
        t.ellipse((tx - 70 * s, ty - 185 * s, tx + 60 * s, ty - 130 * s), fill=(110, 168, 118, 255))
    bg.alpha_composite(trees.filter(ImageFilter.GaussianBlur(1.5)))
    hill(1210, 30, 0.9, 2.0, (140, 210, 110, 255), 1)
    # main meadow with gradient
    mead = np.zeros((H, W, 4), np.uint8)
    yy = np.linspace(0, 1, H - 1250)[:, None]
    a, b = np.array([120, 205, 80]), np.array([62, 150, 52])
    mead[1250:, :, :3] = (a + (b - a) * yy).astype(np.uint8)[:, None, :]
    mead[1250:, :, 3] = 255
    mi = Image.fromarray(mead, "RGBA")
    mask = Image.new("L", (W, H), 0); md = ImageDraw.Draw(mask)
    md.polygon([(x, 1290 + 18 * math.sin(x / 170)) for x in range(0, W + 10, 10)] + [(W, H), (0, H)], fill=255)
    bg.paste(mi, (0, 0), mask)

    # big tree on the right edge (for the BONK)
    tr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(tr)
    d.polygon([(985, 1560), (1080, 1560), (1080, 300), (1040, 300), (1010, 700), (995, 1200)], fill=(140, 92, 60))
    d.line((1005, 900, 1030, 1300), fill=(115, 75, 50), width=6)
    for cx, cy, r, col in [(1060, 260, 200, (70, 150, 70)), (900, 200, 150, (90, 175, 80)), (1000, 120, 170, (100, 190, 90)), (780, 130, 110, (110, 195, 95))]:
        d.ellipse((cx - r, cy - r * 0.8, cx + r, cy + r * 0.8), fill=col)
    # lanterns
    for lx, ly in [(860, 430), (760, 360)]:
        d.line((lx, ly - 120, lx, ly - 30), fill=(90, 60, 40), width=4)
        d.rounded_rectangle((lx - 26, ly - 34, lx + 26, ly + 30), 18, fill=(255, 205, 80), outline=(150, 95, 40), width=4)
    bg.alpha_composite(tr)
    lg = Image.new("RGBA", (W, H), (0, 0, 0, 0)); l = ImageDraw.Draw(lg)
    for lx, ly in [(860, 430), (760, 360)]:
        l.ellipse((lx - 70, ly - 70, lx + 70, ly + 70), fill=(255, 230, 140, 110))
    bg.alpha_composite(lg.filter(ImageFilter.GaussianBlur(25)))

    # foreground grass tufts + flowers
    d = ImageDraw.Draw(bg)
    rnd = random.Random(3)
    for _ in range(260):
        x = rnd.randint(0, W); y = rnd.randint(1320, H)
        h = rnd.randint(14, 34) * (0.6 + (y - 1320) / 900)
        d.line((x, y, x + rnd.randint(-8, 8), y - h), fill=(80, 170, 60) if rnd.random() < .5 else (150, 220, 100), width=3)
    for _ in range(38):
        x = rnd.randint(20, W - 20); y = rnd.randint(1340, H - 40)
        if 1490 < y < 1600 and (180 < x < 420 or 660 < x < 900): continue
        r = 9 + (y - 1300) / 50
        col = rnd.choice([(250, 140, 200), (200, 140, 250), (255, 200, 90), (255, 255, 255)])
        for k in range(5):
            ang = k * 2 * math.pi / 5
            px_, py_ = x + math.cos(ang) * r, y + math.sin(ang) * r
            d.ellipse((px_ - r * .75, py_ - r * .75, px_ + r * .75, py_ + r * .75), fill=col)
        d.ellipse((x - r * .55, y - r * .55, x + r * .55, y + r * .55), fill=(255, 220, 60))
    return bg

# ---------------------------------------------------------------- characters
def load_char(name):
    im = Image.open(A(name + ".png")).convert("RGBA")
    s = CHAR_H / im.height
    return im.resize((int(im.width * s), CHAR_H), Image.LANCZOS)

ZAWI, TAWI = load_char("zawi"), load_char("tawi")
# anchor offsets measured from cut-out (relative to feet-centre, in base scale)
ZAWI_SPROUT = (int((318 - 300) * CHAR_H / 670), int(-(670 - 12) * CHAR_H / 670))
TAWI_NOSE = (int((245 - 290) * CHAR_H / 680), int(-(680 - 30) * CHAR_H / 680))

def draw_shadow(frame, x, lift, w):
    sh = Image.new("RGBA", (W, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
    k = 1 / (1 + max(0, lift) / 250)
    if lift < -200: return
    d.ellipse((x - w * k, 60 - 22 * k, x + w * k, 60 + 22 * k), fill=(20, 70, 20, int(110 * k)))
    frame.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (0, GROUND - 60))

def draw_char(frame, img, x, lift=0, sx=1, sy=1, angle=0, glow=0):
    w, h = max(1, int(img.width * sx)), max(1, int(img.height * sy))
    im = img.resize((w, h), Image.BILINEAR)
    if glow > 0:
        a = im.getchannel("A").filter(ImageFilter.GaussianBlur(18))
        aura = Image.new("RGBA", im.size, (190, 255, 230, 0)); aura.putalpha(a.point(lambda v: int(v * glow)))
        pad = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); pad.alpha_composite(aura, (40, 40))
        pad = pad.filter(ImageFilter.GaussianBlur(12)); pad.alpha_composite(im, (40, 40)); im = pad
        w, h = im.size
    if angle:
        # rotate about feet: put image on canvas whose centre is the feet point
        big = Image.new("RGBA", (w * 2 + 80, h * 2 + 80), (0, 0, 0, 0))
        big.alpha_composite(im, (big.width // 2 - w // 2, big.height // 2 - h + (40 if glow else 0)))
        big = big.rotate(angle, resample=Image.BICUBIC)
        frame.alpha_composite(big, (int(x - big.width / 2), int(GROUND - lift - big.height / 2)))
    else:
        frame.alpha_composite(im, (int(x - w / 2), int(GROUND - lift - h + (40 if glow else 0))))

def jump(t, t0, t1, x0, x1, peak):
    k = seg(t, t0, t1)
    return lerp(x0, x1, ease(k)), 4 * peak * k * (1 - k)

def tawi_state(t):
    """returns x, lift, sx, sy, angle"""
    bob = math.sin(t * 2 * math.pi * 1.6)
    x, lift, sx, sy, ang = 780, 0, 1 + 0.015 * bob, 1 - 0.02 * bob, 0
    if t < 0.6: return 780, -900, 1, 1, 0
    if t < 1.4:
        k = seg(t, 0.6, 1.4); lift = -700 * (1 - ease_out(k)) + 140 * math.sin(math.pi * k)
        return 780, lift, 1, 1, 0
    if t < 1.65:
        k = seg(t, 1.4, 1.65); s = math.sin(math.pi * k)
        return 780, 0, 1 + .12 * s, 1 - .12 * s, 0
    def land_squash(tt, tl):
        s = math.sin(math.pi * seg(tt, tl, tl + .25)) if tl <= tt <= tl + .25 else 0
        return 1 + .14 * s, 1 - .14 * s
    if 6.8 <= t < 9.0:
        if t < 7.5: x, lift = jump(t, 6.8, 7.5, 780, 600, 280); ang = 8
        elif t < 7.9: x = 600; sx, sy = land_squash(t, 7.5)
        elif t < 8.6: x, lift = jump(t, 7.9, 8.6, 600, 840, 320); ang = -8
        else: x = 840; sx, sy = land_squash(t, 8.6)
        return x, lift, sx, sy, ang
    if 9.0 <= t < 10.0:
        if t < 9.7: x, lift = jump(t, 9.0, 9.7, 840, 540, 340); ang = 10
        else: x = 540; sx, sy = land_squash(t, 9.7)
        return x, lift, sx, sy, ang
    if 10.0 <= t < 10.6:   # dash into tree
        k = seg(t, 10.0, 10.6)
        return lerp(540, 920, k ** 1.6), 30 * abs(math.sin(k * math.pi * 4)), 1.05, .97, -14
    if 10.6 <= t < 10.85:  # SPLAT on tree
        s = math.sin(math.pi * seg(t, 10.6, 10.85))
        return 925, 40, 1 - .25 * s, 1 + .1 * s, -4
    if 10.85 <= t < 11.5:  # fall back
        x, lift = jump(t, 10.85, 11.5, 925, 840, 120)
        return x, lift, 1, 1, lerp(0, 22, seg(t, 10.85, 11.5))
    if 11.5 <= t < 17.8:   # dizzy sit
        w = math.sin(t * 2 * math.pi * 1.2)
        sq = math.sin(math.pi * seg(t, 11.5, 11.75)) if t < 11.75 else 0
        return 840, 0, 1 + .15 * sq, .93 - .15 * sq, 18 + 5 * w
    if 17.8 <= t < 19.0:   # get up, walk back
        k = ease(seg(t, 17.8, 19.0))
        return lerp(840, 780, k), 20 * abs(math.sin(k * math.pi * 3)), 1, lerp(.93, 1, k), lerp(18, 0, k)
    if 21.6 <= t < 23.6:   # giggle wiggle + happy jump
        if t < 22.6:
            w = math.sin(t * 2 * math.pi * 5)
            return 780, 0, 1 + .03 * w, 1 - .03 * w, 4 * w
        x, lift = jump(t, 22.6, 23.3, 780, 780, 220)
        if t >= 23.3: sx, sy = land_squash(t, 23.3)
        return x, lift, sx, sy, 0
    return x, lift, sx, sy, ang

def zawi_state(t):
    """returns x, lift, sx, sy, angle, glow"""
    amp = 1.0 - ease(seg(t, 12.2, 13.2)) + ease(seg(t, 21.0, 21.6))
    bob = math.sin(t * 2 * math.pi * 1.3 + 1.0) * amp
    glow = 0.9 * ease(seg(t, 12.2, 13.5)) * (1 - ease(seg(t, 20.8, 21.8)))
    if t < 0.3: return 300, -900, 1, 1, 0, 0
    if t < 1.1:
        k = seg(t, 0.3, 1.1); return 300, -700 * (1 - ease_out(k)) + 140 * math.sin(math.pi * k), 1, 1, 0, 0
    if t < 1.35:
        s = math.sin(math.pi * seg(t, 1.1, 1.35)); return 300, 0, 1 + .12 * s, 1 - .12 * s, 0, 0
    if 22.6 <= t < 23.6:
        if t < 23.3:
            _, lift = jump(t, 22.6, 23.3, 300, 300, 220); return 300, lift, 1, 1, 0, 0
        s = math.sin(math.pi * seg(t, 23.3, 23.55)); return 300, 0, 1 + .14 * s, 1 - .14 * s, 0, 0
    return 300, 0, 1 + 0.015 * bob, 1 - 0.02 * bob, 0, glow

# ---------------------------------------------------------------- butterfly
BFLY_KEYS = [(3.0, -90, 640), (4.6, 540, 780), (7.0, 560, 760), (7.35, 850, 640), (8.1, 860, 620),
             (8.45, 420, 560), (9.2, 430, 560), (9.55, 930, 520), (9.95, 930, 520), (10.45, 680, 400),
             (14.0, 690, 420), (15.4, 540, 640), (16.6, 400, 840)]

def butterfly_pos(t, zs, ts):
    zx, zl = zs[0], zs[1]; tx, tl = ts[0], ts[1]
    sprout = (zx + ZAWI_SPROUT[0], GROUND - zl + ZAWI_SPROUT[1] * zs[3] - 14)
    nose = (tx + TAWI_NOSE[0], GROUND - tl + TAWI_NOSE[1] * ts[3] - 14)
    if t < 16.6:
        x, y = keypath(BFLY_KEYS, t)
        wob = 1 - ease(seg(t, 15.0, 16.6))
        return x + 22 * math.sin(t * 3.1) * wob, y + 26 * math.sin(t * 4.3) * wob, False
    if t < 17.5:
        k = ease(seg(t, 16.6, 17.5)); return lerp(400, sprout[0], k), lerp(840, sprout[1], k), False
    if t < 20.9: return sprout[0], sprout[1], True
    if t < 21.6:
        k = ease(seg(t, 20.9, 21.6))
        return lerp(sprout[0], nose[0], k), lerp(sprout[1], nose[1], k) - 160 * math.sin(math.pi * k), False
    return nose[0], nose[1], True

def draw_butterfly(frame, x, y, t, resting, scale=1.0):
    if t < 2.9: return
    S = 220; lay = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    flap = (0.35 + 0.65 * abs(math.cos(t * 2 * math.pi * (1.2 if resting else 5.5)))) * scale
    c = S / 2
    for side in (-1, 1):
        for (ox, oy, rw, rh, col) in [(48, -22, 44, 38, (255, 236, 90, 255)), (34, 26, 30, 26, (255, 210, 70, 255))]:
            cx = c + side * ox * flap
            d.ellipse((cx - rw * flap, c + oy * scale - rh * scale, cx + rw * flap, c + oy * scale + rh * scale), fill=col)
            d.ellipse((cx - rw * flap * .45, c + oy * scale - rh * scale * .45, cx + rw * flap * .45, c + oy * scale + rh * scale * .45), fill=(255, 255, 210, 255))
    d.rounded_rectangle((c - 6 * scale, c - 36 * scale, c + 6 * scale, c + 40 * scale), 6, fill=(150, 95, 40))
    for side in (-1, 1):
        d.line((c, c - 32 * scale, c + side * 22 * scale, c - 62 * scale), fill=(150, 95, 40), width=3)
        d.ellipse((c + side * 22 * scale - 5, c - 62 * scale - 5, c + side * 22 * scale + 5, c - 62 * scale + 5), fill=(255, 220, 80))
    glow = lay.filter(ImageFilter.GaussianBlur(16))
    frame.alpha_composite(glow, (int(x - c), int(y - c)))
    frame.alpha_composite(glow, (int(x - c), int(y - c)))
    frame.alpha_composite(lay, (int(x - c), int(y - c)))

# ---------------------------------------------------------------- particles
class Particles:
    def __init__(self): self.p = []
    def emit(self, x, y, n, colors, speed=4, life=1.0, size=10, gravity=0.0, kind="star", up=0):
        for _ in range(n):
            a = random.uniform(0, 2 * math.pi); v = random.uniform(.3, 1) * speed
            self.p.append(dict(x=x, y=y, vx=math.cos(a) * v, vy=math.sin(a) * v - up, life=life, age=0,
                               col=random.choice(colors), size=size * random.uniform(.6, 1.2), g=gravity, kind=kind))
    def step(self):
        for q in self.p:
            q["x"] += q["vx"]; q["y"] += q["vy"]; q["vy"] += q["g"]; q["age"] += 1 / FPS
        self.p = [q for q in self.p if q["age"] < q["life"]]
    def draw(self, frame):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for q in self.p:
            k = 1 - q["age"] / q["life"]; s = q["size"] * (0.4 + 0.6 * k); a = int(255 * min(1, k * 1.5))
            col = q["col"] + (a,)
            if q["kind"] == "heart": heart(d, q["x"], q["y"], s, col)
            else: star(d, q["x"], q["y"], s, col)
        frame.alpha_composite(lay)

def star(d, x, y, r, col, pts=4):
    poly = []
    for i in range(pts * 2):
        a = i * math.pi / pts - math.pi / 2; rr = r if i % 2 == 0 else r * .38
        poly.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    d.polygon(poly, fill=col)

def heart(d, x, y, s, col):
    d.ellipse((x - s, y - s * .6, x, y + s * .3), fill=col)
    d.ellipse((x, y - s * .6, x + s, y + s * .3), fill=col)
    d.polygon([(x - s * .97, y - s * .05), (x + s * .97, y - s * .05), (x, y + s)], fill=col)

# ---------------------------------------------------------------- text / UI
def outlined(d, xy, text, f, fill, stroke, sw, anchor="mm"):
    d.text(xy, text, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke, anchor=anchor)

def wrap(text, f, maxw, d):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=f) <= maxw: cur = test
        else: lines.append(cur); cur = w
    lines.append(cur); return lines

BUBBLES = [  # (start, end, who, text)
    (3.5, 5.9, "T", "Ooh! A glowing butterfly!"),
    (5.95, 7.0, "T", "I'll catch it!!"),
    (11.9, 15.0, "Z", "Shhh... sometimes you just have to be still."),
    (17.9, 19.7, "T", "Whoa... how did you do that?!"),
    (19.8, 21.4, "Z", "Patience is a kind of magic!"),
    (21.7, 23.4, "T", "Hee hee! It tickles!"),
]
WHO = {"Z": ("Zawi", (142, 72, 220)), "T": ("Tawi", (214, 118, 20))}
F_BUB, F_NAME = font(56, "SemiBold"), font(38, "Bold")

def draw_bubble(frame, t, who, text, t0, t1, speaker_x, head_y):
    k_in = ease_back(seg(t, t0, t0 + .25)); k_out = 1 - ease(seg(t, t1 - .18, t1))
    sc = k_in * k_out
    if sc <= 0.01: return
    tmp = ImageDraw.Draw(frame)
    lines = wrap(text, F_BUB, 640, tmp)
    lh = 66; tw = max(tmp.textlength(l, font=F_BUB) for l in lines)
    bw, bh = int(tw + 90), int(lh * len(lines) + 60)
    name, col = WHO[who]
    S = Image.new("RGBA", (bw + 40, bh + 110), (0, 0, 0, 0)); d = ImageDraw.Draw(S)
    ox, oy = 20, 40
    # tail toward speaker
    bx = clamp(speaker_x, bw / 2 + 30, W - bw / 2 - 30)
    tail_x = ox + bw / 2 + clamp(speaker_x - bx, -bw / 2 + 60, bw / 2 - 60)
    d.rounded_rectangle((ox + 4, oy + 8, ox + bw + 4, oy + bh + 8), 40, fill=(0, 0, 0, 50))
    d.polygon([(tail_x - 26, oy + bh - 4), (tail_x + 26, oy + bh - 4), (tail_x + (8 if speaker_x > bx else -8), oy + bh + 50)], fill=col)
    d.rounded_rectangle((ox, oy, ox + bw, oy + bh), 40, fill=col)
    d.polygon([(tail_x - 18, oy + bh - 8), (tail_x + 18, oy + bh - 8), (tail_x + (6 if speaker_x > bx else -6), oy + bh + 36)], fill=(255, 255, 255))
    d.rounded_rectangle((ox + 7, oy + 7, ox + bw - 7, oy + bh - 7), 34, fill=(255, 255, 255))
    for i, l in enumerate(lines):
        d.text((ox + bw / 2, oy + 30 + lh * i + lh / 2), l, font=F_BUB, fill=(60, 45, 80), anchor="mm")
    # name tag
    nw = tmp.textlength(name, font=F_NAME) + 44
    d.rounded_rectangle((ox + 30, oy - 30, ox + 30 + nw, oy + 22), 26, fill=col)
    d.text((ox + 30 + nw / 2, oy - 4), name, font=F_NAME, fill="white", anchor="mm")
    if sc != 1:
        S = S.resize((max(1, int(S.width * sc)), max(1, int(S.height * sc))), Image.BILINEAR)
    cy = head_y - 80 - S.height
    frame.alpha_composite(S, (int(bx - S.width / 2), int(cy)))

F_TITLE, F_SUB, F_BIG = font(150, "Bold"), font(58, "SemiBold"), font(130, "Bold")

def title_block(frame, cx, cy, sc, alpha=1.0):
    L = Image.new("RGBA", (1000, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    outlined(d, (290, 150), "Zawi", F_TITLE, (142, 72, 220), "white", 14)
    outlined(d, (500, 160), "&", font(110), (70, 170, 70), "white", 12)
    outlined(d, (715, 150), "Tawi", F_TITLE, (220, 118, 20), "white", 14)
    d.rounded_rectangle((170, 270, 830, 360), 45, fill=(255, 246, 210), outline=(240, 200, 110), width=5)
    d.text((500, 315), "Magical Adventure Friends", font=font(46, "SemiBold"), fill=(110, 60, 190), anchor="mm")
    if sc != 1: L = L.resize((max(1, int(1000 * sc)), max(1, int(420 * sc))), Image.BILINEAR)
    if alpha < 1: L.putalpha(L.getchannel("A").point(lambda v: int(v * alpha)))
    frame.alpha_composite(L, (int(cx - L.width / 2), int(cy - L.height / 2)))

def draw_title(frame, t):
    if t > 3.2: return
    sc = ease_back(seg(t, 0.1, 0.6)); a = 1 - ease(seg(t, 2.7, 3.2))
    if sc > .01: title_block(frame, W / 2, 330, sc, a)
    k = ease_back(seg(t, 0.8, 1.2))
    if k > .01:
        d = ImageDraw.Draw(frame)
        f = font(int(64 * k), "SemiBold")
        col = (255, 255, 255, int(255 * a))
        d.text((W / 2, 610), "The Glowing Butterfly", font=f, fill=col, stroke_width=int(7 * k), stroke_fill=(110, 60, 190, int(255 * a)), anchor="mm")

def draw_bonk(frame, t):
    if not (10.6 <= t < 11.8): return
    k = ease_back(seg(t, 10.6, 10.8)); a = 1 - ease(seg(t, 11.5, 11.8))
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    cx, cy = 900, 1080
    pts = []
    for i in range(24):
        ang = i * math.pi / 12; r = (170 if i % 2 == 0 else 95) * k
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    d.polygon(pts, fill=(255, 235, 80, 235), outline=(240, 120, 30, 255))
    d.text((cx, cy), "BONK!", font=font(max(10, int(84 * k))), fill=(230, 60, 40), stroke_width=7, stroke_fill="white", anchor="mm")
    if a < 1: L.putalpha(L.getchannel("A").point(lambda v: int(v * a)))
    frame.alpha_composite(L)

def draw_dizzy(frame, t, ts):
    if not (11.0 <= t < 18.2): return
    a = ease(seg(t, 11.0, 11.4)) * (1 - ease(seg(t, 17.6, 18.2)))
    x, lift = ts[0], ts[1]
    cy = GROUND - lift - CHAR_H * ts[3] - 10
    d = ImageDraw.Draw(frame)
    for i in range(3):
        ang = t * 4 + i * 2 * math.pi / 3
        sx_, sy_ = x - 10 + math.cos(ang) * 110, cy + math.sin(ang) * 28
        star(d, sx_, sy_, 26, (255, 215, 50, int(255 * a)), 5)

def draw_endcard(frame, t):
    if t < 23.6: return
    k = ease(seg(t, 23.6, 24.1))
    ov = Image.new("RGBA", (W, H), (60, 30, 110, int(120 * k))); frame.alpha_composite(ov)
    title_block(frame, W / 2, 520, ease_back(seg(t, 23.7, 24.2)))
    kk = ease_back(seg(t, 24.4, 24.8))
    if kk > .01:
        d = ImageDraw.Draw(frame)
        f = font(int(66 * kk), "Bold")
        d.rounded_rectangle((W / 2 - 400 * kk, 790 - 70 * kk, W / 2 + 400 * kk, 790 + 70 * kk), int(70 * kk), fill=(255, 90, 80))
        d.text((W / 2, 790), "Follow for more!", font=f, fill="white", anchor="mm")
        d.text((W / 2, 900), "New adventure every week", font=font(int(50 * kk), "SemiBold"), fill="white",
               stroke_width=5, stroke_fill=(110, 60, 190), anchor="mm")

# ---------------------------------------------------------------- render
def render(out_frames_to, preview_times=None):
    bg = make_background()
    parts = Particles()
    n = int(DUR * FPS)
    events_done = set()
    frames = range(n)
    for i in frames:
        t = i / FPS
        frame = bg.copy()
        zs = zawi_state(t); ts = tawi_state(t)
        bx, by, resting = butterfly_pos(t, zs, ts)

        # particle emitters
        if 2.9 < t and not resting and i % 2 == 0:
            parts.emit(bx, by, 1, [(255, 240, 150), (255, 255, 255)], speed=1.2, life=.8, size=10, gravity=.05)
        if resting and i % 6 == 0:
            parts.emit(bx, by - 10, 1, [(255, 240, 150)], speed=1.5, life=.9, size=9, up=1)
        if zs[5] > .3 and i % 3 == 0:
            parts.emit(zs[0] + random.uniform(-200, 200), GROUND - random.uniform(50, 500), 1, [(190, 255, 230), (255, 255, 255)], speed=.6, life=1.2, size=9, up=1.2)
        for key, tt, fn in [
            ("land", 17.5, lambda: parts.emit(bx, by, 20, [(255, 120, 180), (255, 180, 220)], speed=6, life=1.3, size=20, kind="heart", up=2)),
            ("land2", 21.6, lambda: parts.emit(bx, by, 20, [(255, 230, 90), (255, 255, 255)], speed=7, life=1.1, size=18)),
            ("bonk", 10.6, lambda: parts.emit(930, 1150, 26, [(255, 230, 60), (255, 255, 255)], speed=12, life=.8, size=20)),
            ("enter", 1.1, lambda: parts.emit(300, GROUND - 20, 14, [(200, 160, 255), (255, 255, 255)], speed=8, life=.6, size=14, up=2)),
            ("enter2", 1.4, lambda: parts.emit(780, GROUND - 20, 14, [(255, 210, 90), (255, 255, 255)], speed=8, life=.6, size=14, up=2)),
            ("yay", 23.3, lambda: [parts.emit(x, GROUND - 300, 20, [(255, 120, 180), (255, 230, 90), (170, 140, 255)], speed=9, life=1.2, size=18, gravity=.25) for x in (300, 780)]),
        ]:
            if key not in events_done and t >= tt: events_done.add(key); fn()

        draw_shadow(frame, zs[0], zs[1], 150); draw_shadow(frame, ts[0], ts[1], 150)
        draw_char(frame, ZAWI, zs[0], zs[1], zs[2], zs[3], zs[4], zs[5])
        draw_char(frame, TAWI, ts[0], ts[1], ts[2], ts[3], ts[4])
        draw_dizzy(frame, t, ts)
        parts.step(); parts.draw(frame)
        draw_butterfly(frame, bx, by, t, resting, 0.8 if resting else 1.0)
        draw_bonk(frame, t)
        for (t0, t1, who, text) in BUBBLES:
            if t0 <= t < t1:
                st = zs if who == "Z" else ts
                draw_bubble(frame, t, who, text, t0, t1, st[0], GROUND - st[1] - CHAR_H)
        draw_title(frame, t)
        draw_endcard(frame, t)

        if preview_times is not None:
            if any(abs(t - p) < 0.5 / FPS for p in preview_times):
                frame.convert("RGB").save(os.path.join(out_frames_to, f"preview_{t:05.2f}.png"))
        else:
            out_frames_to.write(frame.convert("RGB").tobytes())

# ---------------------------------------------------------------- audio
SR = 44100
def make_audio(path):
    n = int(DUR * SR); mix = np.zeros(n)
    tt = np.arange(n) / SR
    def add(sig, at, gain=1.0):
        s = int(at * SR); e = min(n, s + len(sig)); mix[s:e] += sig[:e - s] * gain
    def env(L, a=.005, r=.3):
        x = np.arange(L) / SR; return np.minimum(1, x / a) * np.exp(-x / r)
    def pluck(f, L=.5, r=.25, bright=.5):
        x = np.arange(int(L * SR)) / SR
        s = np.sin(2 * np.pi * f * x) + bright * .5 * np.sin(4 * np.pi * f * x) + bright * .25 * np.sin(6 * np.pi * f * x)
        return s * env(len(x), .004, r)
    note = lambda m: 440 * 2 ** ((m - 69) / 12)

    # --- music: cheerful I-V-vi-IV in C, 112 bpm, marimba-ish plucks
    bpm = 112; beat = 60 / bpm
    chords = [[48, 52, 55], [43, 47, 50], [45, 48, 52], [41, 45, 48]]
    melody = [72, 76, 79, 76, 74, 79, 74, 71, 72, 76, 81, 79, 77, 76, 74, 72]
    music = np.zeros(n)
    def madd(sig, at, g):
        s = int(at * SR); e = min(n, s + len(sig))
        if s < n: music[s:e] += sig[:e - s] * g
    b = 0; t = 0.0
    while t < DUR:
        ch = chords[(b // 4) % 4]
        madd(pluck(note(ch[0] - 12), .9, .45, .2), t, .55) if b % 2 == 0 else None
        for k, m in enumerate(ch): madd(pluck(note(m + 12), .3, .12, .3), t + beat / 2, .16)
        if (b // 16) % 2 == 0 or b % 2 == 0:
            madd(pluck(note(melody[b % 16]), .4, .18, .8), t, .28)
        # shaker
        sh = np.random.randn(int(.05 * SR)) * env(int(.05 * SR), .001, .015)
        madd(sh, t + beat / 2, .06)
        b += 1; t += beat
    # duck the music during the "be still" moment, fade out at end
    duck = np.ones(n)
    duck *= 1 - 0.55 * np.clip((tt - 11.8) / .6, 0, 1) * (1 - np.clip((tt - 17.4) / .6, 0, 1))
    duck *= np.clip((DUR - tt) / 1.5, 0, 1)
    mix += music * duck * .55

    # --- SFX
    def sweep(f0, f1, L, r=.15, vib=0):
        x = np.arange(int(L * SR)) / SR
        f = f0 + (f1 - f0) * (x / L) + vib * np.sin(2 * np.pi * 28 * x) * f0 * .1
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(x), .003, r)
    pop = lambda: sweep(500, 1400, .09, .05)
    boing = lambda: sweep(180, 620, .35, .2, vib=1)
    def chime(base=84):
        s = np.zeros(int(1.6 * SR))
        for k, m in enumerate([base, base + 4, base + 7, base + 12]):
            p = pluck(note(m), 1.2, .5, .2); st = int(k * .08 * SR); s[st:st + len(p)] += p
        return s
    def whoosh(L=.5):
        x = int(L * SR); nz = np.random.randn(x)
        nz = np.convolve(nz, np.ones(25) / 25, "same"); e = np.sin(np.pi * np.arange(x) / x) ** 2
        return nz * e * 3
    def bonk():
        x = np.arange(int(.5 * SR)) / SR
        thump = np.sin(2 * np.pi * (140 * np.exp(-x * 10) + 50) * x) * np.exp(-x * 9)
        click = np.random.randn(len(x)) * np.exp(-x * 80) * .5
        return thump * 1.4 + click
    def tweet(at):
        for k in range(6): add(sweep(2200, 3000, .07, .04), at + k * .32, .12)
    def sparkle(at, L=1.2, g=.08):
        for k in range(10): add(pluck(note(random.choice([84, 88, 91, 96, 100])), .3, .1, .1), at + k * L / 10, g)

    add(boing(), .7, .35); add(boing(), 1.0, .35)
    add(pop(), 1.1, .3); add(pop(), 1.4, .3)
    sparkle(3.0, 1.6)
    for (t0, _, _, _) in BUBBLES: add(pop(), t0, .35)
    for jt in (6.8, 7.9, 9.0): add(boing(), jt, .35)
    for zt in (7.05, 8.15, 9.25): add(whoosh(.3), zt, .12)
    add(whoosh(.6), 10.0, .2)
    add(bonk(), 10.6, .9)
    tweet(11.4)
    sparkle(12.4, 1.5, .05)
    add(chime(84), 17.5, .4)
    add(chime(88), 21.6, .4)
    add(boing(), 22.6, .35)
    add(chime(79), 23.7, .35)

    mix = mix / max(1e-6, np.max(np.abs(mix))) * .89
    pcm = (mix * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

if __name__ == "__main__":
    out = os.path.join(HERE, "output"); os.makedirs(out, exist_ok=True)
    if "--preview" in sys.argv:
        times = [float(x) for x in sys.argv[sys.argv.index("--preview") + 1:]]
        DUR = max(times) + .1
        render(out, times); sys.exit()
    wav = os.path.join(out, "audio.wav"); make_audio(wav)
    mp4 = os.path.join(out, "zawi_tawi_ep1_glowing_butterfly.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4],
                          stdin=subprocess.PIPE)
    render(ff.stdin); ff.stdin.close(); ff.wait()
    os.remove(wav)
    print("wrote", mp4)
