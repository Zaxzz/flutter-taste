#!/usr/bin/env python3
"""Compose assets/before-after.png + .gif from the real Flutter
screenshots in examples/<name>/{before,after}.png.

Regenerate the screenshots first (see
examples/flutter_app/test/generate_screenshots_test.dart), then:

    python3 tools/make_before_after.py

Requires Pillow (pip install "pillow>=10,<12") — only for asset generation,
not for using the skills.
"""
import os
import sys

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow required: pip install "pillow>=10,<12"")

ROOT = os.path.join(os.path.dirname(__file__), "..")
EXAMPLES = [
    ("Warung POS", "kasir-umkm", 41, 92),
    ("Student finance", "finance-student", 47, 90),
    ("Laundry tracking", "laundry", 52, 91),
]
BG = (250, 250, 249)
INK = (28, 25, 23)
MUTED = (103, 102, 100)
TEAL = (15, 118, 110)
RED = (185, 28, 28)

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
]
FONT_REG_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
]


def font(size, bold=True):
    for path in FONT_CANDIDATES if bold else FONT_REG_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def phone(path, height):
    """Screenshot inside a rounded phone frame with a status bar."""
    shot = Image.open(path).convert("RGB")
    width = int(height * shot.width / shot.height)
    shot = shot.resize((width, height), Image.LANCZOS)
    # Status-bar strip above the screenshot, tinted like its top edge
    # so app bars continue into it instead of being covered.
    strip = 44
    frame = Image.new("RGB", (width + 12, height + strip + 12), BG)
    ImageDraw.Draw(frame).rounded_rectangle(
        [3, 3, width + 8, height + strip + 8], radius=40,
        fill=shot.getpixel((4, 4)))
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, width - 1, height - 1], radius=36, fill=255)
    frame.paste(shot, (6, strip + 6), mask)
    draw = ImageDraw.Draw(frame)
    draw.rounded_rectangle(
        [3, 3, width + 8, height + strip + 8], radius=40,
        outline=INK, width=4)
    dark_top = sum(shot.getpixel((4, 4))) < 380
    fg = (255, 255, 255) if dark_top else INK
    draw.text((26, 14), "09.41", font=font(17), fill=fg)
    draw.rounded_rectangle(
        [width // 2 - 42, 12, width // 2 + 42, 34], radius=11, fill=(0, 0, 0))
    for i in range(4):
        x = width - 78 + i * 7
        draw.rectangle([x, 30 - i * 4, x + 4, 30], fill=fg)
    draw.rounded_rectangle(
        [width - 44, 16, width - 18, 30], radius=4, outline=fg, width=2)
    draw.rectangle([width - 41, 19, width - 26, 27], fill=fg)
    return frame


def badge(draw, x, y, text, color):
    f = font(24)
    w = draw.textlength(text, font=f) + 36
    draw.rounded_rectangle([x, y, x + w, y + 44], radius=22, fill=color)
    draw.text((x + 18, y + 8), text, font=f, fill=(255, 255, 255))
    return w


def composite():
    width, height = 1920, 1060
    canvas = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((56, 44), "Flutter Taste — before / after",
              font=font(52), fill=INK)
    draw.text(
        (56, 116),
        "Same screens, same data, real Flutter renders. Left: generic "
        "AI output. Right: with Flutter Taste skills. Scores from ui-audit.",
        font=font(25, bold=False), fill=MUTED)
    phone_h = 600
    group_w = (width - 112) // 3
    for gi, (title, slug, before_score, after_score) in enumerate(EXAMPLES):
        gx = 56 + gi * group_w
        draw.text((gx, 176), title, font=font(34), fill=INK)
        before = phone(
            os.path.join(ROOT, "examples", slug, "before.png"), phone_h)
        after = phone(
            os.path.join(ROOT, "examples", slug, "after.png"), phone_h)
        y = 232
        canvas.paste(before, (gx, y))
        canvas.paste(after, (gx + before.width + 34, y))
        draw.text((gx + before.width + 6, y + phone_h // 2 - 16), "›",
                  font=font(40), fill=MUTED)
        badge(draw, gx, y + phone_h + 84, f"BEFORE {before_score}", RED)
        badge(draw, gx + before.width + 34, y + phone_h + 84,
              f"AFTER {after_score}", TEAL)
    out = os.path.join(ROOT, "assets", "before-after.png")
    canvas.save(out, optimize=True)
    print("wrote", out)


def gif():
    width, height = 1000, 660
    frames = []
    for title, slug, before_score, after_score in EXAMPLES:
        shots = []
        for kind, score, color in (
                ("before", before_score, RED), ("after", after_score, TEAL)):
            canvas = Image.new("RGB", (width, height), BG)
            draw = ImageDraw.Draw(canvas)
            draw.text((48, 36), title, font=font(40), fill=INK)
            img = phone(os.path.join(ROOT, "examples", slug, f"{kind}.png"),
                        470)
            canvas.paste(img, (width // 2 - img.width // 2, 104))
            label = f"{kind.upper()} {score}"
            f = font(26)
            w = draw.textlength(label, font=f) + 36
            badge(draw, int(width - 48 - w), 36, label, color)
            shots.append(canvas)
        frames.append((shots[0], 1100))
        for step in range(1, 6):
            frames.append(
                (Image.blend(shots[0], shots[1], step / 6), 70))
        frames.append((shots[1], 1400))
    out = os.path.join(ROOT, "assets", "before-after.gif")
    frames[0][0].save(
        out, save_all=True,
        append_images=[f for f, _ in frames[1:]],
        duration=[d for _, d in frames], loop=0, optimize=True)
    print("wrote", out)


if __name__ == "__main__":
    composite()
    gif()
