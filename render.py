"""Anno da Ronin renderer: carousel slides (1080x1350), stories (1080x1920), reels (1080x1920 mp4)."""
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(HERE, "fonts")
CINZEL_B = os.path.join(F, "Cinzel-Bold.ttf")
CINZEL = os.path.join(F, "Cinzel-Regular.ttf")
LORA = os.path.join(F, "Lora-Regular.ttf")
LORA_I = os.path.join(F, "Lora-Italic.ttf")
LORA_B = os.path.join(F, "Lora-Bold.ttf")

WHITE = (247, 240, 228)
GOLD = (232, 182, 96)
CRIMSON = (190, 52, 52)
SOFT = (225, 214, 196)
HANDLE = "@annodaronin"


def font(p, s):
    return ImageFont.truetype(p, s)


def cover(img, w, h):
    iw, ih = img.size
    s = max(w / iw, h / ih)
    img = img.resize((round(iw * s), round(ih * s)), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def wrap(d, text, f, maxw):
    lines = []
    for para in str(text).split("\n"):
        cur = ""
        for w in para.split():
            t = (cur + " " + w).strip()
            if d.textlength(t, font=f) <= maxw:
                cur = t
            else:
                if cur:
                    lines.append(cur)
                cur = w
        lines.append(cur)
    return [l for l in lines if l is not None]


def fit(d, text, path, size, maxw, maxlines, minsize=34):
    while size > minsize:
        f = font(path, size)
        ls = wrap(d, text, f, maxw)
        if len(ls) <= maxlines:
            return f, ls
        size -= 4
    f = font(path, minsize)
    return f, wrap(d, text, f, maxw)


def shade(img, top=0.0, bottom=0.85, start=0.35):
    """Vertical dark gradient for legibility."""
    w, h = img.size
    g = Image.new("L", (1, h))
    for y in range(h):
        t = y / h
        a = top if t < start else top + (bottom - top) * ((t - start) / (1 - start)) ** 1.2
        g.putpixel((0, y), int(255 * min(1, a)))
    g = g.resize((w, h))
    black = Image.new("RGB", (w, h), (8, 6, 5))
    return Image.composite(black, img, g)


def top_shade(img):
    """Darker at the top (where the text sits), lighter on the character, dark again at the bottom."""
    w, h = img.size
    g = Image.new("L", (1, h))
    for y in range(h):
        t = y / h
        a = 0.62 - 0.45 * min(1, t / 0.6) if t < 0.6 else 0.17 + 0.5 * ((t - 0.6) / 0.4) ** 1.5
        g.putpixel((0, y), int(255 * a))
    black = Image.new("RGB", (w, h), (8, 6, 5))
    return Image.composite(black, img, g.resize((w, h)))


def darken(img, amount=0.55, blur=6):
    img = img.filter(ImageFilter.GaussianBlur(blur)) if blur else img
    return ImageEnhance.Brightness(img).enhance(1 - amount)


def text_shadow(base, xy, text, f, fill, anchor="la", radius=6, spacing=0):
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text(xy, text, font=f, fill=(0, 0, 0, 200), anchor=anchor)
    sh = sh.filter(ImageFilter.GaussianBlur(radius))
    base.alpha_composite(sh)
    ImageDraw.Draw(base).text(xy, text, font=f, fill=fill, anchor=anchor)


def block(base, lines, f, x, y, fill, lh, center=False):
    for l in lines:
        if center:
            text_shadow(base, (base.width // 2, y), l, f, fill, anchor="ma")
        else:
            text_shadow(base, (x, y), l, f, fill)
        y += lh
    return y


def footer(base, idx=None, total=None, swipe=True):
    d = ImageDraw.Draw(base)
    w, h = base.size
    text_shadow(base, (70, h - 70), HANDLE, font(CINZEL, 28), SOFT, anchor="ls")
    if idx is not None and total and total > 1:
        r, gap = 7, 26
        x0 = w // 2 - (total - 1) * gap // 2
        for i in range(total):
            c = GOLD if i == idx else (150, 140, 125)
            d.ellipse([x0 + i * gap - r, h - 82 - r, x0 + i * gap + r, h - 82 + r], fill=c)
        if swipe and idx < total - 1:
            text_shadow(base, (w - 70, h - 70), "Scorri »", font(LORA_I, 30), SOFT, anchor="rs")


def hook_slide(bg, kicker, headline, sub, out, total):
    W, H = 1080, 1350
    img = shade(cover(bg, W, H), top=0.05, bottom=0.92, start=0.30).convert("RGBA")
    d = ImageDraw.Draw(img)
    hf, hl = fit(d, headline.upper(), CINZEL_B, 84, W - 140, 5)
    sf = font(LORA_I, 38)
    sl = wrap(d, sub, sf, W - 140)[:3]
    hlh = int(hf.size * 1.18)
    total_h = 60 + len(hl) * hlh + 30 + len(sl) * 52
    y = H - 150 - total_h
    text_shadow(img, (70, y), kicker.upper(), font(CINZEL_B, 36), GOLD)
    d.rectangle([70, y + 50, 170, y + 54], fill=CRIMSON)
    y = block(img, hl, hf, 70, y + 78, WHITE, hlh)
    block(img, sl, sf, 70, y + 18, SOFT, 52)
    footer(img, 0, total)
    img.convert("RGB").save(out, quality=92)


def value_slide(bg, num, title, body, out, idx, total):
    W, H = 1080, 1350
    img = darken(cover(bg, W, H), 0.62, 8).convert("RGBA")
    d = ImageDraw.Draw(img)
    text_shadow(img, (70, 150), f"{num:02d}", font(CINZEL_B, 150), GOLD)
    d.rectangle([70, 340, 170, 344], fill=CRIMSON)
    tf, tl = fit(d, title, CINZEL_B, 64, W - 140, 4)
    y = block(img, tl, tf, 70, 390, WHITE, int(tf.size * 1.2))
    bf, bl = fit(d, body, LORA, 44, W - 140, 9, 32)
    block(img, bl, bf, 70, y + 40, SOFT, int(bf.size * 1.45))
    footer(img, idx, total)
    img.convert("RGB").save(out, quality=92)


def cta_slide(bg, line, out, idx, total):
    W, H = 1080, 1350
    img = darken(cover(bg, W, H), 0.5, 4).convert("RGBA")
    d = ImageDraw.Draw(img)
    f1, l1 = fit(d, line, LORA_I, 46, W - 160, 4)
    y = 300
    y = block(img, l1, f1, 0, y, SOFT, 64, center=True)
    y += 70
    text_shadow(img, (W // 2, y), "COMMENTA", font(CINZEL, 52), WHITE, anchor="ma")
    text_shadow(img, (W // 2, y + 70), "RONIN", font(CINZEL_B, 150), GOLD, anchor="ma")
    text_shadow(img, (W // 2, y + 250), "e ti mando la guida in DM", font(LORA_I, 44), WHITE, anchor="ma")
    d.rectangle([W // 2 - 60, y + 340, W // 2 + 60, y + 344], fill=CRIMSON)
    text_shadow(img, (W // 2, y + 390), "Salva il post · Condividilo con chi ne ha bisogno", font(LORA, 34), SOFT, anchor="ma")
    footer(img, idx, total, swipe=False)
    img.convert("RGB").save(out, quality=92)


def quote_card(bg, kicker, quote, foot, out, W=1080, H=1920, size=76):
    """Big centered quote on the image (stories, reel overlay background)."""
    img = top_shade(cover(bg, W, H)).convert("RGBA")
    d = ImageDraw.Draw(img)
    qf, ql = fit(d, quote, CINZEL_B, size, W - 160, 7)
    lh = int(qf.size * 1.25)
    y = 420
    if kicker:
        text_shadow(img, (W // 2, y - 90), kicker.upper(), font(CINZEL_B, 36), GOLD, anchor="ma")
        d.rectangle([W // 2 - 50, y - 38, W // 2 + 50, y - 34], fill=CRIMSON)
    y = block(img, ql, qf, 0, y, WHITE, lh, center=True)
    if foot:
        ff, fl = fit(d, foot, LORA_I, 42, W - 200, 3)
        block(img, fl, ff, 0, y + 50, SOFT, 58, center=True)
    text_shadow(img, (W // 2, H - 200), HANDLE, font(CINZEL, 32), SOFT, anchor="ma")
    img.convert("RGB").save(out, quality=92)


def overlay_png(kicker, quote, foot, out, W=1080, H=1920):
    """Transparent text layer for reels."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    qf, ql = fit(d, quote, CINZEL_B, 78, W - 160, 7)
    lh = int(qf.size * 1.25)
    y = 420
    if kicker:
        text_shadow(img, (W // 2, y - 90), kicker.upper(), font(CINZEL_B, 36), GOLD, anchor="ma", radius=8)
    y = block(img, ql, qf, 0, y, WHITE, lh, center=True)
    if foot:
        ff, fl = fit(d, foot, LORA_I, 42, W - 200, 3)
        block(img, fl, ff, 0, y + 50, SOFT, 58, center=True)
    text_shadow(img, (W // 2, H - 260), HANDLE, font(CINZEL, 32), SOFT, anchor="ma")
    img.save(out)


def reel(bg, kicker, quote, foot, out, seconds=10):
    """Slow Ken Burns zoom + text fade-in + self-generated ambient drone (no copyrighted music)."""
    tmp = os.path.dirname(out)
    base = os.path.join(tmp, "_reel_bg.jpg")
    ov = os.path.join(tmp, "_reel_text.png")
    W, H = 1080, 1920
    b = top_shade(cover(bg, W, H))
    b.resize((W * 2, H * 2), Image.LANCZOS).save(base, quality=93)
    overlay_png(kicker, quote, foot, ov)
    fps, n = 30, seconds * 30
    vf = (f"[0:v]zoompan=z='1+0.12*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={fps},format=yuv420p[bgv];"
          f"[1:v]format=rgba,fade=t=in:st=0.6:d=1.2:alpha=1[txt];"
          f"[bgv][txt]overlay=0:0:format=auto,fade=t=out:st={seconds - 0.8}:d=0.8,format=yuv420p[v]")
    af = (f"anoisesrc=color=brown:amplitude=0.25:d={seconds}[n];"
          f"sine=frequency=73.4:d={seconds}[s1];sine=frequency=110:d={seconds}[s2];"
          f"[n]lowpass=f=400,volume=0.5[nn];[s1]volume=0.18[a1];[s2]volume=0.10[a2];"
          f"[nn][a1][a2]amix=inputs=3:normalize=0,tremolo=f=0.2:d=0.4,"
          f"afade=t=in:d=1.5,afade=t=out:st={seconds - 1.5}:d=1.5,volume=0.8[a]")
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-loop", "1", "-framerate", "1", "-t", "1", "-i", base,
           "-loop", "1", "-t", str(seconds), "-i", ov,
           "-filter_complex", vf + ";" + af,
           "-map", "[v]", "-map", "[a]", "-t", str(seconds),
           "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-r", str(fps), "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    for p in (base, ov):
        os.remove(p)
