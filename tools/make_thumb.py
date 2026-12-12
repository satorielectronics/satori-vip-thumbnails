#!/usr/bin/env python3
"""Make a 1280x720 Satori VIP thumbnail from a gameplay frame.

usage: make_thumb.py FRAME.jpg OUT.jpg "LINE ONE" "LINE TWO" [--accent ff3caa] [--bright 1.0] [--badge "GTA VI"]
FRAME may be YouTube's maxresdefault.jpg (16:9) or hq1/hq2/hq3.jpg (4:3, cropped automatically).
Accent palette used so far: ff3caa pink, 3ce678 green, ffcd3c yellow, ff5050 red, ff9628 orange, 50dcff cyan, aa78ff purple.
Needs: pip install pillow; font Anton (fonts/Anton-Regular.ttf in this repo).
"""
import argparse, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H = 1280, 720
ANTON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "Anton-Regular.ttf")
BADGE = "GTA VI"

def load_frame(path, frame):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    if frame != "maxresdefault":  # 4:3 letterboxed -> crop to 16:9
        ch = int(w * 9 / 16)
        top = (h - ch) // 2
        im = im.crop((0, top, w, top + ch))
    im = im.resize((W, H), Image.LANCZOS)
    if frame != "maxresdefault":
        im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=80, threshold=2))
    return im

def fit_font(text, max_w, start):
    size = start
    while size > 30:
        f = ImageFont.truetype(ANTON, size)
        if f.getbbox(text)[2] <= max_w:
            return f
        size -= 3
    return ImageFont.truetype(ANTON, size)

def render(path, frame, bright, lines, accent):
    bg = load_frame(path, frame)
    bg = ImageEnhance.Brightness(bg).enhance(bright)
    bg = ImageEnhance.Contrast(bg).enhance(1.15)
    bg = ImageEnhance.Color(bg).enhance(1.35)
    img = bg.convert("RGBA")

    # dark gradient on the left for text legibility + bottom vignette
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for x in range(W):
        a = int(max(0, 190 * (1 - x / (W * 0.68))))
        od.line([(x, 0), (x, H)], fill=(10, 0, 25, a))
    img = Image.alpha_composite(img, ov)
    vg = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vg).ellipse([-W * 0.25, -H * 0.35, W * 1.25, H * 1.35], fill=255)
    vg = vg.filter(ImageFilter.GaussianBlur(120))
    dark = Image.new("RGBA", (W, H), (0, 0, 0, 170))
    img = Image.composite(img, Image.alpha_composite(img, dark), vg)

    # text
    maxw = int(W * 0.62)
    x0 = int(W * 0.045)
    fonts = [fit_font(lines[0], maxw, 180), fit_font(lines[1], maxw, 160)]
    heights = [f.getbbox(t)[3] - f.getbbox(t)[1] for f, t in zip(fonts, lines)]
    gap = 26
    y = (H - (sum(heights) + gap)) // 2 + 20
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    pos = []
    for f, t, hgt in zip(fonts, lines, heights):
        pos.append((t, f, y - f.getbbox(t)[1]))
        sd.text((x0 + 6, y - f.getbbox(t)[1] + 8), t, font=f, fill=(0, 0, 0, 220), stroke_width=8, stroke_fill=(0, 0, 0, 220))
        y += hgt + gap
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    img = Image.alpha_composite(img, shadow)
    d = ImageDraw.Draw(img)
    for i, (t, f, yy) in enumerate(pos):
        d.text((x0, yy), t, font=f, fill=(255, 255, 255) if i == 0 else accent,
               stroke_width=7, stroke_fill=(10, 0, 20))

    # badges
    bf = ImageFont.truetype(ANTON, 40)
    bw = bf.getbbox(BADGE)[2]
    d.rounded_rectangle([30, 26, 30 + bw + 34, 26 + 64], 12, fill=accent)
    d.text((47, 26 + 32), BADGE, font=bf, fill=(10, 0, 20), anchor="lm")
    sf = ImageFont.truetype(ANTON, 32)
    d.text((W - 30, H - 26), "SATORI VIP", font=sf, fill=(255, 255, 255), anchor="rs",
           stroke_width=4, stroke_fill=(10, 0, 20))
    return img.convert("RGB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("frame"); ap.add_argument("out"); ap.add_argument("line1"); ap.add_argument("line2")
    ap.add_argument("--accent", default="ff3caa"); ap.add_argument("--bright", type=float, default=1.0)
    ap.add_argument("--badge", default="GTA VI")
    a = ap.parse_args()
    BADGE = a.badge
    kind = "maxresdefault" if "maxres" in os.path.basename(a.frame) else "hq"
    acc = tuple(int(a.accent[i:i + 2], 16) for i in (0, 2, 4))
    render(a.frame, kind, a.bright, [a.line1.upper(), a.line2.upper()], acc).save(a.out, quality=90)
    print(a.out)
