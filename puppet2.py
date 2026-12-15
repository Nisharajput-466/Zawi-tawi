"""Cut-out puppet rig for the neutral-pose Zawi & Tawi art (assets/v2/*_cut.png).
Separate layers: tail, ears, legs, body, arms, head, top leaves/sprout. Face: blinking lids + talking mouth.
Coordinates below are in the ORIGINAL 1086x1448 image.
"""
import math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
from cartoon import T, R, Sc, about, paste

DEF = {
    "tawi": dict(
        file="tawi_cut.png",
        head=dict(ell=(543, 515, 292, 242), pivot=(545, 745)),
        top=dict(poly=[(305, 120), (420, 80), (600, 70), (690, 110), (690, 260), (600, 350), (520, 350), (300, 220)], pivot=(585, 330)),
        ear_l=dict(poly=[(85, 440), (180, 300), (330, 275), (400, 300), (345, 380), (290, 520), (255, 655), (150, 660), (85, 600)], pivot=(355, 330)),
        ear_r=dict(poly=[(1000, 440), (905, 300), (755, 275), (690, 300), (745, 380), (800, 520), (830, 655), (935, 660), (1000, 600)], pivot=(730, 330)),
        body=dict(poly=[(372, 726), (715, 726), (790, 830), (805, 960), (760, 1090), (650, 1112), (545, 1118), (440, 1112), (330, 1090), (285, 960), (300, 830)]),
        arm_l=dict(poly=[(300, 790), (372, 800), (378, 900), (372, 1062), (240, 1062), (240, 960), (270, 860)], pivot=(345, 815)),
        arm_r=dict(poly=[(790, 790), (715, 800), (710, 900), (715, 1062), (845, 1062), (845, 960), (818, 860)], pivot=(742, 815)),
        leg_l=dict(poly=[(340, 1040), (535, 1040), (535, 1200), (520, 1325), (300, 1325), (305, 1200)], pivot=(440, 1085)),
        leg_r=dict(poly=[(552, 1040), (740, 1040), (775, 1220), (775, 1325), (555, 1325), (552, 1200)], pivot=(648, 1085)),
        tail=dict(poly=[(125, 805), (310, 805), (305, 940), (255, 955), (245, 1065), (125, 1065)], pivot=(300, 1000)),
        eyes=[((430, 500), (92, 84)), ((660, 500), (92, 84))], lash=(40, 25, 15),
        mouth=(548, 602, 70), lip=(115, 60, 30), feet_y=1318,
    ),
    "zawi": dict(
        file="zawi_cut.png",
        head=dict(ell=(545, 545, 288, 252), pivot=(545, 785)),
        top=dict(poly=[(355, 90), (420, 55), (560, 90), (680, 55), (740, 100), (720, 230), (580, 250), (565, 320), (525, 320), (515, 250), (370, 230)], pivot=(545, 305)),
        ear_l=dict(poly=[(70, 700), (120, 450), (240, 345), (340, 340), (330, 440), (300, 560), (285, 720), (220, 815), (120, 825)], pivot=(320, 385)),
        ear_r=dict(poly=[(1015, 700), (965, 450), (850, 345), (750, 340), (760, 440), (790, 560), (800, 720), (865, 815), (965, 825)], pivot=(765, 385)),
        body=dict(poly=[(380, 772), (710, 772), (790, 860), (800, 960), (760, 1110), (650, 1135), (545, 1140), (440, 1135), (335, 1110), (290, 960), (300, 860)]),
        arm_l=dict(poly=[(290, 840), (360, 850), (370, 930), (362, 1040), (250, 1040), (250, 930), (275, 880)], pivot=(345, 870)),
        arm_r=dict(poly=[(800, 840), (730, 850), (720, 930), (728, 1040), (835, 1040), (835, 930), (812, 880)], pivot=(745, 870)),
        leg_l=dict(poly=[(345, 1070), (535, 1070), (535, 1220), (525, 1325), (325, 1325), (330, 1220)], pivot=(440, 1110)),
        leg_r=dict(poly=[(555, 1070), (745, 1070), (765, 1220), (760, 1325), (560, 1325), (555, 1220)], pivot=(650, 1110)),
        tail=dict(poly=[(110, 980), (310, 980), (350, 1080), (345, 1170), (110, 1170)], pivot=(335, 1110)),
        eyes=[((415, 558), (100, 92)), ((678, 555), (100, 92))], lash=(30, 15, 40),
        mouth=(552, 662, 60), lip=(110, 60, 100), feet_y=1320,
    ),
}
ORDER = ["tail", "ear_l", "ear_r", "leg_l", "leg_r", "body", "arm_l", "arm_r", "head", "top"]
PARENT = {"ear_l": "head", "ear_r": "head", "top": "head"}

def _poly_mask(size, poly, blur=2.0):
    m = Image.new("L", size, 0); ImageDraw.Draw(m).polygon(poly, fill=255)
    return np.array(m.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255

def _inpaint(rgb, mask):
    return cv2.inpaint(np.ascontiguousarray(rgb), (mask > .5).astype(np.uint8) * 255, 9, cv2.INPAINT_TELEA)

class Puppet:
    def __init__(self, name, assets, scale):
        D = DEF[name]; self.D = D; self.s = s = scale
        src = np.array(Image.open(f"{assets}/{D['file']}").convert("RGBA"))
        Hh, Ww = src.shape[:2]; size = (Ww, Hh)
        rgb = src[..., :3].copy(); A = src[..., 3].astype(np.float32) / 255
        # plausible colour under transparent pixels (avoids dark fringes when inpainting at edges)
        sm = cv2.resize(rgb, (Ww // 4, Hh // 4), interpolation=cv2.INTER_AREA)
        holes = (cv2.resize(src[..., 3], (Ww // 4, Hh // 4)) < 128).astype(np.uint8) * 255
        rgb = np.where(A[..., None] < .5, cv2.resize(cv2.inpaint(sm, holes, 5, cv2.INPAINT_TELEA), size), rgb)
        grain = cv2.GaussianBlur(np.random.default_rng(2).normal(0, 6, (Hh, Ww)).astype(np.float32), (0, 0), 1.0)
        def with_grain(img, m):
            return np.clip(img.astype(np.float32) + (grain * cv2.GaussianBlur(m, (0, 0), 2))[..., None], 0, 255).astype(np.uint8)
        cx, cy, rx, ry = D["head"]["ell"]
        hm = np.zeros((Hh, Ww), np.float32); cv2.ellipse(hm, (cx, cy), (rx, ry), 0, 0, 360, 1.0, -1); hm = cv2.GaussianBlur(hm, (0, 0), 2)
        masks = {k: _poly_mask(size, D[k]["poly"]) for k in D if isinstance(D[k], dict) and "poly" in D[k]}
        masks["head"] = hm
        layers = {}
        # head: fill the forehead under the top leaves so they can wobble
        head_rgb = rgb.copy()
        under = (masks["top"] > .3) & (hm > .5)
        head_rgb = with_grain(_inpaint(head_rgb, cv2.dilate(under.astype(np.float32), np.ones((9, 9)))), under.astype(np.float32))
        top_only = masks["top"] * (1 - np.where(under, 0, 0))
        layers["head"] = (head_rgb, A * hm)
        layers["top"] = (rgb, A * masks["top"] * np.clip(1 - hm * 0, 0, 1))
        # ears: only the part outside the head
        for e in ("ear_l", "ear_r"): layers[e] = (rgb, A * masks[e] * (1 - hm * .0))
        # body: remove arms where they overlap the torso and rebuild the torso side underneath
        bm = masks["body"]
        arm_on_body = ((masks["arm_l"] + masks["arm_r"]) > .3) & (bm > .5)
        body_rgb = with_grain(_inpaint(rgb, cv2.dilate(arm_on_body.astype(np.float32), np.ones((11, 11)))), arm_on_body.astype(np.float32))
        bmask = cv2.GaussianBlur(bm, (0, 0), 4)            # soft bottom so the legs blend in
        layers["body"] = (body_rgb, np.maximum(A * bmask * (1 - (masks["arm_l"] + masks["arm_r"]).clip(0, 1) * (bm < .5)), 0))
        for a in ("arm_l", "arm_r"): layers[a] = (rgb, A * masks[a])
        for l in ("leg_l", "leg_r"):
            m = masks[l].copy(); y0 = min(p[1] for p in D[l]["poly"])
            m *= np.clip((np.arange(Hh)[:, None] - y0) / 30, 0, 1)
            layers[l] = (rgb, A * m)
        layers["tail"] = (rgb, A * masks["tail"] * (1 - masks["arm_l"]))
        # cut each layer to its bbox, scale
        self.parts = {}
        for k, (lr, la) in layers.items():
            a8 = (np.clip(la, 0, 1) * 255).astype(np.uint8)
            ys, xs = np.nonzero(a8 > 3); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            im = Image.fromarray(np.dstack([lr[y0:y1, x0:x1], a8[y0:y1, x0:x1]]), "RGBA")
            im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.Resampling.LANCZOS)
            pv = D[k]["pivot"] if "pivot" in D[k] else (cx, cy)
            self.parts[k] = dict(img=im, off=((x0) * s, (y0) * s), pivot=(pv[0] * s, pv[1] * s))
        # face data (scaled, in head-sprite coordinates)
        ho = self.parts["head"]["off"]
        self.eyes = [((ex * s - ho[0], ey * s - ho[1]), (erx * s, ery * s)) for (ex, ey), (erx, ery) in D["eyes"]]
        mx, my, mw = D["mouth"]; self.mouth = (mx * s - ho[0], my * s - ho[1], mw * s)
        # colours sampled from the art
        def sample(x, y, r=6): return tuple(int(v) for v in np.median(src[y - r:y + r, x - r:x + r, :3].reshape(-1, 3), 0))
        mid_x = int((D["eyes"][0][0][0] + D["eyes"][1][0][0]) / 2); mid_y = int(D["eyes"][0][0][1] - 25)
        lc = sample(mid_x, mid_y, 12); self.lid_col = [lc, lc]   # fur between the eyes
        self.muzzle_col = sample(mx, my + 40)
        # eyelid source: the head with the eyes painted out (inpainted fur), and a mask of the real eye shape
        hi = np.array(self.parts["head"]["img"]); rgb = np.ascontiguousarray(hi[..., :3]); hh, hw = rgb.shape[:2]
        yy, xx = np.mgrid[0:hh, 0:hw]; emask = np.zeros((hh, hw), np.uint8)
        fur = np.array(lc, float)
        for (ex, ey), (rx, ry) in self.eyes:
            inside = ((xx - ex) / (rx * 1.25)) ** 2 + ((yy - ey) / (ry * 1.25)) ** 2 < 1
            far = np.linalg.norm(rgb.astype(float) - fur, axis=2) > 55
            emask |= (inside & far).astype(np.uint8)
        emask = cv2.morphologyEx(emask * 255, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        emask = cv2.dilate(emask, np.ones((max(3, int(10 * s)),) * 2, np.uint8))
        self.eye_mask = cv2.GaussianBlur(emask, (0, 0), 1.5 * max(1, s * 2))
        fill = cv2.inpaint(rgb, cv2.dilate(emask, np.ones((5, 5), np.uint8)), 9, cv2.INPAINT_TELEA)
        fill = cv2.GaussianBlur(fill, (0, 0), 3)
        self.lid_img = fill
        self.W, self.H = int(Ww * s), int(Hh * s); self.feet_y = D["feet_y"] * s
        self.sz = s

    # ---------------------------------------------------------------- face
    def _face(self, head, p):
        d = ImageDraw.Draw(head); s = self.sz; D = self.D
        blink = p.get("blink", 0); happy = p.get("happy", False)
        for idx, ((ex, ey), (rx, ry)) in enumerate(self.eyes):
            if blink <= 0 and not happy: continue
            k = 1.0 if happy else blink
            yb = ey - ry + 2 * ry * k if k < .95 else ey + ry * 1.5
            al = self.eye_mask.copy(); al[:max(0, int(yb)) - 0, :] = al[:max(0, int(yb)), :]
            al[int(max(0, yb)):, :] = 0
            box = np.zeros_like(al); x0, x1 = int(ex - rx * 1.4), int(ex + rx * 1.4); box[:, max(0, x0):x1] = 1
            al = cv2.GaussianBlur(al * box, (0, 0), 1)
            lid = Image.fromarray(np.dstack([self.lid_img, al]), "RGBA")
            head.alpha_composite(lid)
            lw = max(3, int(14 * s))
            if k >= .95:   # closed: soft happy curve with lashes on the outer corner
                d.arc((ex - rx * .8, ey - ry * .35, ex + rx * .8, ey + ry * .65), 200, 340, fill=D["lash"], width=lw)
                sgn = -1 if idx == 0 else 1; ox, oy = ex + sgn * rx * .74, ey - ry * .05
                for j in range(2): d.line((ox, oy, ox + sgn * (24 + 10 * j) * s, oy - (16 - 18 * j) * s), fill=D["lash"], width=max(2, int(9 * s)))
            else:
                d.arc((ex - rx * .9, yb - ry * .25, ex + rx * .9, yb + ry * .25), 180, 360, fill=D["lash"], width=max(2, int(lw * .7)))
        # mouth
        m = p.get("mouth", 0.0)
        mx, my, mw = self.mouth
        if m > .06:
            w = mw * (.55 + .45 * min(1, m * 1.3)); hgt = mw * 1.15 * m
            if p.get("oo"): w = mw * .45
            d.ellipse((mx - mw * 1.05, my - 16 * s, mx + mw * 1.05, my + 30 * s), fill=self.muzzle_col)   # hide the closed smile
            mk = Image.new("L", head.size, 0); md = ImageDraw.Draw(mk)
            md.chord((mx - w, my - hgt * .25 - 8 * s, mx + w, my + hgt), 0, 180, fill=255)
            md.ellipse((mx - w, my - 10 * s, mx + w, my + 12 * s), fill=255)
            mk = mk.filter(ImageFilter.GaussianBlur(1))
            ol = Image.new("RGBA", head.size, self.D["lip"] + (0,)); ol.putalpha(mk.filter(ImageFilter.MaxFilter(max(3, int(9 * s) | 1)))); head.alpha_composite(ol)
            inner = Image.new("RGBA", head.size, (110, 30, 45, 0)); inner.putalpha(mk); head.alpha_composite(inner)
            tg = Image.new("RGBA", head.size, (0, 0, 0, 0))
            ImageDraw.Draw(tg).ellipse((mx - w * .62, my + hgt * .3, mx + w * .62, my + hgt * 1.15), fill=(250, 120, 140, 255))
            tg.putalpha(Image.fromarray(np.minimum(np.array(tg.getchannel("A")), np.array(mk)))); head.alpha_composite(tg)
            if self.D["file"].startswith("tawi"):
                for sgn in (-1, 1):
                    fx = mx + sgn * w * .45
                    d.polygon([(fx - 9 * s, my - 4 * s), (fx + 9 * s, my - 4 * s), (fx, my + 16 * s)], fill=(255, 255, 255))

    # ---------------------------------------------------------------- frame
    def draw(self, p):
        """returns (RGBA canvas, feet point). pose: lean, squash, body_lift, head_tilt, head_dy, ear_l, ear_r, top,
        arm_l, arm_r, leg_l, leg_r, foot_l, foot_r, tail, blink, happy, mouth(0..1), oo"""
        s = self.sz; pad = int(140 * s)
        cv = Image.new("RGBA", (self.W + 2 * pad, self.H + 2 * pad), (0, 0, 0, 0))
        O = T(pad, pad)
        P = self.parts
        hip = ((P["leg_l"]["pivot"][0] + P["leg_r"]["pivot"][0]) / 2, P["leg_l"]["pivot"][1])
        lift = p.get("body_lift", 0) * s
        sx, sy = p.get("squash", (1, 1))
        root = O @ T(0, -lift) @ about(hip[0], hip[1], R(p.get("lean", 0)) @ Sc(sx, sy))
        hp = P["head"]["pivot"]
        Hm = root @ T(0, p.get("head_dy", 0) * s) @ about(hp[0], hp[1], R(p.get("head_tilt", 0)))
        head = P["head"]["img"].copy(); self._face(head, p)
        for k in ORDER:
            part = P[k]; img = head if k == "head" else part["img"]
            pv = part["pivot"]; ang = p.get(k, 0) if k != "head" else 0
            if k.startswith("leg"):
                fl = p.get("foot_" + k[-1], 0) * s
                kk = 1 - .12 * min(1, fl / (50 * s + 1e-6))
                M = O @ T(0, -fl) @ about(pv[0], pv[1], R(ang) @ Sc(1, kk))
                # keep legs attached to the bobbing body a little
                M = T(0, -lift * .35) @ M
            elif k in PARENT:
                M = Hm @ about(pv[0], pv[1], R(ang))
            elif k == "head":
                M = Hm
            else:
                M = root @ about(pv[0], pv[1], R(ang))
            paste(cv, img, M @ T(part["off"][0], part["off"][1]), (0, 0))
        return cv, (pad + hip[0], pad + self.feet_y)

def walk_pose(t, ph=0.0, rate=1.8):
    c = (t * rate + ph) * 2 * math.pi; sn = math.sin(c)
    return dict(leg_l=13 * sn, leg_r=13 * sn, foot_l=75 * max(0, math.cos(c)) ** 1.4, foot_r=55 * max(0, -math.cos(c)) ** 1.4,
                arm_l=-22 * sn, arm_r=-22 * sn, body_lift=16 * abs(math.cos(c)), lean=2.5 * sn,
                head_tilt=-2.5 * math.sin(c + .6), head_dy=6 * math.sin(2 * c + 1),
                ear_l=6 * math.sin(2 * c - 1.2), ear_r=6 * math.sin(2 * c - .9), top=5 * math.sin(2 * c - 1.5), tail=12 * sn)
