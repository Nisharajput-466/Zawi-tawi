"""Rebuild Zawi & Tawi into a neutral standing pose made of separate parts, so they can really walk.
- removes the raised arm and the kicked leg, fills the body/ear/face behind them
- cuts the standing leg and the side arm out as sprites; the other leg/arm is a mirrored copy
Writes assets/parts/<name>_body.png, <name>_leg.png, <name>_arm.png and <name>_parts.json
"""
import json, os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
A = lambda *p: os.path.join(HERE, "assets", *p)
OUT = A("parts"); os.makedirs(OUT, exist_ok=True)

DEF = {
    "zawi": dict(
        file="zawi.png", center_x=336,
        leg=dict(poly=[(322, 562), (442, 562), (450, 640), (442, 668), (330, 668), (318, 620)], pivot=(385, 580)),
        kicked=[(190, 492), (332, 505), (348, 600), (312, 658), (218, 664), (186, 612)],
        arm=dict(poly=[(306, 398), (312, 487), (240, 500), (152, 497), (138, 440), (200, 402)], pivot=(295, 445)),
        raised=[(418, 418), (438, 338), (485, 328), (550, 338), (550, 400), (472, 458), (444, 472)],
        fill=[[(232, 402), (442, 402), (452, 480), (447, 560), (420, 602), (330, 607), (250, 592), (226, 520), (224, 440)],
              [(430, 130), (520, 160), (590, 300), (580, 410), (535, 410), (500, 340), (480, 240), (440, 200)],   # ear behind fist
              [(150, 95), (520, 95), (560, 300), (520, 405), (215, 420), (140, 300)]],                        # head
    ),
    "tawi": dict(
        file="tawi_open.png", center_x=312,
        leg=dict(poly=[(185, 512), (302, 522), (306, 600), (291, 656), (256, 676), (148, 674), (138, 620)], pivot=(250, 545)),
        kicked=[(318, 518), (430, 476), (528, 476), (534, 622), (420, 662), (328, 652), (306, 600)],
        arm=dict(poly=[(272, 372), (282, 462), (200, 472), (118, 467), (108, 388), (200, 370)], pivot=(265, 415)),
        raised=[(413, 383), (433, 328), (438, 282), (532, 276), (538, 372), (472, 432), (446, 452)],
        fill=[[(198, 382), (432, 378), (446, 460), (432, 560), (392, 610), (300, 620), (214, 602), (190, 520), (194, 430)],
              [(120, 110), (460, 100), (470, 300), (430, 380), (250, 390), (150, 360), (110, 250)]],
    ),
}

def poly_mask(size, polys, blur=0):
    m = Image.new("L", size, 0); d = ImageDraw.Draw(m)
    for p in polys: d.polygon(p, fill=255)
    if blur: m = m.filter(ImageFilter.GaussianBlur(blur))
    return np.array(m)

def build(name):
    D = DEF[name]
    im = Image.open(A(D["file"])).convert("RGBA"); W, H = im.size
    a = np.array(im); rgb = a[..., :3].copy(); alpha = a[..., 3].copy()
    # give transparent pixels a plausible colour first so inpainting near the outline doesn't pull in black
    small = cv2.resize(rgb, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    holes = (cv2.resize(alpha, (W // 4, H // 4)) < 128).astype(np.uint8) * 255
    small = cv2.inpaint(small, holes, 5, cv2.INPAINT_TELEA)
    bgfill = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
    rgb = np.where(alpha[..., None] < 128, bgfill, rgb)

    # ---- limb sprites (soft-edged cut-outs from the original)
    def sprite(poly, top_feather=0):
        m = poly_mask((W, H), [poly], 1.5).astype(np.float32) / 255
        if top_feather:
            y0 = min(p[1] for p in poly)
            ramp = np.clip((np.arange(H) - y0) / top_feather, 0, 1)[:, None]
            m *= ramp
        spr = a.copy(); spr[..., 3] = (spr[..., 3].astype(np.float32) * m).astype(np.uint8)
        bb = Image.fromarray(spr).getbbox(); return Image.fromarray(spr).crop(bb), bb
    leg, lbb = sprite(D["leg"]["poly"], 22); arm, abb = sprite(D["arm"]["poly"])

    # ---- body: remove every limb, rebuild what was hidden behind them
    remove = poly_mask((W, H), [D["leg"]["poly"], D["kicked"], D["arm"]["poly"], D["raised"]])
    remove = cv2.dilate(remove, np.ones((5, 5), np.uint8))
    fill = poly_mask((W, H), D["fill"])
    inp = ((remove > 0) & (fill > 0)).astype(np.uint8) * 255
    # 1) fill from the mirror-image side of the body (real fur texture), 2) inpaint only what's left
    cxm = D["center_x"]
    xs = np.clip(2 * cxm - np.arange(W), 0, W - 1)
    mir_rgb = rgb[:, xs]; mir_ok = (alpha[:, xs] > 200) & (remove[:, xs] == 0)
    use = (inp > 0) & mir_ok
    rgb2 = rgb.copy(); rgb2[use] = mir_rgb[use]
    left = ((inp > 0) & ~use).astype(np.uint8) * 255
    body_rgb = cv2.inpaint(np.ascontiguousarray(rgb2), left, 9, cv2.INPAINT_TELEA)
    # feather the seam between original and mirrored fur
    seam = cv2.GaussianBlur((inp > 0).astype(np.float32), (0, 0), 2.5)[..., None]
    body_rgb = (rgb * (1 - seam) + body_rgb * seam).astype(np.uint8)
    body_rgb[inp > 0] = cv2.inpaint(np.ascontiguousarray(rgb2), left, 9, cv2.INPAINT_TELEA)[inp > 0]
    # soft fur grain over filled areas so they don't look plastic
    grain = cv2.GaussianBlur(np.random.default_rng(1).normal(0, 7, (H, W)).astype(np.float32), (0, 0), 1.1)
    fm = cv2.GaussianBlur((left > 0).astype(np.float32), (0, 0), 3)
    body_rgb = np.clip(body_rgb.astype(np.float32) + (grain * fm)[..., None], 0, 255).astype(np.uint8)
    keep = np.where(remove > 0, (fill > 0) * 255, 255).astype(np.uint8)          # removed & outside fill -> transparent
    keep = cv2.GaussianBlur(keep, (0, 0), 1.5)
    body_a = np.minimum(alpha, keep) if True else alpha
    body_a = np.where((remove > 0) & (fill > 0), np.maximum(body_a, cv2.GaussianBlur(fill, (0, 0), 1.5)), body_a)
    body = Image.fromarray(np.dstack([body_rgb, body_a]).astype(np.uint8), "RGBA")

    cx = D["center_x"]
    lp, ap = D["leg"]["pivot"], D["arm"]["pivot"]
    info = dict(
        size=[W, H],
        leg=dict(file=f"{name}_leg.png", pivot_in_sprite=[lp[0] - lbb[0], lp[1] - lbb[1]], attach_l=list(lp), attach_r=[2 * cx - lp[0], lp[1]], left_is_original=lp[0] < cx),
        arm=dict(file=f"{name}_arm.png", pivot_in_sprite=[ap[0] - abb[0], ap[1] - abb[1]], attach_l=list(ap), attach_r=[2 * cx - ap[0], ap[1]], left_is_original=ap[0] < cx),
    )
    body.save(os.path.join(OUT, f"{name}_body.png")); leg.save(os.path.join(OUT, f"{name}_leg.png")); arm.save(os.path.join(OUT, f"{name}_arm.png"))
    json.dump(info, open(os.path.join(OUT, f"{name}_parts.json"), "w"), indent=1)
    return body, leg, arm, info

def place(canvas, spr, pivot_in, attach, angle=0, mirror=False, dy=0):
    """paste sprite so its pivot lands on attach, rotated around the pivot"""
    if mirror:
        spr = spr.transpose(Image.FLIP_LEFT_RIGHT); pivot_in = (spr.width - pivot_in[0], pivot_in[1])
    R = int(max(spr.size) * 1.5)
    big = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
    big.alpha_composite(spr, (int(R - pivot_in[0]), int(R - pivot_in[1])))
    if angle: big = big.rotate(angle, resample=Image.BICUBIC, center=(R, R))
    canvas.alpha_composite(big, (int(attach[0] - R), int(attach[1] - R + dy)))

def assemble(body, leg, arm, info, legs=(0, 0), arms=(-35, 35), lift=(0, 0)):
    W, H = info["size"]; c = Image.new("RGBA", (W + 200, H + 200), (0, 0, 0, 0)); o = 100
    L, Ar = info["leg"], info["arm"]
    for side, ang, dy in (("l", legs[0], -lift[0]), ("r", legs[1], -lift[1])):
        mir = (side == "r") == L["left_is_original"]
        att = L["attach_" + side]
        place(c, leg, L["pivot_in_sprite"], (att[0] + o, att[1] + o), ang, mir, dy)
    c.alpha_composite(body, (o, o))
    for side, ang, dy in (("l", legs[0], -lift[0]), ("r", legs[1], -lift[1])):
        mir = (side == "r") == L["left_is_original"]
        att = L["attach_" + side]
        place(c, leg, L["pivot_in_sprite"], (att[0] + o, att[1] + o), ang, mir, dy)
    body_drawn = True
    for side, ang in (("l", arms[0]), ("r", arms[1])):
        mir = (side == "r") == Ar["left_is_original"]
        att = Ar["attach_" + side]
        place(c, arm, Ar["pivot_in_sprite"], (att[0] + o, att[1] + o), ang, mir)
    return c

if __name__ == "__main__":
    tiles = []
    for n in ("zawi", "tawi"):
        b, l, ar, info = build(n)
        for kw in (dict(), dict(legs=(10, 6), lift=(22, 0), arms=(-15, 50)), dict(legs=(-6, -10), lift=(0, 22), arms=(-50, 15))):
            t = assemble(b, l, ar, info, **kw); bg = Image.new("RGBA", t.size, (150, 200, 250, 255)); bg.alpha_composite(t); tiles.append(bg)
        bb = Image.new("RGBA", b.size, (150, 200, 250, 255)); bb.alpha_composite(b); tiles.append(bb)
    w = max(t.width for t in tiles); h = max(t.height for t in tiles)
    sheet = Image.new("RGB", (w * 4, h * 2), "white")
    for i, t in enumerate(tiles): sheet.paste(t.convert("RGB"), ((i % 4) * w, (i // 4) * h))
    sheet.save("/tmp/claude-0/s/400977431422/neutral.png")
