"""Draws icon.ico / icon.png: gold ship's wheel on a navy plate with a port/stbd rudder arc."""
import math
from PIL import Image, ImageDraw

N = 1024
img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((40, 40, N - 40, N - 40), radius=200, fill=(16, 32, 58, 255))
d.rounded_rectangle((40, 40, N - 40, N - 40), radius=200, outline=(54, 197, 240, 255), width=18)
cx, cy = N / 2, N / 2 + 10
# port (red) / starboard (green) arc like a rudder angle indicator
R = 405
d.arc((cx - R, cy - R, cx + R, cy + R), 200, 270, fill=(229, 56, 59, 255), width=34)
d.arc((cx - R, cy - R, cx + R, cy + R), 270, 340, fill=(63, 191, 63, 255), width=34)
gold, dark = (240, 180, 60, 255), (150, 98, 24, 255)
# spokes with handles
for k in range(8):
    a = math.radians(k * 45 + 22.5)
    x0, y0 = cx + 60 * math.cos(a), cy + 60 * math.sin(a)
    x1, y1 = cx + 345 * math.cos(a), cy + 345 * math.sin(a)
    d.line((x0, y0, x1, y1), fill=gold, width=42)
    hx, hy = cx + 330 * math.cos(a), cy + 330 * math.sin(a)
    d.ellipse((hx - 36, hy - 36, hx + 36, hy + 36), fill=gold)
# rim
for r, w, c in ((250, 58, gold), (250, 10, dark)):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=c, width=w)
# hub
d.ellipse((cx - 85, cy - 85, cx + 85, cy + 85), fill=gold)
d.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), fill=(16, 32, 58, 255))
img.resize((256, 256), Image.LANCZOS).save("icon.png")
img.save("icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
