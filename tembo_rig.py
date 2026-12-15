"""Animal friends (user art): light rig on the idle pose (ear flaps, blinks, talking mouth) + pose sprites.
Tembo.draw(pose) -> (RGBA image, feet point).  pose: ear_l, ear_r (deg, + = flap out/up), blink 0..1, happy, mouth 0..1
Tembo.sprite(name, mirror) -> (RGBA image, feet point) for the hand-drawn poses."""
import os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
# per-character rig data, in pixels of <name>_idle.png
CFG = {
    "tembo": dict(head=(163, 140, 80, 82), eyes=[((143, 138), (27, 29)), ((210, 138), (27, 29))], mouth=(158, 186, 15),
                  ear_x=(104, 222), ear_ymax=228, ear_piv=[(100, 140), (226, 140)], fur=(176, 112), muzzle=(150, 197),
                  lash=(40, 30, 60), strip_y=(70, 215), cover=(-15, -6, 13, 8)),
    "twiga": dict(head=(180, 140, 90, 72), eyes=[((137, 138), (31, 32)), ((221, 125), (26, 30))], mouth=(185, 181, 20),
                  ear_x=(92, 234), ear_ymax=158, ear_piv=[(96, 118), (230, 96)], fur=(178, 104), muzzle=(187, 197),
                  lash=(70, 35, 20), strip_y=(80, 160), cover=(-29, -10, 29, 9)),
}
TONGUE = (100, 84, 190)

def _pad(im, p):
    c = Image.new("RGBA", (im.width + 2 * p, im.height + 2 * p), (0, 0, 0, 0)); c.alpha_composite(im, (p, p)); return c

class Friend:
    def __init__(self, name, height):
        self.name = name; C = self.C = CFG[name]; self.D = os.path.join(HERE, "assets", name)
        self.idle = Image.open(os.path.join(self.D, f"{name}_idle.png")).convert("RGBA")
        self.k = height / self.idle.height; self.height = height
        a = np.array(self.idle); al = a[..., 3]; h, w = al.shape
        yy, xx = np.mgrid[0:h, 0:w]
        cx, cy, rx, ry = C["head"]
        head = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1
        inner = ((xx - cx) / (rx - 22)) ** 2 + ((yy - cy) / (ry - 22)) ** 2 < 1
        ears = []; src = a.copy()
        for i, side in enumerate((xx < C["ear_x"][0], xx > C["ear_x"][1])):
            m = side & ~head & (yy < C["ear_ymax"]) & (al > 0)
            ext = (m | (head & ~inner & (xx < cx - 30 if i == 0 else xx > cx + 30) & (yy > C["strip_y"][0]) & (yy < C["strip_y"][1]))) & (al > 0)
            e = src.copy(); e[..., 3] = np.where(ext, al, 0); ears.append(Image.fromarray(e))   # ear + a strip tucked under the head
            a[..., 3] = np.where(m, 0, a[..., 3])
        self.ears = ears; self.base = Image.fromarray(a)
        rgb = np.ascontiguousarray(a[..., :3])
        def sample(x, y, r=3): return tuple(int(v) for v in np.median(rgb[y - r:y + r, x - r:x + r].reshape(-1, 3), 0))
        fur = np.array(sample(*C["fur"]), float); self.muzzle = sample(*C["muzzle"])
        em = np.zeros((h, w), np.uint8)
        for (ex, ey), (erx, ery) in C["eyes"]:
            ins = ((xx - ex) / (erx * 1.15)) ** 2 + ((yy - ey) / (ery * 1.15)) ** 2 < 1
            em |= (ins & (np.linalg.norm(rgb - fur, axis=2) > 45)).astype(np.uint8)
        em = cv2.dilate(cv2.morphologyEx(em * 255, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), np.ones((3, 3), np.uint8))
        self.eye_mask = cv2.GaussianBlur(em, (0, 0), 1)
        self.lid = cv2.GaussianBlur(cv2.inpaint(rgb, cv2.dilate(em, np.ones((3, 3), np.uint8)), 7, cv2.INPAINT_TELEA), (0, 0), 2)
        self.sprites = {}

    def _face(self, im, p):
        d = ImageDraw.Draw(im)
        blink = 1.0 if p.get("happy") else p.get("blink", 0)
        if blink > .05:
            for (ex, ey), (rx, ry) in self.C["eyes"]:
                yb = ey - ry * 1.15 + 2.3 * ry * blink if blink < .95 else ey + ry * 1.3
                al = self.eye_mask.copy(); al[int(max(0, yb)):, :] = 0
                box = np.zeros_like(al); box[:, max(0, ex - rx - 8):ex + rx + 8] = 1
                im.alpha_composite(Image.fromarray(np.dstack([self.lid, al * box]), "RGBA"))
                if blink >= .95: d.arc((ex - rx * .8, ey - ry * .45, ex + rx * .8, ey + ry * .55), 200, 340, fill=self.C["lash"], width=6)
                else: d.arc((ex - rx, yb - 5, ex + rx, yb + 5), 180, 360, fill=self.C["lash"], width=3)
        m = p.get("mouth", 0); tg = p.get("tongue", 0)
        if tg > .02: m = max(m, .55)
        if m > .06:
            mx, my, mw = self.C["mouth"]; c = self.C["cover"]
            d.ellipse((mx + c[0], my + c[1], mx + c[2], my + c[3]), fill=self.muzzle)
            w_ = mw * (.6 + .4 * m); hh = 6 + 16 * m
            d.ellipse((mx - w_ - 2, my - 6, mx + w_ + 2, my + hh + 2), fill=(200, 120, 150))
            d.ellipse((mx - w_, my - 4, mx + w_, my + hh), fill=(110, 35, 55))
            d.ellipse((mx - w_ * .6, my + hh * .45, mx + w_ * .6, my + hh * .95), fill=(250, 120, 140))
            if tg > .02:   # long blue giraffe tongue, sticking out and curling
                L = 8 + 46 * tg; x0, y0 = mx - 2, my + hh * .5; x1, y1 = x0 - L * .35, y0 + L
                d.line((x0, y0, x1, y1), fill=TONGUE, width=20); d.ellipse((x1 - 11, y1 - 11, x1 + 11, y1 + 11), fill=TONGUE)
                d.line((x0 - 2, y0 + 4, x1 + 2, y1 - 4), fill=(150, 135, 230), width=4)

    def draw(self, p=None):
        p = p or {}; P = 30
        cv = Image.new("RGBA", (self.idle.width + 2 * P, self.idle.height + 2 * P), (0, 0, 0, 0))
        for i, e in enumerate(self.ears):
            ang = p.get("ear_l" if i == 0 else "ear_r", 0) * (-1 if i == 0 else 1)
            px, py = self.C["ear_piv"][i]
            # rotate around the ear root (PIL rotates counter-clockwise for +)
            r = _pad(e, P).rotate(-ang if i == 0 else -ang, resample=Image.BICUBIC, center=(px + P, py + P))
            cv.alpha_composite(r)
        body = self.base.copy(); self._face(body, p)
        cv.alpha_composite(body, (P, P))
        cv = cv.resize((int(cv.width * self.k), int(cv.height * self.k)), Image.LANCZOS)
        fx = cv.width / 2 - 6 * self.k
        if p.get("mirror"): cv = cv.transpose(Image.FLIP_LEFT_RIGHT); fx = cv.width - fx
        return cv, (fx, (P + self.idle.height - 3) * self.k)

    def sprite(self, name, mirror=False):
        """hand-drawn pose <name>_<pose>.png at the same scale as the rig"""
        key = (name, mirror)
        if key not in self.sprites:
            im = Image.open(os.path.join(self.D, f"{self.name}_{name}.png")).convert("RGBA")
            im = im.resize((int(im.width * self.k), int(im.height * self.k)), Image.LANCZOS)
            if mirror: im = im.transpose(Image.FLIP_LEFT_RIGHT)
            im = _pad(im, 40)
            self.sprites[key] = (im, (im.width / 2, im.height - 40 - 3))
        return self.sprites[key]

def Tembo(height=520): return Friend("tembo", height)
def Twiga(height=700): return Friend("twiga", height)

if __name__ == "__main__":
    import sys
    T = Friend(sys.argv[1] if len(sys.argv) > 1 else "tembo", 400)
    ps = [dict(), dict(mouth=.9, ear_l=12, ear_r=12), dict(blink=.5), dict(happy=True, mouth=.6, ear_l=-8, ear_r=-8), dict(tongue=1.0)]
    ims = [T.draw(q)[0] for q in ps]
    sh = Image.new("RGB", (sum(i.width for i in ims), ims[0].height), (170, 210, 250)); x = 0
    for i in ims: sh.paste(i, (x, 0), i); x += i.width
    sh.save("/tmp/claude-0/s/400977431422/trig.png")
