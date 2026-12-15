"""Tembo the baby elephant - drawn in code, same flat outlined style as Twiga.
draw_tembo(pose) -> (RGBA image, feet point). Faces LEFT (towards Zawi & Tawi).
pose keys: walk (phase, radians or None), ear (flap -1..1), trunk_lift (0 down .. 1 up/spray),
trunk_curl (-1..1), mouth (0..1), blink (0..1), happy (bool), head_tilt (deg), body_bob (px), tail (deg)
"""
import math
from PIL import Image, ImageDraw, ImageFilter

SKIN = (150, 172, 205); SKIN_D = (122, 144, 182); SKIN_L = (184, 202, 228)
EAR_IN = (255, 184, 200); LINE = (62, 66, 104); TOE = (236, 238, 248)
BLUSH = (255, 150, 170); BEADS = [(226, 60, 60), (255, 196, 40), (40, 120, 220), (40, 170, 110), (255, 255, 255)]
SS = 2
W, H = 620, 560          # local canvas (unscaled units)
FEET_Y = 520

def _ell(d, cx, cy, rx, ry, fill, ol=6, ang=0):
    if ol: d.ellipse(((cx - rx - ol) * SS, (cy - ry - ol) * SS, (cx + rx + ol) * SS, (cy + ry + ol) * SS), fill=LINE)
    d.ellipse(((cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS), fill=fill)

def _leg(d, x, top, foot_y, lift, swing, fill):
    fx = x + swing; fy = foot_y - lift
    for w, c in ((58 + 12, LINE), (58, fill)):
        d.line(((x * SS, top * SS), (fx * SS, (fy - 20) * SS)), fill=c, width=int(w * SS))
    _ell(d, fx, fy - 20, 35, 24, fill)
    for k in (-1, 0, 1):   # toenails
        d.ellipse(((fx + k * 18 - 8) * SS, (fy - 12) * SS, (fx + k * 18 + 8) * SS, (fy + 2) * SS), fill=TOE)

def _trunk_points(bx, by, lift, curl, n=11, seg=17):
    """chain from the face: hanging down (lift=0) or swung up over the head (lift=1). angle 0 = left, 90 = down, -90 = up"""
    a = 85 - 70 * lift; bend = -3 - 13 * lift - 5 * curl
    pts = [(bx, by)]; x, y = bx, by
    for i in range(n):
        a += bend * (0.5 + i / n)
        x -= seg * math.cos(math.radians(a)); y += seg * math.sin(math.radians(a))
        pts.append((x, y))
    return pts

def draw_tembo(p=None, scale=1.0):
    p = p or {}
    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    wk = p.get("walk"); bob = p.get("body_bob", 0)
    if wk is not None: bob += 8 * abs(math.sin(wk))
    oy = -bob
    # legs (far pair darker, behind the body)
    legs = [(250, -1, SKIN_D, 0), (420, 1, SKIN_D, math.pi), (280, 1, SKIN, math.pi), (450, -1, SKIN, 0)]
    def legpose(ph):
        if wk is None: return 0, 0
        s = math.sin(wk + ph); return max(0, s) * 26, -22 * math.cos(wk + ph)
    for x, _, c, ph in legs[:2]:
        lift, sw = legpose(ph); _leg(d, x, 360 + oy, FEET_Y, lift, sw, c)
    # tail
    ta = math.radians(30 + p.get("tail", 0))
    tx, ty = 530, 300 + oy; ex, ey = tx + 60 * math.sin(ta), ty + 60 * math.cos(ta)
    d.line(((tx * SS, ty * SS), (ex * SS, ey * SS)), fill=LINE, width=10 * SS)
    _ell(d, ex, ey, 10, 14, LINE, ol=0)
    # body
    _ell(d, 360, 320 + oy, 180, 140, SKIN)
    _ell(d, 380, 380 + oy, 120, 60, SKIN_L, ol=0)                 # belly highlight
    for x, _, c, ph in legs[2:]:
        lift, sw = legpose(ph); _leg(d, x, 380 + oy, FEET_Y, lift, sw, c)
    # head group
    hx, hy = 205, 215 + oy
    tilt = p.get("head_tilt", 0)
    head = Image.new("RGBA", img.size, (0, 0, 0, 0)); hd = ImageDraw.Draw(head)
    flap = p.get("ear", 0)
    # ear (behind head): big fan, flaps by stretching sideways
    ew = 125 + 35 * flap; eh = 135 + 10 * flap
    _ell(hd, hx + 95 + 18 * flap, hy - 5, ew * .62, eh, SKIN)
    _ell(hd, hx + 98 + 18 * flap, hy, ew * .45, eh * .74, EAR_IN, ol=0)
    _ell(hd, hx, hy, 120, 112, SKIN)                             # head
    # tuft of hair
    for k, a in enumerate((-30, -5, 20)):
        r = math.radians(a - 90); x2, y2 = hx - 10 + 30 * math.cos(r) + k * 8, hy - 112 + 32 * math.sin(r)
        hd.line((((hx - 10 + k * 8) * SS), ((hy - 104) * SS), x2 * SS, y2 * SS), fill=LINE, width=7 * SS)
    # trunk
    tp = _trunk_points(hx - 70, hy + 40, p.get("trunk_lift", 0), p.get("trunk_curl", 0))
    n = len(tp)
    for pass_, extra in ((0, 6), (1, 0)):
        for i, (x, y) in enumerate(tp):
            r = 34 - 18 * i / (n - 1) + extra
            hd.ellipse(((x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS), fill=LINE if pass_ == 0 else SKIN)
    for i in range(2, n - 1, 2):   # trunk wrinkles
        x, y = tp[i]; r = 30 - 18 * i / (n - 1)
        x2, y2 = tp[i + 1]; a = math.atan2(y2 - y, x2 - x) + math.pi / 2
        hd.line(((x - r * .6 * math.cos(a)) * SS, (y - r * .6 * math.sin(a)) * SS, (x + r * .6 * math.cos(a)) * SS, (y + r * .6 * math.sin(a)) * SS), fill=SKIN_D, width=4 * SS)
    tipx, tipy = tp[-1]; _ell(hd, tipx, tipy, 15, 15, SKIN_D, ol=0)
    # eyes
    blink = 1.0 if p.get("happy") else p.get("blink", 0)
    for ex, ey, s in ((hx - 55, hy - 20, .9), (hx + 15, hy - 25, 1.0)):
        if blink >= .9:
            hd.arc(((ex - 22 * s) * SS, (ey - 10) * SS, (ex + 22 * s) * SS, (ey + 22) * SS), 200, 340, fill=LINE, width=7 * SS)
        else:
            rx, ry = 20 * s, 27 * s * (1 - blink)
            _ell(hd, ex, ey, rx, max(2, ry), (40, 34, 60), ol=0)
            if ry > 8:
                _ell(hd, ex + 6 * s, ey - 9 * s, 7 * s, 8 * s, (255, 255, 255), ol=0)
                _ell(hd, ex - 6 * s, ey + 9 * s, 3.5 * s, 3.5 * s, (255, 255, 255), ol=0)
    # cheeks
    for cx in (hx - 75, hx + 35):
        b = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(b).ellipse(((cx - 22) * SS, (hy + 15) * SS, (cx + 22) * SS, (hy + 35) * SS), fill=BLUSH + (150,))
        head.alpha_composite(b.filter(ImageFilter.GaussianBlur(5 * SS)))
    # mouth (under the trunk, to the right side)
    m = p.get("mouth", 0); mx, my = hx - 18, hy + 62
    if m > .06:
        _ell(hd, mx, my + 10 * m, 20, 8 + 20 * m, (130, 40, 60), ol=4)
        _ell(hd, mx + 2, my + 18 * m + 6, 13, 6 + 8 * m, (250, 120, 140), ol=0)
    else:
        hd.arc(((mx - 18) * SS, (my - 14) * SS, (mx + 18) * SS, (my + 10) * SS), 20, 160, fill=LINE, width=6 * SS)
    # beaded collar
    for i in range(11):
        a = math.radians(200 + i * 13); r = 125
        bx, by = hx + 70 + r * math.cos(a) * .55 + 30, hy + 115 + r * math.sin(a) * -.25
        _ell(hd, bx, by, 9, 9, BEADS[i % len(BEADS)], ol=3)
    if tilt:
        head = head.rotate(tilt, resample=Image.BICUBIC, center=(hx * SS + 60 * SS, (hy + 80) * SS))
    img.alpha_composite(head)
    out = img.resize((int(W * scale), int(H * scale)), Image.LANCZOS)
    return out, (W * scale / 2 + 40 * scale, FEET_Y * scale)

def trunk_tip(p, scale=1.0):
    """tip of the trunk in image coordinates (for the water spray)"""
    oy = -(p.get("body_bob", 0) + (8 * abs(math.sin(p["walk"])) if p.get("walk") is not None else 0))
    tp = _trunk_points(205 - 70, 215 + oy + 40, p.get("trunk_lift", 0), p.get("trunk_curl", 0))
    return tp[-1][0] * scale, tp[-1][1] * scale

if __name__ == "__main__":
    poses = [dict(), dict(mouth=.8, ear=1), dict(trunk_lift=1, mouth=.5, happy=True), dict(trunk_lift=.5, trunk_curl=1, ear=-.5, blink=.5),
             dict(walk=0.0), dict(walk=1.6)]
    ims = [draw_tembo(q, .5)[0] for q in poses]
    sh = Image.new("RGB", (ims[0].width * len(ims), ims[0].height), (200, 225, 250))
    for i, im in enumerate(ims): sh.paste(im, (i * im.width, 0), im)
    sh.save("/tmp/claude-0/s/400977431422/tembo.png")
