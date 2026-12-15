"""2D puppet rig for Zawi & Tawi: soft-skinned bones (ears, arms, legs, tail, sprout/leaves, head)
plus blinking eyes and a talking mouth, all made from the single character image.

Rig.render(pose) -> RGBA image (padded by PAD on every side, at the working scale).
pose = dict(angles={bone: degrees}, blink=0..1, mouth=0..1)
"""
import math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter

PAD = 70  # working-scale pixels around the character so limbs can move outside the original bbox

# ---- rig definitions, in ORIGINAL cut-out pixel coordinates ------------------------------------------
# bone: (pivot, polygon, parent)   polygons only need to roughly cover the part
RIGS = {
    "zawi": dict(
        file="zawi.png",
        bones={
            "head":   ((330, 405), [(150, 95), (520, 95), (590, 300), (575, 410), (470, 410), (430, 395), (215, 420), (0, 430), (0, 150)], None),
            "ear_l":  ((205, 195), [(215, 150), (225, 260), (205, 405), (60, 420), (5, 390), (0, 230), (110, 160)], "head"),
            "ear_r":  ((445, 165), [(430, 130), (520, 160), (590, 300), (580, 410), (535, 410), (500, 340), (480, 240), (440, 200)], "head"),
            "sprout": ((305, 118), [(170, 0), (380, 0), (380, 60), (330, 125), (280, 125), (170, 80)], "head"),
            "arm_r":  ((420, 440), [(400, 440), (445, 330), (480, 335), (545, 345), (545, 400), (470, 470), (430, 480)], None),
            "arm_l":  ((290, 440), [(300, 410), (300, 480), (230, 505), (150, 480), (155, 430), (230, 405)], None),
            "tail":   ((215, 560), [(225, 520), (225, 600), (150, 600), (20, 520), (20, 440), (120, 440)], None),
            "leg_l":  ((300, 540), [(330, 520), (325, 600), (290, 655), (210, 650), (190, 600), (230, 525)], None),
            "leg_r":  ((385, 545), [(340, 530), (440, 530), (450, 670), (320, 670), (320, 600)], None),
        },
        eyes=[((280, 262), (66, 58)), ((442, 226), (44, 52))],
        mouth=((352, 293), (423, 360)),   # box
        smile=[(362, 306), (388, 318), (414, 304)],
        lid=(55, 25, 80),
        draw_order=["tail", "leg_l", "leg_r", "arm_l", "head", "ear_l", "ear_r", "sprout", "arm_r"],
    ),
    "tawi": dict(
        file="tawi_open.png",
        bones={
            "head":   ((310, 395), [(120, 110), (460, 100), (470, 300), (430, 380), (360, 390), (250, 390), (150, 360), (110, 250)], None),
            "ear_l":  ((165, 165), [(180, 130), (190, 250), (170, 340), (60, 340), (0, 300), (0, 170), (90, 140)], "head"),
            "ear_r":  ((385, 135), [(370, 95), (470, 95), (560, 170), (560, 265), (470, 265), (420, 230), (380, 175)], "head"),
            "sprout": ((270, 150), [(80, 30), (200, 0), (310, 0), (310, 100), (290, 160), (240, 160), (80, 110)], "head"),
            "arm_r":  ((415, 410), [(395, 420), (420, 360), (440, 285), (525, 285), (525, 370), (470, 430), (420, 450)], None),
            "arm_l":  ((255, 410), [(265, 380), (265, 450), (190, 470), (120, 455), (120, 395), (190, 380)], None),
            "leg_l":  ((245, 490), [(285, 470), (285, 600), (260, 670), (150, 670), (150, 560), (195, 480)], None),
            "leg_r":  ((370, 495), [(345, 470), (430, 470), (525, 500), (525, 620), (420, 620), (350, 560)], None),
        },
        eyes=[((229, 230), (52, 56)), ((374, 220), (46, 52))],
        mouth=((283, 268), (368, 352)),
        smile=[(293, 285), (325, 300), (357, 283)],
        lid=(70, 38, 15),
        draw_order=["leg_l", "leg_r", "arm_l", "head", "ear_l", "ear_r", "sprout", "arm_r"],
    ),
}

def _rot(pivot, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    px, py = pivot
    # x' = R (x - p) + p
    return np.array([[c, -s, px - c * px + s * py], [s, c, py - s * px - c * py]], np.float32)

def _apply(M, X, Y):
    return M[0, 0] * X + M[0, 1] * Y + M[0, 2], M[1, 0] * X + M[1, 1] * Y + M[1, 2]

class Rig:
    def __init__(self, name, assets_dir, height):
        R = RIGS[name]; self.R = R
        src = Image.open(f"{assets_dir}/{R['file']}").convert("RGBA")
        self.k = k = height / src.height
        w, h = int(src.width * k), height
        src = src.resize((w, h), Image.LANCZOS)
        S = lambda p: (p[0] * k + PAD, p[1] * k + PAD)
        self.W, self.H = w + 2 * PAD, h + 2 * PAD
        canvas = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0)); canvas.paste(src, (PAD, PAD))
        base = np.array(canvas)

        self.Yt = np.mgrid[0:self.H, 0:self.W][0].astype(np.float32)
        # ---- eyes-closed and mouth-closed variants
        def inpaint(arr, mask):
            rgb = cv2.inpaint(np.ascontiguousarray(arr[..., :3]), mask, 7, cv2.INPAINT_TELEA)
            out = arr.copy(); out[..., :3] = rgb; return out
        eye_mask = np.zeros((self.H, self.W), np.uint8)
        for (c, r) in R["eyes"]:
            cx, cy = S(c); cv2.ellipse(eye_mask, (int(cx), int(cy)), (int(r[0] * k) + 4, int(r[1] * k) + 4), 0, 0, 360, 255, -1)
        # closed eyes: fill each eye with the surrounding fur colour (soft edge + fur grain), then draw lids
        closed = base.copy()
        rng = np.random.default_rng(3)
        for (c, r) in R["eyes"]:
            cx, cy = S(c); rx, ry = r[0] * k + 5, r[1] * k + 5
            ring = np.zeros((self.H, self.W), np.uint8)
            cv2.ellipse(ring, (int(cx), int(cy)), (int(rx + 10), int(ry + 10)), 0, 0, 360, 255, -1)
            cv2.ellipse(ring, (int(cx), int(cy)), (int(rx + 2), int(ry + 2)), 0, 0, 360, 0, -1)
            sel = (ring > 0) & (base[..., 3] > 200)
            px = base[sel][:, :3].astype(np.float32)
            lum = px.mean(1); px = px[(lum > np.percentile(lum, 35))]          # skip dark lashes/brows
            col = np.median(px, 0)
            m = np.zeros((self.H, self.W), np.float32)
            cv2.ellipse(m, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 1.0, -1)
            m = cv2.GaussianBlur(m, (0, 0), 3)[..., None]
            grain = rng.normal(0, 6, (self.H, self.W, 1)).astype(np.float32)
            grain = cv2.GaussianBlur(grain, (0, 0), 1.2)[..., None] if grain.ndim == 2 else cv2.GaussianBlur(grain[..., 0], (0, 0), 1.2)[..., None]
            shade = (np.clip((self.Yt - cy) / ry, -1, 1) * -8)[..., None]   # lid slightly lighter on top
            fill = np.clip(col[None, None, :] + grain + shade, 0, 255)
            closed[..., :3] = (closed[..., :3] * (1 - m) + fill * m).astype(np.uint8)
        ci = Image.fromarray(closed); d = ImageDraw.Draw(ci)
        for idx, (c, r) in enumerate(R["eyes"]):
            cx, cy = S(c); rx, ry = r[0] * k, r[1] * k
            lw = max(4, int(12 * k))
            d.arc((cx - rx * .85, cy - ry * .35, cx + rx * .85, cy + ry * .75), 195, 345, fill=R["lid"] + (255,), width=lw)
            outer = -1 if idx == 0 else 1     # lashes on the outer corner
            ox, oy = cx + outer * rx * .8, cy + ry * .12
            for j in range(2):
                d.line((ox, oy, ox + outer * (12 + 6 * j) * k * 1.3, oy - (10 - 12 * j) * k * 1.3), fill=R["lid"] + (255,), width=max(3, int(7 * k)))
        closed = np.array(ci)

        (mx0, my0), (mx1, my1) = S(R["mouth"][0]), S(R["mouth"][1])
        self.mbox = (int(mx0), int(my0), int(mx1), int(my1))
        mm = np.zeros((self.H, self.W), np.uint8)
        cv2.ellipse(mm, (int((mx0 + mx1) / 2), int((my0 + my1) / 2)), (int((mx1 - mx0) / 2) + 3, int((my1 - my0) / 2) + 3), 0, 0, 360, 255, -1)
        def mouthless(arr):
            a = Image.fromarray(inpaint(arr, mm)); dd = ImageDraw.Draw(a)
            pts = [S(p) for p in R["smile"]]
            dd.line(pts, fill=(110, 40, 50, 255), width=max(4, int(10 * k)), joint="curve")
            return np.array(a)
        self.base_open, self.base_closed = mouthless(base), mouthless(closed)
        # mouth patch with soft elliptical mask
        x0, y0, x1, y1 = self.mbox
        self.mpatch_open = Image.fromarray(base[y0:y1, x0:x1].copy())
        self.mpatch_closed = Image.fromarray(closed[y0:y1, x0:x1].copy())
        mk = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(mk).ellipse((2, 2, x1 - x0 - 2, y1 - y0 - 2), fill=255)
        self.mmask = mk.filter(ImageFilter.GaussianBlur(2))

        # ---- bone weights (source space)
        self.bones = {}
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        self.X, self.Y = xx, yy
        for name_, (pivot, poly, parent) in R["bones"].items():
            m = Image.new("L", (self.W, self.H), 0)
            ImageDraw.Draw(m).polygon([S(p) for p in poly], fill=255)
            m = np.array(m.filter(ImageFilter.GaussianBlur(10 * k + 3)), np.float32) / 255
            pv = S(pivot)
            dist = np.hypot(xx - pv[0], yy - pv[1])
            m *= np.clip(dist / (35 * k), 0, 1) ** 0.7   # fade near the joint for a soft bend
            self.bones[name_] = dict(pivot=pv, w=m, parent=parent)
        # the raised arm overlaps the head: keep it out of the head's weight
        if "arm_r" in self.bones:
            self.bones["head"]["w"] *= (1 - np.clip(self.bones["arm_r"]["w"] * 1.6, 0, 1))
        # normalise limb weights so overlaps never exceed 1
        limbs = [b for b in self.bones if b != "head"]
        tot = sum(self.bones[b]["w"] for b in limbs)
        scale = np.where(tot > 1, 1 / np.maximum(tot, 1e-6), 1)
        for b in limbs: self.bones[b]["w"] = self.bones[b]["w"] * scale

    def source(self, blink, mouth):
        """per-frame source image with eye and mouth state"""
        base = self.base_closed if blink > .5 else self.base_open
        img = Image.fromarray(base)
        if .25 < blink <= .5 or (blink > .5 and blink < .75):  # half-blink frame: blend
            img = Image.blend(Image.fromarray(self.base_open), Image.fromarray(self.base_closed), .5)
        if mouth > .12:
            x0, y0, x1, y1 = self.mbox
            patch = self.mpatch_closed if blink > .5 else self.mpatch_open
            h = max(2, int((y1 - y0) * mouth)); w = x1 - x0
            img.paste(patch.resize((w, h), Image.BILINEAR), (x0, y0), self.mmask.resize((w, h), Image.BILINEAR))
        return np.array(img)

    def render(self, pose):
        ang = pose.get("angles", {})
        X, Y = self.X, self.Y
        head_deg = ang.get("head", 0)
        Hm = _rot(self.bones["head"]["pivot"], head_deg)
        # forward map f(s): limbs first (children compose with head), then head
        FX, FY = X.copy(), Y.copy()
        for b, B in self.bones.items():
            if b == "head": continue
            a = ang.get(b, 0)
            if abs(a) < 1e-3: continue
            M = _rot(B["pivot"], a)
            tx, ty = _apply(M, X, Y)
            FX += B["w"] * (tx - X); FY += B["w"] * (ty - Y)
        if abs(head_deg) > 1e-3:
            wh = self.bones["head"]["w"].copy()
            for b, B in self.bones.items():
                if B["parent"] == "head": wh = np.maximum(wh, B["w"])
            hx, hy = _apply(Hm, FX, FY)
            FX += wh * (hx - FX); FY += wh * (hy - FY)
        DX, DY = FX - X, FY - Y
        # invert by fixed-point iteration: s = p - D(s)
        sx, sy = X.copy(), Y.copy()
        for _ in range(5):
            dx = cv2.remap(DX, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            dy = cv2.remap(DY, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            sx, sy = X - dx, Y - dy
        src = self.source(pose.get("blink", 0), pose.get("mouth", 1))
        # premultiply to avoid dark fringes
        f = src.astype(np.float32); a = f[..., 3:4] / 255; f[..., :3] *= a
        out = cv2.remap(f, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        al = out[..., 3:4]; rgb = np.where(al > 0, out[..., :3] / np.maximum(al / 255, 1e-6), 0)
        res = np.concatenate([np.clip(rgb, 0, 255), al], 2).astype(np.uint8)
        return Image.fromarray(res, "RGBA")
