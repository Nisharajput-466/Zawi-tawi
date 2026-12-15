"""Smooth 'limb bending' rig for ONE drawing: legs/arms/ears/tail swing around their joints by blending
rotations with soft weights (no cut-out holes, no swapping between different drawings).
WalkRig(name).frame(phase) -> (RGBA image, feet point).  phase in cycles (0..1 = one full stride, two steps)."""
import math, os, numpy as np, cv2
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))

# limb maps in pixels of the source drawing.  amp = swing (deg), ph = phase offset (cycles), lift = foot lift (px)
RIGS = {
    "zawi": dict(file="walk/zawi_walk_smile_0.png", feather=26, bob=14, limbs=[
        dict(poly=[(105, 515), (150, 488), (218, 492), (228, 560), (212, 618), (110, 612)], piv=(185, 492), amp=17, ph=0.0, lift=26),
        dict(poly=[(212, 500), (268, 462), (334, 468), (338, 560), (322, 628), (212, 628)], piv=(265, 472), amp=17, ph=0.5, lift=30),
        dict(poly=[(80, 378), (150, 356), (188, 378), (178, 450), (85, 450)], piv=(180, 372), amp=16, ph=0.5),
        dict(poly=[(318, 348), (372, 326), (410, 348), (404, 414), (326, 414)], piv=(322, 366), amp=16, ph=0.0),
        dict(poly=[(20, 425), (150, 425), (158, 528), (20, 528)], piv=(152, 482), amp=9, ph=0.25, double=True),
        dict(poly=[(0, 170), (150, 150), (160, 360), (0, 380)], piv=(150, 185), amp=4, ph=0.1, double=True),
        dict(poly=[(330, 150), (465, 170), (465, 380), (330, 360)], piv=(330, 185), amp=-4, ph=0.1, double=True),
    ]),
    "tawi": dict(file="walk/tawi_walk_smile_0.png", feather=26, bob=14, limbs=[
        dict(poly=[(95, 528), (150, 498), (212, 502), (218, 582), (198, 634), (92, 628)], piv=(170, 502), amp=17, ph=0.0, lift=26),
        dict(poly=[(208, 505), (262, 478), (324, 488), (338, 582), (332, 653), (208, 653)], piv=(256, 492), amp=17, ph=0.5, lift=30),
        dict(poly=[(72, 388), (150, 366), (188, 392), (168, 462), (78, 458)], piv=(176, 388), amp=16, ph=0.5),
        dict(poly=[(318, 348), (382, 326), (418, 350), (412, 422), (328, 422)], piv=(325, 374), amp=16, ph=0.0),
        dict(poly=[(22, 405), (142, 398), (152, 538), (28, 538)], piv=(146, 480), amp=9, ph=0.25, double=True),
        dict(poly=[(0, 120), (110, 110), (115, 310), (0, 320)], piv=(112, 150), amp=4, ph=0.1, double=True),
        dict(poly=[(380, 110), (472, 120), (472, 320), (378, 310)], piv=(380, 150), amp=-4, ph=0.1, double=True),
    ]),
    "tembo": dict(file="tembo/tembo_walk.png", feather=13, bob=9, limbs=[
        dict(poly=[(68, 300), (110, 278), (140, 290), (142, 352), (122, 361), (68, 361)], piv=(115, 286), amp=18, ph=0.0, lift=16),
        dict(poly=[(130, 290), (170, 268), (215, 278), (228, 361), (138, 361)], piv=(165, 283), amp=18, ph=0.5, lift=18),
        dict(poly=[(48, 225), (95, 208), (116, 235), (102, 288), (52, 282)], piv=(105, 220), amp=16, ph=0.5),
        dict(poly=[(204, 188), (246, 178), (268, 204), (258, 242), (214, 242)], piv=(212, 212), amp=16, ph=0.0),
        dict(poly=[(18, 243), (66, 243), (72, 292), (18, 292)], piv=(68, 268), amp=10, ph=0.25, double=True),
        dict(poly=[(0, 78), (88, 72), (94, 212), (0, 212)], piv=(92, 110), amp=5, ph=0.1, double=True),
        dict(poly=[(216, 78), (290, 84), (290, 202), (216, 202)], piv=(216, 115), amp=-5, ph=0.1, double=True),
    ]),
    "twiga": dict(file="twiga/twiga_walk.png", feather=13, bob=9, limbs=[
        dict(poly=[(38, 330), (80, 298), (122, 304), (128, 372), (112, 401), (38, 401)], piv=(95, 304), amp=18, ph=0.0, lift=16),
        dict(poly=[(138, 316), (180, 288), (216, 298), (244, 360), (244, 401), (148, 401)], piv=(176, 300), amp=18, ph=0.5, lift=18),
        dict(poly=[(4, 262), (66, 262), (72, 318), (4, 318)], piv=(66, 290), amp=12, ph=0.25, double=True),
    ]),
}

class WalkRig:
    def __init__(self, name, height=None, pad=60):
        cfg = self.cfg = RIGS[name]
        im = Image.open(os.path.join(HERE, "assets", cfg["file"])).convert("RGBA")
        self.k = (height / im.height) if height else 1.0
        P = pad
        big = Image.new("RGBA", (im.width + 2 * P, im.height + 2 * P), (0, 0, 0, 0)); big.alpha_composite(im, (P, P))
        self.src = np.array(big); h, w = self.src.shape[:2]
        self.P = P; self.feet = (P + im.width / 2, P + im.height - 4)
        ws = []
        for L in cfg["limbs"]:
            m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).polygon([(x + P, y + P) for x, y in L["poly"]], fill=255)
            ws.append(cv2.GaussianBlur(np.array(m, np.float32) / 255, (0, 0), cfg["feather"]))
        ws = np.array(ws); tot = ws.sum(0)
        over = np.maximum(1, tot); self.w = ws / over                     # limb weights (sum <= 1); body gets the rest
        self.yy, self.xx = np.mgrid[0:h, 0:w].astype(np.float32)

    def frame(self, phase, mirror=False):
        cfg = self.cfg; P = self.P
        mx = self.xx.copy() * 0; my = self.yy.copy() * 0; wb = 1 - self.w.sum(0)
        mx += wb * self.xx; my += wb * self.yy
        for L, wl in zip(cfg["limbs"], self.w):
            c = (phase * (2 if L.get("double") else 1) + L["ph"]) * 2 * math.pi
            a = math.radians(L["amp"] * math.sin(c))
            lift = L.get("lift", 0) * max(0, math.cos(c)) ** 1.5          # foot comes up while it swings forward
            px, py = L["piv"][0] + P, L["piv"][1] + P
            # inverse map: where does this output pixel come from? (rotate back around the joint, undo the lift)
            dx, dy = self.xx - px, self.yy + lift - py
            ca, sa = math.cos(-a), math.sin(-a)
            sx = px + dx * ca - dy * sa; sy = py + dx * sa + dy * ca
            mx += wl * sx; my += wl * sy
        out = cv2.remap(self.src, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        img = Image.fromarray(out)
        if self.k != 1.0: img = img.resize((int(img.width * self.k), int(img.height * self.k)), Image.LANCZOS)
        bob = cfg["bob"] * abs(math.sin(phase * 2 * math.pi)) * self.k     # up on each passing position
        fx = self.feet[0] * self.k
        if mirror: img = img.transpose(Image.FLIP_LEFT_RIGHT); fx = img.width - fx
        return img, (fx, self.feet[1] * self.k + bob)

if __name__ == "__main__":
    sheets = []
    for n in ("zawi", "tawi", "tembo", "twiga"):
        R = WalkRig(n, 300)
        fr = [R.frame(i / 8)[0] for i in range(8)]
        sh = Image.new("RGB", (sum(f.width for f in fr), fr[0].height), (170, 210, 250)); x = 0
        for f in fr: sh.paste(f, (x, 0), f); x += f.width
        sheets.append(sh)
    out = Image.new("RGB", (max(s.width for s in sheets), sum(s.height for s in sheets)), (170, 210, 250)); y = 0
    for s in sheets: out.paste(s, (0, y)); y += s.height
    out.save("/tmp/claude-0/s/400977431422/limbwarp.png")
