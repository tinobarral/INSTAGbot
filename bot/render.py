"""Génère les slides du carrousel (1080x1350, JPEG) à partir d'une spec JSON."""
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageEnhance

W, H = 1080, 1350
FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")
ARCH = os.path.join(FONTS, "ArchivoBlack-Regular.ttf")
INTER_B = os.path.join(FONTS, "Inter-Black.otf")
INTER_M = os.path.join(FONTS, "Inter-Medium.otf")
INTER_SB = os.path.join(FONTS, "Inter-SemiBold.otf")
EMOJI = os.path.join(FONTS, "NotoColorEmoji.ttf")

BLUE = (45, 140, 255)
CYAN = (0, 220, 255)
WHITE = (255, 255, 255)
GREY = (170, 180, 200)


def font(p, s):
    return ImageFont.truetype(p, s)


# ---------- fonds ----------

def photo_background(path):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    im = ImageOps.fit(im, (W, H), Image.LANCZOS, centering=(0.5, 0.35))
    im = ImageEnhance.Brightness(im).enhance(0.8)
    im = Image.blend(im, Image.new("RGB", (W, H), (10, 30, 80)), 0.22)
    fade = Image.new("L", (W, H), 0)
    fd = ImageDraw.Draw(fade)
    for yy in range(H):
        t = max(0, (yy - 280) / (H - 280))
        fd.line([(0, yy), (W, yy)], fill=int(40 + 205 * t ** 1.1))
    return Image.composite(Image.new("RGB", (W, H), (3, 5, 12)), im, fade)


def blurred_photo_background(path):
    """Version floutée et très sombre de la photo, pour les slides de contenu."""
    im = photo_background(path).filter(ImageFilter.GaussianBlur(28))
    return ImageEnhance.Brightness(im).enhance(0.45)


def graphic_background(seed):
    random.seed(seed)
    img = Image.new("RGB", (W, H), (6, 9, 20))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(6 + 8 * t), int(9 + 10 * t), int(20 + 22 * (1 - abs(t - .4)))))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse([W - 620, -260, W + 260, 560], fill=(20, 70, 170))
    g.ellipse([-300, 700, 420, 1500], fill=(10, 40, 110))
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    img = Image.fromarray(np.clip(np.asarray(img, dtype="int16") + np.asarray(glow, dtype="int16"), 0, 255).astype("uint8"))
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(-12, 13):
        d.line([(W / 2 + i * 22, 700), (W / 2 + i * 200, H)], fill=(60, 130, 255, 40), width=2)
    y, step = 700, 8
    while y < H:
        d.line([(0, y), (W, y)], fill=(60, 130, 255, 35), width=2)
        step *= 1.35
        y += step
    for _ in range(14):
        x, yy = random.randint(0, W), random.randint(80, 650)
        pts = [(x, yy)]
        for _ in range(3):
            if random.random() < .5:
                x += random.choice([-1, 1]) * random.randint(60, 180)
            else:
                yy += random.choice([-1, 1]) * random.randint(40, 120)
            pts.append((x, yy))
        d.line(pts, fill=(80, 160, 255, 45), width=3)
        d.ellipse([x - 6, yy - 6, x + 6, yy + 6], outline=(90, 180, 255, 90), width=3)
    fade = Image.new("L", (W, H), 0)
    fd = ImageDraw.Draw(fade)
    for yy in range(H):
        t = max(0, (yy - 380) / (H - 380))
        fd.line([(0, yy), (W, yy)], fill=int(200 * t ** 1.2))
    return Image.composite(Image.new("RGB", (W, H), (3, 5, 12)), img, fade)


# ---------- éléments ----------

def draw_brand(d, brand):
    x, y = 60, 52
    d.polygon([(x + 18, y), (x, y + 34), (x + 14, y + 34), (x + 6, y + 60), (x + 30, y + 22), (x + 16, y + 22), (x + 24, y)], fill=CYAN)
    d.text((x + 44 + 2, y + 6), brand, font=font(ARCH, 38), fill=(0, 0, 0, 140))
    d.text((x + 44, y + 4), brand, font=font(ARCH, 38), fill=WHITE)


def draw_counter(d, n, total):
    f = font(INTER_SB, 30)
    txt = f"{n}/{total}"
    w = d.textlength(txt, font=f)
    d.rounded_rectangle([W - 60 - w - 36, 50, W - 60, 104], radius=27, fill=(0, 0, 0, 90))
    d.text((W - 60 - w - 18, 60), txt, font=f, fill=WHITE)


def draw_swipe(d):
    y = H - 70
    d.line([(W - 330, y), (W - 80, y)], fill=WHITE, width=4)
    d.polygon([(W - 80, y), (W - 104, y - 12), (W - 104, y + 12)], fill=WHITE)


def paste_emoji(img, ch, cx, y, size):
    f = font(EMOJI, 109)
    tmp = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
    ImageDraw.Draw(tmp).text((8, 8), ch, font=f, embedded_color=True)
    bbox = tmp.getbbox()
    if not bbox:
        return
    tmp = tmp.crop(bbox).resize((size, size), Image.LANCZOS)
    img.paste(tmp, (int(cx - size / 2), int(y)), tmp)


def gradient_text(img, d, text, pos, f):
    bbox = [int(v) for v in d.textbbox(pos, text, font=f)]
    h = bbox[3] - bbox[1]
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).text(pos, text, font=f, fill=255)
    grad = Image.new("RGB", img.size)
    gd = ImageDraw.Draw(grad)
    for yy in range(bbox[1], bbox[3] + 1):
        t = (yy - bbox[1]) / max(1, h)
        gd.line([(bbox[0], yy), (bbox[2], yy)], fill=tuple(int(a + (b - a) * t) for a, b in zip(CYAN, BLUE)))
    glow = mask.filter(ImageFilter.GaussianBlur(18))
    img.paste(Image.new("RGB", img.size, BLUE), (0, 0), glow.point(lambda v: int(v * .6)))
    img.paste(grad, (0, 0), mask)


def centered_lines(img, d, lines, y, size, gap=1.08):
    for text, highlight in lines:
        text = text.upper()
        s = size
        f = font(ARCH, s)
        while d.textlength(text, font=f) > W - 170:
            s -= 2
            f = font(ARCH, s)
        w = d.textlength(text, font=f)
        if highlight:
            gradient_text(img, d, text, ((W - w) / 2, y), f)
        else:
            d.text(((W - w) / 2 + 4, y + 5), text, font=f, fill=(0, 0, 0, 170))
            d.text(((W - w) / 2, y), text, font=f, fill=WHITE)
        y += s * gap
    return y


def wrap(d, text, f, maxw):
    # espaces insécables à la française : pas de « ou : seul en fin de ligne
    nb = " "
    text = (text.replace("« ", "«" + nb).replace(" »", nb + "»").replace(" :", nb + ":")
            .replace(" ?", nb + "?").replace(" !", nb + "!").replace("Suis @", "Suis" + nb + "@"))
    lines, cur = [], ""
    for w in text.split(" "):
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


# ---------- slides ----------

def cover_slide(c, brand, total, photo=None, credit=None):
    img = photo_background(photo) if photo else graphic_background(1)
    d = ImageDraw.Draw(img, "RGBA")
    draw_brand(d, brand)
    draw_counter(d, 1, total)
    extra = max(0, len(c["title"]) - 4) * 118
    tag = c["tag"].upper()
    f = font(INTER_B, 28)
    tw = d.textlength(tag, font=f)
    ty = 600 - extra
    d.rounded_rectangle([(W - tw) / 2 - 22, ty, (W + tw) / 2 + 22, ty + 48], radius=10, fill=(230, 40, 60))
    d.text(((W - tw) / 2, ty + 8), tag, font=f, fill=WHITE)
    y = centered_lines(img, d, c["title"], 680 - extra, 110)
    if c.get("emoji"):
        paste_emoji(img, c["emoji"], W / 2, y + 30, 120)
        d = ImageDraw.Draw(img, "RGBA")
    if credit:
        cf = font(INTER_M, 20)
        txt = credit if d.textlength(credit, font=cf) < 600 else credit[:70] + "…"
        d.text((60, H - 82), txt, font=cf, fill=(200, 205, 215, 200))
    draw_swipe(d)
    return img


def content_slide(n, total, s, brand, footer=None, photo=None):
    img = blurred_photo_background(photo) if photo else graphic_background(n)
    d = ImageDraw.Draw(img, "RGBA")
    draw_brand(d, brand)
    draw_counter(d, n, total)
    y = centered_lines(img, d, s["title"], 200, 96) + 40
    fb = font(INTER_SB, 40)
    for ic, txt in s["items"]:
        lines = wrap(d, txt, fb, 760)
        h = len(lines) * 52 + 50
        d.rounded_rectangle([60, y, W - 60, y + h], radius=26, fill=(255, 255, 255, 22), outline=(80, 160, 255, 100), width=2)
        paste_emoji(img, ic, 120, y + h / 2 - 32, 64)
        d = ImageDraw.Draw(img, "RGBA")
        ty = y + 25
        for ln in lines:
            d.text((190, ty), ln, font=fb, fill=WHITE)
            ty += 52
        y += h + 24
    if footer:
        ff = font(INTER_M, 32)
        for ln in wrap(d, footer, ff, W - 160):
            w = d.textlength(ln, font=ff)
            d.text(((W - w) / 2, y + 20), ln, font=ff, fill=GREY)
            y += 44
    if n < total:
        draw_swipe(d)
    return img


def render(spec, out_dir, brand, handle, photo=None, credit=None, photo_all=True):
    """Crée les JPEG et renvoie la liste des chemins."""
    os.makedirs(out_dir, exist_ok=True)
    slides = spec["slides"]
    total = 1 + len(slides)
    imgs = [cover_slide(spec["cover"], brand, total, photo, credit)]
    for i, s in enumerate(slides, 2):
        footer = s.get("footer")
        if i == total:
            footer = ((footer + " ") if footer else "") + "Suis " + handle
        imgs.append(content_slide(i, total, s, brand, footer, photo if photo_all else None))
    paths = []
    for i, im in enumerate(imgs, 1):
        p = os.path.join(out_dir, f"slide_{i}.jpg")
        im.convert("RGB").save(p, "JPEG", quality=92)
        paths.append(p)
    return paths


if __name__ == "__main__":
    import json, sys
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    photo = sys.argv[3] if len(sys.argv) > 3 else None
    print(render(spec, sys.argv[2], "TECHFLASH", "@techflash.fr", photo, "Photo : test / CC BY-SA 4.0" if photo else None))
