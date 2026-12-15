import sys, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
cx, cy, sc = [float(v) for v in sys.argv[1:4]]
im = Image.open("tawi.png").convert("RGBA"); a = np.array(im)
rgb = cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2BGR)
# 1) paint out the closed-eye line with surrounding fur
lum = rgb.mean(axis=2); m = np.zeros(lum.shape, np.uint8)
y0, y1, x0, x1 = 228, 300, 165, 292
m[y0:y1, x0:x1] = (lum[y0:y1, x0:x1] < 150).astype(np.uint8) * 255
m = cv2.dilate(m, np.ones((7, 7), np.uint8))
rgb = cv2.inpaint(rgb, m, 9, cv2.INPAINT_TELEA)
base = Image.fromarray(cv2.cvtColor(rgb, cv2.COLOR_BGR2RGB)).convert("RGBA"); base.putalpha(im.getchannel("A"))
# 2) mirror the open eye over it
box = (333, 165, 427, 268)
raw = im.crop(box); eye = raw.transpose(Image.FLIP_LEFT_RIGHT)
eye = eye.resize((int(eye.width * sc), int(eye.height * sc)), Image.LANCZOS)
mask = Image.new("L", eye.size, 0); ImageDraw.Draw(mask).ellipse((3, 3, eye.width - 3, eye.height - 3), fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(3))
base.paste(eye.convert("RGB"), (int(cx - eye.width / 2), int(cy - eye.height / 2)), mask)
base.save("tawi_open.png")
base.crop((140, 130, 460, 330)).resize((640, 400)).save("/tmp/claude-0/s/400977431422/scratchpad/face2.png")
