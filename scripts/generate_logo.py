#!/usr/bin/env python3
"""Generates ATX-OS ZERO-DAY PROTOCOL logo in SVG, multi-size PNG, and Windows ICO."""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "logo"

SVG_CONTENT = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#070a0f"/>
      <stop offset="100%" stop-color="#0d1624"/>
    </linearGradient>
    <linearGradient id="neon" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#00f59b"/>
      <stop offset="100%" stop-color="#00d2ff"/>
    </linearGradient>
  </defs>
  <rect width="512" height="512" rx="92" fill="url(#bg)"/>
  <path d="M256 58 L412 118 L412 252 C412 350 342 420 256 454 C170 420 100 350 100 252 L100 118 Z"
        fill="#0b121e" stroke="url(#neon)" stroke-width="18" stroke-linejoin="round"/>
  <path d="M180 202 L248 256 L180 310" fill="none" stroke="#00f59b" stroke-width="28" stroke-linecap="round" stroke-linejoin="round"/>
  <line x1="272" y1="310" x2="342" y2="310" stroke="#00d2ff" stroke-width="28" stroke-linecap="round"/>
</svg>
"""


def generate_logos() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "zero_day_logo.svg").write_text(SVG_CONTENT, encoding="utf-8")

    # Render crisp 512x512 raster with subtle neon glow
    size = 512
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Rounded dark background
    draw.rounded_rectangle([8, 8, size - 8, size - 8], radius=92, fill=(7, 10, 15, 255), outline=(28, 44, 66, 255), width=4)

    # Subtle cyber grid
    for g in range(64, size - 32, 48):
        draw.line([(g, 24), (g, size - 24)], fill=(18, 30, 46, 110), width=1)
        draw.line([(24, g), (size - 24, g)], fill=(18, 30, 46, 110), width=1)

    shield = [
        (256, 62), (408, 120), (408, 252), (376, 336), (318, 404),
        (256, 448), (194, 404), (136, 336), (104, 252), (104, 120),
    ]

    # Glow layer
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.polygon(shield, outline=(0, 210, 255, 220), width=22)
    gd.line([(178, 202), (246, 256), (178, 310)], fill=(0, 245, 155, 230), width=30, joint="curve")
    gd.line([(270, 310), (344, 310)], fill=(0, 210, 255, 230), width=30)
    glow = glow.filter(ImageFilter.GaussianBlur(14))
    img = Image.alpha_composite(img, glow)

    # Crisp foreground layer
    draw = ImageDraw.Draw(img)
    draw.polygon(shield, fill=(11, 18, 30, 245), outline=(0, 210, 255, 255), width=14)
    draw.line([(178, 202), (246, 256), (178, 310)], fill=(0, 245, 155, 255), width=26, joint="curve")
    draw.line([(270, 310), (344, 310)], fill=(0, 210, 255, 255), width=26)

    for px in (512, 256, 128, 64):
        resized = img if px == 512 else img.resize((px, px), Image.Resampling.LANCZOS)
        resized.save(OUT_DIR / f"zero_day_logo_{px}.png")

    img.save(OUT_DIR / "zero_day_logo.ico", format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])
    try:
        img.save(OUT_DIR / "zero_day_logo.icns", format="ICNS")
    except Exception:
        pass
    print(f"✓ Logos generated in {OUT_DIR}")


if __name__ == "__main__":
    generate_logos()
