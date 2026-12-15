"""Zawi & Tawi - fully riggable cartoon versions, drawn entirely in code.
Every part is its own shaded sprite (body, head, ears, leaves, arms, legs, tail) and the face is
drawn live each frame (eyes look/blink, 5 mouth shapes), so they can walk, talk and emote.

    from cartoon import Character, ZAWI, TAWI
    img = Character(TAWI).draw(pose)        # RGBA, feet at bottom-centre

Internal units: character is ~1000 px tall at SS (supersample) scale, then downscaled.
"""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter

SS = 1.0  # sprites are built at this internal scale; Character(scale=...) sets the output size

# ---------------------------------------------------------------- designs
TAWI = dict(
    name="Tawi",
    fur=(255, 192, 58), belly=(255, 236, 196), muzzle=(255, 240, 210), outline=(150, 85, 20),
    ear=((95, 195, 70), (215, 235, 80)), ear_len=310, ear_w=180, ear_root=(235, 110), ear_droop=42,
    hair="leaves3", hair_col=((60, 170, 75), (120, 215, 90)),
    iris=((30, 150, 70), (120, 220, 110)), brow=(140, 80, 30), lashes=0,
    blush=(255, 140, 120), nose=(255, 130, 140),
    bandana=(40, 170, 80), emblem="paw", tail=None,
    body_rx=155, body_ry=150, head_rx=300, head_ry=268,
)
ZAWI = dict(
    name="Zawi",
    fur=(196, 158, 245), belly=(250, 228, 248), muzzle=(252, 238, 250), outline=(105, 70, 170),
    ear=((205, 150, 250), (120, 232, 222)), ear_len=430, ear_w=190, ear_root=(235, 105), ear_droop=70,
    hair="sprout", hair_col=((235, 150, 235), (255, 210, 250)),
    iris=((80, 60, 190), (90, 220, 230)), brow=(120, 70, 190), lashes=3,
    blush=(255, 140, 200), nose=(255, 140, 170),
    bandana=None, emblem="leafheart", tail="leaf",
    body_rx=150, body_ry=148, head_rx=305, head_ry=272,
)

# ---------------------------------------------------------------- shading helpers
def _mask_canvas(w, h):
    m = Image.new("L", (int(w), int(h)), 0); return m, ImageDraw.Draw(m)

def shade(mask, base, top=None, light=(0.3, 0.2), hi=38, lo=-46, outline=None, ow=7, grain=5, glow=None):
    """mask: L image. Returns RGBA sprite with soft 3D plush shading, fur grain and an outline."""
    w, h = mask.size
    m = np.array(mask, np.float32) / 255
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ys, xs = np.nonzero(m > .5)
    if len(xs) == 0: return Image.new("RGBA", mask.size, (0, 0, 0, 0))
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    u = (xx - x0) / max(1, x1 - x0); v = (yy - y0) / max(1, y1 - y0)
    if top is not None:   # vertical colour gradient (e.g. leaf ears)
        tt = np.clip(v, 0, 1)[..., None]
        col = np.array(base, np.float32) * (1 - tt) + np.array(top, np.float32) * tt
    else:
        col = np.ones((h, w, 3), np.float32) * np.array(base, np.float32)
    d = np.hypot(u - light[0], v - light[1])
    lightness = hi * np.clip(1 - d / .75, 0, 1) ** 1.5 + lo * np.clip((v - .55) / .45, 0, 1) ** 1.6
    # rim darkening near the edge (soft ambient occlusion)
    er = np.array(mask.filter(ImageFilter.GaussianBlur(max(4, w * .03))), np.float32) / 255
    lightness += -28 * np.clip(1 - er * 1.6, 0, 1)
    g = np.random.default_rng(int(w * 7 + h)).normal(0, grain, (h, w)).astype(np.float32)
    g = np.array(Image.fromarray(np.clip(g * 8 + 128, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8)), np.float32)
    lightness += (g - 128) / 8
    rgb = np.clip(col + lightness[..., None], 0, 255)
    out = np.dstack([rgb, m * 255]).astype(np.uint8)
    spr = Image.fromarray(out, "RGBA")
    if outline:
        om = mask.filter(ImageFilter.MaxFilter(ow * 2 + 1)).filter(ImageFilter.GaussianBlur(1))
        ol = Image.new("RGBA", mask.size, outline + (0,)); ol.putalpha(om)
        ol.alpha_composite(spr); spr = ol
    if glow:
        gm = mask.filter(ImageFilter.GaussianBlur(18)); gl = Image.new("RGBA", mask.size, glow + (0,))
        gl.putalpha(gm.point(lambda q: int(q * .6))); gl.alpha_composite(spr); spr = gl
    return spr

def leaf_poly(L, W, n=40, curl=0.0):
    """leaf pointing +x from origin, tip at (L, 0). curl bends it downward."""
    top, bot = [], []
    for i in range(n + 1):
        u = i / n
        half = W / 2 * (math.sin(math.pi * u) ** .75) * (1 - .25 * u)
        yc = curl * L * u * u
        top.append((u * L, yc - half)); bot.append((u * L, yc + half))
    return top + bot[::-1]

def make_leaf(L, W, c0, c1, outline, curl=0.0, vein=(255, 255, 255), vein_a=170, glow=None, pad=30):
    pts = leaf_poly(L, W, curl=curl)
    ys = [p[1] for p in pts]; ymin, ymax = min(ys), max(ys)
    w, h = int(L + 2 * pad), int(ymax - ymin + 2 * pad)
    m, d = _mask_canvas(w, h); off = (pad, pad - ymin)
    d.polygon([(x + off[0], y + off[1]) for x, y in pts], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(1))
    # gradient along the leaf: rotate trick - use horizontal gradient by building with top=c1 on transposed mask
    spr = shade(m.transpose(Image.Transpose.ROTATE_90), c1, top=c0, outline=None).transpose(Image.Transpose.ROTATE_270)
    spr = shade_outline(spr, m, outline)
    dv = ImageDraw.Draw(spr)
    mid = [(u * L + off[0], curl * L * u * u + off[1]) for u in np.linspace(.04, .9, 20)]
    dv.line(mid, fill=vein + (vein_a,), width=5, joint="curve")
    for k in range(1, 5):
        u = k / 5.5; x0, y0 = u * L + off[0], curl * L * u * u + off[1]
        half = W / 2 * (math.sin(math.pi * u) ** .75) * (1 - .25 * u) * .7
        for sgn in (-1, 1): dv.line((x0, y0, x0 + L * .12, y0 + sgn * half), fill=vein + (int(vein_a * .7),), width=3)
    if glow:
        gm = m.filter(ImageFilter.GaussianBlur(16)); gl = Image.new("RGBA", m.size, glow + (0,))
        gl.putalpha(gm.point(lambda q: int(q * .55))); gl.alpha_composite(spr); spr = gl
    return spr, off   # off = where the leaf origin (stem) sits in the sprite

def shade_outline(spr, mask, outline, ow=7):
    om = mask.filter(ImageFilter.MaxFilter(ow * 2 + 1)).filter(ImageFilter.GaussianBlur(1))
    ol = Image.new("RGBA", mask.size, outline + (0,)); ol.putalpha(om); ol.alpha_composite(spr); return ol

def ellipse_sprite(rx, ry, base, outline, pad=20, **kw):
    w, h = int(2 * rx + 2 * pad), int(2 * ry + 2 * pad)
    m, d = _mask_canvas(w, h); d.ellipse((pad, pad, pad + 2 * rx, pad + 2 * ry), fill=255)
    return shade(m.filter(ImageFilter.GaussianBlur(1)), base, outline=outline, **kw)

# ---------------------------------------------------------------- affine helpers
def T(dx, dy): return np.array([[1, 0, dx], [0, 1, dy], [0, 0, 1]], float)
def R(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)
def Sc(sx, sy): return np.array([[sx, 0, 0], [0, sy, 0], [0, 0, 1]], float)
def about(px, py, M): return T(px, py) @ M @ T(-px, -py)

def paste(canvas, spr, M, anchor):
    """paste sprite with world transform M; `anchor` = sprite point that maps through M (sprite coords)."""
    M = M @ T(-anchor[0], -anchor[1])
    w, h = spr.size
    corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], float) @ M.T
    x0, y0 = np.floor(corners[:, :2].min(0)).astype(int); x1, y1 = np.ceil(corners[:, :2].max(0)).astype(int)
    if x1 <= 0 or y1 <= 0 or x0 >= canvas.width or y0 >= canvas.height: return
    inv = np.linalg.inv(T(x0, y0).__rmatmul__(np.eye(3)) @ np.eye(3)) if False else np.linalg.inv(M)
    # output pixel (ox,oy) in bbox -> world (ox+x0, oy+y0) -> sprite
    A = inv @ T(x0, y0)
    out = spr.transform((x1 - x0, y1 - y0), Image.Transform.AFFINE, data=tuple(A[:2].flatten()), resample=Image.Resampling.BICUBIC)
    canvas.alpha_composite(out, (int(x0), int(y0)))

# ---------------------------------------------------------------- the character
class Character:
    """rest pose (internal units): feet on y=0, head top near y=-1000, x=0 centre."""
    def __init__(self, D, scale=0.5):
        self.D = D; self.scale = scale
        o = D["outline"]
        # body (pear) with belly patch + emblem / bandana baked in
        brx, bry = D["body_rx"], D["body_ry"]; pad = 30
        bw, bh = int(2 * brx + 2 * pad), int(2 * bry + 2 * pad)
        m, d = _mask_canvas(bw, bh)
        d.ellipse((pad + brx * .08, pad, pad + 2 * brx - brx * .08, pad + bry * 1.2), fill=255)
        d.ellipse((pad, pad + bry * .45, pad + 2 * brx, pad + 2 * bry), fill=255)
        body = shade(m.filter(ImageFilter.GaussianBlur(2)), D["fur"], outline=o)
        belly = ellipse_sprite(brx * .62, bry * .62, D["belly"], None, pad=0, hi=25, lo=-25, grain=4)
        body.alpha_composite(belly, (int(pad + brx - belly.width / 2), int(pad + bry * 1.05 - belly.height / 2)))
        bd = ImageDraw.Draw(body); cx, cy = pad + brx, pad + bry * 1.05
        if D["emblem"] == "leafheart":
            gl = Image.new("RGBA", body.size, (0, 0, 0, 0)); g = ImageDraw.Draw(gl)
            for sgn in (-1, 1):
                pts = [(cx + sgn * x * .55, cy - y * .55) for x, y in leaf_poly(110, 70, curl=-.15)]
                pts = [(cx + (px - cx) * math.cos(sgn * .5) - 0, py) for px, py in pts]
                g.polygon([(cx + sgn * abs(px - cx), py + 25 - abs(px - cx) * .45) for px, py in pts], fill=(120, 245, 200, 255))
            glow = gl.filter(ImageFilter.GaussianBlur(10)); body.alpha_composite(glow); body.alpha_composite(gl)
            bd.line((cx, cy + 30, cx, cy - 5), fill=(255, 255, 255, 200), width=4)
        self.body = body; self.body_anchor = (pad + brx, pad + 2 * bry)          # bottom centre
        self.body_h = 2 * bry
        # bandana (boy) drawn on its own so it sits under the chin
        self.bandana = None
        if D["bandana"]:
            bw2, bh2 = 300, 190; bm, bdm = _mask_canvas(bw2, bh2)
            bdm.polygon([(15, 30), (285, 30), (165, 175), (135, 175)], fill=255); bdm.rounded_rectangle((10, 10, 290, 55), 22, fill=255)
            ban = shade(bm.filter(ImageFilter.GaussianBlur(1.5)), D["bandana"], outline=(20, 100, 50), hi=30, lo=-30, grain=3)
            pd = ImageDraw.Draw(ban); px, py = 150, 92
            pd.ellipse((px - 28, py - 6, px + 28, py + 30), fill=(255, 238, 170))
            for k, (ox, oy) in enumerate([(-34, -22), (-12, -36), (12, -36), (34, -22)]):
                pd.ellipse((px + ox - 10, py + oy - 12, px + ox + 10, py + oy + 10), fill=(255, 238, 170))
            self.bandana = ban
        # head
        hrx, hry = D["head_rx"], D["head_ry"]
        self.head = ellipse_sprite(hrx, hry, D["fur"], o, pad=30, hi=42, lo=-40, light=(.32, .22))
        self.head_c = (30 + hrx, 30 + hry)
        mz = ellipse_sprite(hrx * .44, hry * .30, D["muzzle"], None, pad=0, hi=20, lo=-18, grain=3)
        self.head.alpha_composite(mz, (int(self.head_c[0] - mz.width / 2), int(self.head_c[1] + hry * .50 - mz.height / 2)))
        # ears (leaves), mirrored
        c0, c1 = D["ear"]
        self.ear, self.ear_off = make_leaf(D["ear_len"], D["ear_w"], c0, c1, o, curl=.12,
                                           glow=(150, 255, 240) if D["name"] == "Zawi" else None)
        # hair / sprout
        hc0, hc1 = D["hair_col"]
        if D["hair"] == "leaves3":
            self.hair = [make_leaf(L, Wd, hc0, hc1, (30, 110, 45), curl=c) + (ang, dx) for L, Wd, c, ang, dx in
                         [(200, 115, .05, -130, -48), (240, 125, .0, -95, 5), (185, 105, -.06, -58, 52)]]
        else:
            self.hair = [make_leaf(L, Wd, hc0, hc1, (170, 90, 190), curl=c, glow=(255, 220, 255)) + (ang, dx) for L, Wd, c, ang, dx in
                         [(175, 118, -.12, -138, -6), (175, 118, .12, -42, 6)]]
        # arms & legs (capsules with paws)
        self.arm = self._limb(78, 140, D["fur"], D["belly"], o, paw=True)
        self.leg = self._limb(112, 100, D["fur"], D["belly"], o, foot=True)
        self.tail = None
        if D["tail"] == "leaf":
            self.tail = make_leaf(230, 150, (205, 150, 250), (110, 230, 220), o, curl=-.1, glow=(150, 255, 240))

    def _limb(self, w, L, col, tip, o, paw=False, foot=False):
        pad = 26; W_, H_ = int(w + 2 * pad + (40 if foot else 0)), int(L + w + 2 * pad)
        m, d = _mask_canvas(W_, H_); cx = W_ / 2
        d.rounded_rectangle((cx - w / 2, pad, cx + w / 2, pad + L + w / 2), w / 2, fill=255)
        if foot: d.ellipse((cx - w / 2 - 22, pad + L - 10, cx + w / 2 + 22, pad + L + w * .62), fill=255)
        spr = shade(m.filter(ImageFilter.GaussianBlur(1.5)), col, outline=o, hi=30, lo=-35, light=(.35, .25))
        dd = ImageDraw.Draw(spr)
        tipy = pad + L + (w * .3 if foot else w * .1)
        tm = Image.new("L", spr.size, 0); ImageDraw.Draw(tm).ellipse((cx - w / 2 - (18 if foot else 0), tipy - w * .42, cx + w / 2 + (18 if foot else 0), tipy + w * .32), fill=255)
        tm = Image.fromarray((np.array(tm, np.float32) * (np.array(m, np.float32) / 255)).astype(np.uint8))
        tl = shade(tm.filter(ImageFilter.GaussianBlur(1)), tip, hi=20, lo=-20, grain=3)
        spr.alpha_composite(tl)
        for k in (-1, 0, 1):   # toe/finger lines
            x = cx + k * w * .2; dd.line((x, tipy + w * .05, x, tipy + w * .25), fill=o + (120,), width=3)
        return spr, (cx, pad + w * .3)   # pivot near the top

    # ------------------------------------------------------------ face (drawn per frame onto the head)
    def _face(self, head, p):
        D = self.D; d = ImageDraw.Draw(head); hx, hy = self.head_c
        hrx, hry = D["head_rx"], D["head_ry"]
        turn = p.get("turn", 0.0)                 # -1..1: face turns toward walking direction
        fx = hx + turn * hrx * .22
        lookx, looky = p.get("look", (0, 0))
        blink = p.get("blink", 0.0); happy = p.get("happy", False)
        o = D["outline"]
        # blush
        bl = Image.new("RGBA", head.size, (0, 0, 0, 0)); b = ImageDraw.Draw(bl)
        for sgn in (-1, 1):
            bx = fx + sgn * hrx * .64; by = hy + hry * .30
            b.ellipse((bx - 42, by - 22, bx + 42, by + 22), fill=D["blush"] + (110,))
        head.alpha_composite(bl.filter(ImageFilter.GaussianBlur(9)))
        for sgn in (-1, 1):
            ex = fx + sgn * hrx * .40 * (1 - .12 * sgn * turn); ey = hy - hry * .06
            rx, ry = 74 * (1 - .15 * sgn * turn), 88
            # brows
            d.arc((ex - 52, ey - ry - 62, ex + 52, ey - ry - 4), 205, 335, fill=D["brow"], width=12)
            if happy or blink >= .95:
                d.arc((ex - rx * .9, ey - ry * .4, ex + rx * .9, ey + ry * .9), 200, 340, fill=o, width=12)
                if D["lashes"]:
                    ox = ex + sgn * rx * .86; oy = ey + ry * .12
                    for j in range(2): d.line((ox, oy, ox + sgn * (20 + 8 * j), oy - 14 + 14 * j), fill=o, width=6)
                continue
            d.ellipse((ex - rx - 5, ey - ry - 5, ex + rx + 5, ey + ry + 5), fill=o)
            d.ellipse((ex - rx, ey - ry, ex + rx, ey + ry), fill=(255, 255, 255))
            ix, iy = ex + lookx * rx * .28, ey + looky * ry * .2 + 6
            irx, iry = rx * .86, ry * .88
            # iris gradient (top dark, bottom light)
            ir = Image.new("RGBA", head.size, (0, 0, 0, 0)); idr = ImageDraw.Draw(ir)
            c0, c1 = D["iris"]
            for k in range(12):
                t = k / 11; col = tuple(int(c0[i] * (1 - t) + c1[i] * t) for i in range(3))
                shrink = 1 - .45 * t
                idr.ellipse((ix - irx * shrink, iy - iry + 2 * iry * t * .55, ix + irx * shrink, iy + iry), fill=col)
            idr.ellipse((ix - irx, iy - iry, ix + irx, iy + iry), outline=c0, width=4)
            em = Image.new("L", head.size, 0); ImageDraw.Draw(em).ellipse((ex - rx, ey - ry, ex + rx, ey + ry), fill=255)
            ir.putalpha(Image.fromarray(np.minimum(np.array(ir.getchannel("A")), np.array(em))))
            head.alpha_composite(ir)
            d.ellipse((ix - irx * .5, iy - iry * .5, ix + irx * .5, iy + iry * .46), fill=(25, 15, 40))
            d.ellipse((ix - irx * .66, iy - iry * .74, ix - irx * .02, iy - iry * .08), fill=(255, 255, 255))
            d.ellipse((ix + irx * .25, iy - iry * .62, ix + irx * .5, iy - iry * .36), fill=(255, 255, 255))
            d.ellipse((ix + irx * .2, iy + iry * .2, ix + irx * .45, iy + iry * .45), fill=(255, 255, 255))
            if D["lashes"]:
                ox, oy = ex + sgn * rx * .82, ey - ry * .55
                for j in range(D["lashes"]):
                    d.line((ox + sgn * j * 6, oy + j * 14, ox + sgn * (28 + j * 6), oy - 16 + j * 16), fill=o, width=7)
            if blink > 0:   # eyelid sliding down
                lid = Image.new("RGBA", head.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lid)
                yb = ey - ry - 8 + (2 * ry + 16) * blink
                ld.rectangle((ex - rx - 8, ey - ry - 10, ex + rx + 8, yb), fill=D["fur"] + (255,))
                lid.putalpha(Image.fromarray(np.minimum(np.array(lid.getchannel("A")), np.array(em.filter(ImageFilter.MaxFilter(15))))))
                head.alpha_composite(lid)
                d.arc((ex - rx - 4, yb - 30, ex + rx + 4, yb + 30), 0, 180, fill=o, width=8) if False else d.line((ex - rx * .95, yb, ex + rx * .95, yb), fill=o, width=8)
        # nose
        nx, ny = fx, hy + hry * .33
        d.rounded_rectangle((nx - 24, ny - 14, nx + 24, ny + 14), 14, fill=D["nose"]); d.ellipse((nx - 12, ny - 10, nx - 2, ny - 3), fill=(255, 220, 225))
        # mouth
        self._mouth(head, d, fx, hy + hry * .52, p.get("mouth", "smile"), o)

    def _mouth(self, head, d, mx, my, shape, o):
        dark, tongue = (120, 30, 50), (255, 120, 140)
        if shape == "smile":
            d.arc((mx - 55, my - 40, mx + 55, my + 25), 25, 155, fill=o, width=9)
            return
        if shape == "oo":
            d.ellipse((mx - 26, my - 18, mx + 26, my + 34), fill=o); d.ellipse((mx - 19, my - 11, mx + 19, my + 27), fill=dark)
            d.ellipse((mx - 12, my + 10, mx + 12, my + 25), fill=tongue); return
        h = {"small": 34, "mid": 56, "wide": 80}[shape]; w = {"small": 40, "mid": 56, "wide": 70}[shape]
        m = Image.new("L", head.size, 0); md = ImageDraw.Draw(m)
        md.ellipse((mx - w, my - h * .9, mx + w, my + h), fill=255)
        md.rectangle((mx - w - 2, my - h, mx + w + 2, my - 4), fill=0)          # flat, slightly smiling top
        md.chord((mx - w, my - 22, mx + w, my + 14), 0, 180, fill=255)
        m = m.filter(ImageFilter.GaussianBlur(1))
        ol = m.filter(ImageFilter.MaxFilter(11))
        lay = Image.new("RGBA", head.size, o + (0,)); lay.putalpha(ol); head.alpha_composite(lay)
        inner = Image.new("RGBA", head.size, dark + (0,)); inner.putalpha(m); head.alpha_composite(inner)
        tg = Image.new("RGBA", head.size, (0, 0, 0, 0)); tdd = ImageDraw.Draw(tg)
        tdd.ellipse((mx - w * .62, my + h * .38, mx + w * .62, my + h * 1.2), fill=tongue + (255,))
        tg.putalpha(Image.fromarray(np.minimum(np.array(tg.getchannel("A")), np.array(m)))); head.alpha_composite(tg)
        if self.D["name"] == "Tawi":   # little fangs
            for sgn in (-1, 1):
                fxp = mx + sgn * w * .42
                d.polygon([(fxp - 8, my + 1), (fxp + 8, my + 1), (fxp, my + 17)], fill=(255, 255, 255))

    def _ears(self, cv, p, head_world_c):
        D = self.D
        ex_, ey_ = D["ear_root"]
        for side in ("l", "r"):
            sgn = -1 if side == "l" else 1
            spr = self.ear if side == "r" else self.ear.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            off = self.ear_off if side == "r" else (spr.width - self.ear_off[0], self.ear_off[1])
            ang = D["ear_droop"] + p.get("ear_" + side, 0)
            M = head_world_c(sgn * ex_, -ey_ + 30) @ R(sgn * ang)
            paste(cv, spr, M, off)

    # ------------------------------------------------------------ assemble a frame
    def draw(self, p):
        """pose keys: body_lift, lean, squash(sx,sy), head_tilt, head_dy, ear_l, ear_r, hair, arm_l, arm_r,
        leg_l, leg_r (deg), foot_l, foot_r (lift px), tail, turn, look, blink, happy, mouth"""
        D = self.D
        Wc, Hc = 1500, 1500
        cv = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
        ground = Hc - 60; cx = Wc / 2
        lift = p.get("body_lift", 0); lean = p.get("lean", 0)
        sx, sy = p.get("squash", (1, 1))
        hipy = ground - 148 - lift
        hip_x = 78
        # root transform for the body: lean + squash about the hips
        root = about(cx, hipy, R(lean) @ Sc(sx, sy))
        def leg(side, ang, flift):
            sgn = -1 if side == "l" else 1
            px = cx + sgn * hip_x
            k = 1 - .18 * clamp(flift / 40)        # knee-bend illusion: leg shortens while lifted
            M = root @ T(px, hipy - 10) @ R(ang) @ Sc(1, k) @ T(0, -flift / max(k, .5) * 0)
            M = T(0, -flift) @ M
            paste(cv, self.leg[0], M, self.leg[1])
        def arm(side, ang):
            sgn = -1 if side == "l" else 1
            px = cx + sgn * D["body_rx"] * .86; py = hipy - self.body_h * .66
            spr = self.arm[0] if side == "r" else self.arm[0].transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            anc = self.arm[1] if side == "r" else (spr.width - self.arm[1][0], self.arm[1][1])
            M = root @ T(px, py) @ R(-sgn * 24 + ang)
            paste(cv, spr, M, anc)
        # tail behind everything
        if self.tail:
            tspr, toff = self.tail
            paste(cv, tspr, root @ T(cx - D["body_rx"] * .7, hipy - 60) @ R(200 + p.get("tail", 0)), toff)
        neck = (cx, hipy - self.body_h * .74)
        H = root @ T(*neck) @ T(0, p.get("head_dy", 0)) @ R(p.get("head_tilt", 0))
        hrx, hry = D["head_rx"], D["head_ry"]
        head_anchor = (self.head_c[0], self.head_c[1] + hry * .88)   # chin
        head_world_c = lambda dx, dy: H @ T(dx, dy - hry * .88)
        self._ears(cv, p, head_world_c)                                # ears hang behind the body
        leg("l", p.get("leg_l", 0), p.get("foot_l", 0)); leg("r", p.get("leg_r", 0), p.get("foot_r", 0))
        paste(cv, self.body, root @ T(cx, hipy + 20), self.body_anchor)
        arm("l", p.get("arm_l", 0)); arm("r", p.get("arm_r", 0))
        head = self.head.copy(); self._face(head, p)
        paste(cv, head, H, head_anchor)
        if self.bandana:
            paste(cv, self.bandana, root @ T(cx, hipy - self.body_h * .78), (150, 20))
        for spr, off, ang, dx in self.hair:
            M = head_world_c(dx, -hry * .92) @ R(ang + p.get("hair", 0))
            paste(cv, spr, M, off)
        bb = cv.getbbox()
        # crop to a fixed frame (feet at bottom centre) and scale to output size
        out = cv.crop((int(cx - 700), 0, int(cx + 700), Hc))
        s = self.scale
        return out.resize((int(out.width * s), int(out.height * s)), Image.Resampling.LANCZOS)

def clamp(v, a=0.0, b=1.0): return max(a, min(b, v))

# ---------------------------------------------------------------- motion library
def walk_pose(t, speed=1.0, turn=.6, ph=0.0):
    """natural cartoon walk cycle (2 steps per cycle)"""
    c = (t * 1.8 * speed + ph) * 2 * math.pi
    s = math.sin(c)
    p = dict(turn=turn, look=(turn * .8, 0))
    p["leg_l"] = 16 * s; p["leg_r"] = -16 * s
    p["foot_l"] = 34 * max(0, math.sin(c + math.pi / 2)) if s > -.2 else 0
    p["foot_r"] = 34 * max(0, math.sin(c - math.pi / 2)) if s < .2 else 0
    p["foot_l"] = 46 * max(0, math.cos(c)) ** 1.4; p["foot_r"] = 46 * max(0, -math.cos(c)) ** 1.4
    p["arm_l"] = -28 * s; p["arm_r"] = -28 * s
    p["body_lift"] = 14 * abs(math.cos(c)); p["lean"] = 3 * turn + 2 * math.sin(c)
    p["head_tilt"] = -2.5 * math.sin(c + .6); p["head_dy"] = 6 * math.sin(2 * c + 1)
    p["ear_l"] = 9 * math.sin(2 * c - 1.2); p["ear_r"] = 9 * math.sin(2 * c - .9)
    p["hair"] = 6 * math.sin(2 * c - 1.5); p["tail"] = 14 * math.sin(c)
    return p
