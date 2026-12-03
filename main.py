"""
Sum up 3 December 2026's world news in one 1024x1024 deterministic image.
- Strictly offline (zero network imports or calls)
- Strictly deterministic (byte-identical PNG output across repeated runs)
- Minimal safe imports only: math, pathlib, sys, PIL (no os/subprocess/env access)
- Default output path: /output/entry.png (or pass output path as argv[1])
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import List, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

WIDTH = 1024
HEIGHT = 1024

# Editorial broadsheet palette (warm ivory newsprint + ink + restrained category accents)
BG_PAPER = (245, 240, 230)       # #F5F0E6
BG_CARD = (255, 253, 249)        # #FFFDF9
BG_SUBTLE = (237, 230, 216)      # #EDE6D8
INK_DARK = (20, 24, 31)          # #14181F
INK_BODY = (52, 58, 68)          # #343A44
INK_MUTED = (107, 114, 128)      # #6B7280
BORDER = (212, 202, 186)         # #D4CABA
BORDER_STRONG = (38, 43, 52)     # #262B34

ACCENT_RED = (185, 28, 28)       # #B91C1C  Middle East & Defense
ACCENT_BLUE = (29, 78, 216)      # #1D4ED8  Tech & Cyber
ACCENT_AMBER = (180, 83, 9)      # #B45309  US Policy & Trade
ACCENT_PURPLE = (109, 40, 217)   # #6D28D9  Science & AI
ACCENT_GREEN = (4, 120, 87)      # #047857  Europe & Diplomacy
ACCENT_TEAL = (14, 116, 144)     # #0E7490  Aviation & Infrastructure


SERIF_BOLD_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf",
    "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
    "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
]

SERIF_REG_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSerif.ttf",
    "/System/Library/Fonts/Supplemental/Georgia.ttf",
    "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
]

SANS_BOLD_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
]

SANS_REG_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
]


def load_font(candidates: Sequence[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in candidates:
        fp = Path(p)
        if fp.is_file():
            try:
                return ImageFont.truetype(str(fp), size=size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
    max_width: int,
    max_lines: int = 10,
) -> List[str]:
    words = text.split()
    lines: List[str] = []
    cur = ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if draw.textlength(trial, font=font) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
            if len(lines) >= max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    return lines


def draw_badge(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    label: str,
    color: Tuple[int, int, int],
    font: ImageFont.ImageFont,
) -> int:
    tw = int(math.ceil(draw.textlength(label, font=font)))
    pad_x, pad_y = 9, 4
    h = 22
    draw.rounded_rectangle([x, y, x + tw + pad_x * 2, y + h], radius=4, fill=color)
    draw.text((x + pad_x, y + pad_y - 1), label, font=font, fill=(255, 255, 255))
    return x + tw + pad_x * 2


def draw_card_frame(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    accent: Tuple[int, int, int],
) -> None:
    x0, y0, x1, y1 = box
    # Subtle drop shadow
    draw.rounded_rectangle([x0 + 3, y0 + 3, x1 + 3, y1 + 3], radius=10, fill=(224, 217, 204))
    draw.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=BG_CARD, outline=BORDER, width=2)
    # Top accent bar
    draw.rounded_rectangle([x0 + 1, y0 + 1, x1 - 1, y0 + 7], radius=3, fill=accent)
    draw.rectangle([x0 + 1, y0 + 4, x1 - 1, y0 + 7], fill=accent)


def draw_radar_art(draw: ImageDraw.ImageDraw, x0: int, y0: int, w: int, h: int) -> None:
    """Vector editorial illustration: Middle East maritime radar + $1.5T badge."""
    draw.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=8, fill=(28, 33, 43), outline=(65, 74, 90), width=1)
    cx, cy = x0 + 72, y0 + h // 2 + 4
    for r in (20, 38, 56):
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(185, 28, 28), width=1)
    draw.line([cx - 60, cy, cx + 60, cy], fill=(70, 82, 102), width=1)
    draw.line([cx, cy - 60, cx, cy + 60], fill=(70, 82, 102), width=1)
    # Radar sweep sector
    draw.pieslice([cx - 56, cy - 56, cx + 56, cy + 56], start=310, end=355, fill=(120, 26, 26))
    # Alert blips
    for bx, by in ((cx + 22, cy - 16), (cx + 36, cy - 6), (cx - 18, cy + 14)):
        draw.ellipse([bx - 4, by - 4, bx + 4, by + 4], fill=(248, 113, 113))
    # Tanker silhouette
    draw.polygon([(cx - 32, cy + 36), (cx + 22, cy + 36), (cx + 30, cy + 28), (cx - 26, cy + 28)], fill=(203, 213, 225))
    draw.rectangle([cx - 18, cy + 21, cx - 2, cy + 28], fill=(148, 163, 184))

    # Right stat column inside graphic
    f_big = load_font(SANS_BOLD_PATHS, 26)
    f_sm = load_font(SANS_BOLD_PATHS, 11)
    f_xs = load_font(SANS_REG_PATHS, 11)
    rx = x0 + 144
    draw.text((rx, y0 + 18), "$1.5T", font=f_big, fill=(254, 202, 202))
    draw.text((rx, y0 + 48), "DEFENSE PUSH", font=f_sm, fill=(226, 232, 240))
    draw.line([rx, y0 + 68, x0 + w - 14, y0 + 68], fill=(71, 85, 105), width=1)
    draw.text((rx, y0 + 76), "ENERGY HUBS", font=f_sm, fill=(248, 113, 113))
    draw.text((rx, y0 + 93), "HORMUZ ALERT", font=f_xs, fill=(203, 213, 225))


def draw_cyber_icon(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    """Shield + breach bolt icon for Canada AI cyberattack."""
    draw.rounded_rectangle([x, y, x + 56, y + 56], radius=10, fill=(239, 246, 255), outline=(191, 219, 254), width=1)
    pts = [(x + 28, y + 10), (x + 44, y + 16), (x + 42, y + 34), (x + 28, y + 46), (x + 14, y + 34), (x + 12, y + 16)]
    draw.polygon(pts, fill=ACCENT_BLUE)
    # Crack / lightning bolt
    draw.line([(x + 31, y + 16), (x + 24, y + 27), (x + 31, y + 27), (x + 25, y + 40)], fill=(255, 255, 255), width=3)


def draw_chip_icon(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    """Semiconductor chip icon for China chip export testimony."""
    draw.rounded_rectangle([x, y, x + 56, y + 56], radius=10, fill=(255, 251, 235), outline=(253, 230, 138), width=1)
    draw.rounded_rectangle([x + 16, y + 16, x + 40, y + 40], radius=4, fill=ACCENT_AMBER)
    draw.rectangle([x + 22, y + 22, x + 34, y + 34], fill=(254, 243, 199))
    for off in (21, 28, 35):
        draw.line([x + off, y + 10, x + off, y + 16], fill=ACCENT_AMBER, width=2)
        draw.line([x + off, y + 40, x + off, y + 46], fill=ACCENT_AMBER, width=2)
        draw.line([x + 10, y + off, x + 16, y + off], fill=ACCENT_AMBER, width=2)
        draw.line([x + 40, y + off, x + 46, y + off], fill=ACCENT_AMBER, width=2)


def draw_riemann_icon(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    """Critical line Re(s)=1/2 & zeta zeros motif."""
    draw.rounded_rectangle([x, y, x + 56, y + 56], radius=10, fill=(245, 243, 255), outline=(221, 214, 254), width=1)
    draw.line([x + 10, y + 44, x + 48, y + 44], fill=(148, 163, 184), width=1)
    draw.line([x + 28, y + 10, x + 28, y + 48], fill=ACCENT_PURPLE, width=2)
    pts = []
    for i in range(18):
        px = x + 12 + i * 2
        py = int(y + 28 + 10 * math.sin(i * 0.55))
        pts.append((px, py))
    draw.line(pts, fill=(124, 58, 237), width=2)
    for zy in (18, 28, 38):
        draw.ellipse([x + 25, y + zy - 3, x + 31, y + zy + 3], fill=(217, 70, 239))


def draw_eu_icon(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    """12-star ring emblem for EU Omnibus V defense & diplomacy."""
    draw.rounded_rectangle([x, y, x + 56, y + 56], radius=10, fill=(236, 253, 245), outline=(167, 243, 208), width=1)
    cx, cy, r = x + 28, y + 28, 16
    draw.ellipse([cx - 21, cy - 21, cx + 21, cy + 21], fill=ACCENT_GREEN)
    for i in range(12):
        ang = 2 * math.pi * i / 12
        sx = int(round(cx + r * math.cos(ang)))
        sy = int(round(cy + r * math.sin(ang)))
        draw.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=(253, 224, 71))


def draw_jfk_art(draw: ImageDraw.ImageDraw, x0: int, y0: int, w: int, h: int) -> None:
    """Vector editorial illustration: JFK Terminal 6 roofline + departing jet arc."""
    draw.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=8, fill=(240, 249, 255), outline=(186, 230, 253), width=1)
    # Sky arc / flight trajectory
    pts = []
    for i in range(25):
        t = i / 24.0
        px = int(x0 + 16 + t * (w - 118))
        py = int(y0 + h - 28 - (t ** 1.35) * (h - 52))
        pts.append((px, py))
    draw.line(pts, fill=ACCENT_TEAL, width=3)
    # Airplane triangle at arc tip
    tx, ty = pts[-1]
    draw.polygon([(tx + 12, ty - 5), (tx - 6, ty - 2), (tx - 2, ty + 8)], fill=ACCENT_TEAL)
    # Terminal roofline
    base_y = y0 + h - 18
    draw.line([x0 + 14, base_y, x0 + w - 14, base_y], fill=(100, 116, 139), width=2)
    draw.polygon(
        [(x0 + 20, base_y), (x0 + 36, base_y - 26), (x0 + 135, base_y - 34), (x0 + 150, base_y)],
        fill=(14, 116, 144),
    )
    for wx in range(x0 + 44, x0 + 130, 16):
        draw.rectangle([wx, base_y - 20, wx + 9, base_y - 4], fill=(224, 242, 254))
    # Stat badge
    f_big = load_font(SANS_BOLD_PATHS, 22)
    f_sm = load_font(SANS_BOLD_PATHS, 11)
    draw.text((x0 + w - 82, y0 + 24), "$4.2B", font=f_big, fill=ACCENT_TEAL)
    draw.text((x0 + w - 82, y0 + 50), "JFK T6", font=f_sm, fill=INK_DARK)
    draw.text((x0 + w - 82, y0 + 66), "PHASE 1", font=f_sm, fill=INK_MUTED)


def render_image() -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), BG_PAPER)
    draw = ImageDraw.Draw(img)

    # Subtle newsprint framing rule
    draw.rectangle([16, 16, WIDTH - 16, HEIGHT - 16], outline=BORDER_STRONG, width=2)
    draw.rectangle([22, 22, WIDTH - 22, HEIGHT - 22], outline=BORDER, width=1)

    # Fonts (tuned for Linux DejaVu metrics to guarantee generous whitespace and zero overlap)
    f_mast = load_font(SERIF_BOLD_PATHS, 42)
    f_meta = load_font(SANS_BOLD_PATHS, 13)
    f_badge = load_font(SANS_BOLD_PATHS, 11)
    f_h1 = load_font(SERIF_BOLD_PATHS, 22)
    f_h2 = load_font(SERIF_BOLD_PATHS, 18)
    f_body = load_font(SANS_REG_PATHS, 14)
    f_body_lead = load_font(SANS_REG_PATHS, 14)
    f_src = load_font(SANS_BOLD_PATHS, 11)
    f_foot = load_font(SANS_REG_PATHS, 12)

    # ---- 1. MASTHEAD (y: 26..134) ----
    # Top date strip
    draw.rectangle([34, 32, WIDTH - 34, 56], fill=INK_DARK)
    draw.text((46, 37), "THURSDAY · 3 DECEMBER 2026", font=f_meta, fill=(245, 240, 230))
    right_meta = "SIX VERIFIED GLOBAL DISPATCHES"
    rm_w = draw.textlength(right_meta, font=f_meta)
    draw.text((WIDTH - 46 - rm_w, 37), right_meta, font=f_meta, fill=(253, 224, 71))

    title = "THE WORLD IN ONE FRAME"
    tw = draw.textlength(title, font=f_mast)
    draw.text(((WIDTH - tw) / 2, 64), title, font=f_mast, fill=INK_DARK)

    # Red edition rule under masthead
    draw.line([34, 120, WIDTH - 34, 120], fill=ACCENT_RED, width=3)
    draw.line([34, 126, WIDTH - 34, 126], fill=BORDER_STRONG, width=1)

    # ---- 2. LEAD STORY CARD (y: 138..324) ----
    lead_box = (34, 138, WIDTH - 34, 324)
    draw_card_frame(draw, lead_box, ACCENT_RED)
    draw_badge(draw, 52, 154, "LEAD · MIDDLE EAST & DEFENSE", ACCENT_RED, f_badge)
    draw.text((52, 184), "US–Iran Energy Warning & $1.5T Defense Push", font=f_h1, fill=INK_DARK)
    lead_body = (
        "A senior Iranian military official warned regional energy hubs face strikes amid "
        "US–Iran tensions and Gulf tanker incidents, while President Trump urged Congress "
        "to pass a $1.5T defense budget as a government shutdown looms."
    )
    ly = 218
    for ln in wrap_text(draw, lead_body, f_body_lead, max_width=640, max_lines=3):
        draw.text((52, ly), ln, font=f_body_lead, fill=INK_BODY)
        ly += 20
    draw.text((52, 300), "Sources: Al Jazeera · Just Security", font=f_src, fill=INK_MUTED)
    draw_radar_art(draw, 714, 162, 258, 144)

    # ---- 3. FOUR-CARD GRID (2x2, y: 338..786) ----
    grid_cards = [
        {
            "box": (34, 338, 504, 554),
            "accent": ACCENT_BLUE,
            "tag": "TECH & CYBERSECURITY",
            "title": "Canada Hit by Suspected AI Cyberattack",
            "body": (
                "The Canadian government confirmed public data was compromised in a suspected "
                "AI-assisted cyberattack, forcing multiple public portals offline during containment."
            ),
            "source": "Source: AP News",
            "icon": draw_cyber_icon,
        },
        {
            "box": (520, 338, WIDTH - 34, 554),
            "accent": ACCENT_AMBER,
            "tag": "US POLICY & TRADE",
            "title": "Lutnick to Testify on China Chip Exports",
            "body": (
                "Commerce Sec. Howard Lutnick agreed to testify under oath before the Senate Banking "
                "Committee on Dec 17; the Senate also passed the Epstein files lawsuit bill."
            ),
            "source": "Sources: Al Jazeera · AP News",
            "icon": draw_chip_icon,
        },
        {
            "box": (34, 570, 504, 786),
            "accent": ACCENT_PURPLE,
            "tag": "SCIENCE & AI",
            "title": "$1M Riemann Prize Debate Over Claude AI",
            "body": (
                "Mathematicians and tech circles are debating whether a claimed proof of the "
                "Riemann hypothesis built with Anthropic’s Claude AI qualifies for the Clay $1M prize."
            ),
            "source": "Source: Global Math & Tech Press",
            "icon": draw_riemann_icon,
        },
        {
            "box": (520, 570, WIDTH - 34, 786),
            "accent": ACCENT_GREEN,
            "tag": "EUROPE & DIPLOMACY",
            "title": "EU Omnibus V Defense & Vatican Warning",
            "body": (
                "The EU’s Omnibus V defense-industry package enters force; Pope Leo XIV condemned "
                "West Bank church attacks while UN monitors flagged potential crimes in Lebanon."
            ),
            "source": "Sources: AP News · IMF",
            "icon": draw_eu_icon,
        },
    ]

    for c in grid_cards:
        x0, y0, x1, y1 = c["box"]
        draw_card_frame(draw, c["box"], c["accent"])
        draw_badge(draw, x0 + 18, y0 + 18, c["tag"], c["accent"], f_badge)
        c["icon"](draw, x1 - 74, y0 + 18)

        ty = y0 + 50
        for ln in wrap_text(draw, c["title"], f_h2, max_width=(x1 - x0) - 104, max_lines=2):
            draw.text((x0 + 18, ty), ln, font=f_h2, fill=INK_DARK)
            ty += 23

        by = max(ty + 6, y0 + 104)
        for ln in wrap_text(draw, c["body"], f_body, max_width=(x1 - x0) - 36, max_lines=3):
            draw.text((x0 + 18, by), ln, font=f_body, fill=INK_BODY)
            by += 19

        draw.text((x0 + 18, y1 - 24), c["source"], font=f_src, fill=INK_MUTED)

    # ---- 4. BOTTOM FEATURE CARD (y: 802..960) ----
    bot_box = (34, 802, WIDTH - 34, 960)
    draw_card_frame(draw, bot_box, ACCENT_TEAL)
    draw_badge(draw, 52, 816, "AVIATION & INFRASTRUCTURE · NEW YORK", ACCENT_TEAL, f_badge)
    draw.text((52, 844), "JFK Opens $4.2B Terminal 6 (Phase 1)", font=f_h1, fill=INK_DARK)
    bot_body = (
        "Phase 1 of JFK’s privately financed Terminal 6 launched flight operations—the "
        "airport’s first new terminal since 2008 and a centerpiece of its $19B overhaul."
    )
    by = 876
    for ln in wrap_text(draw, bot_body, f_body_lead, max_width=640, max_lines=2):
        draw.text((52, by), ln, font=f_body_lead, fill=INK_BODY)
        by += 20
    draw.text((52, 936), "Source: Metro Airport News", font=f_src, fill=INK_MUTED)
    draw_jfk_art(draw, 714, 822, 258, 122)

    # ---- 5. FOOTER (y: 970..998) ----
    footer_left = "3 December 2026 · Offline deterministic render via main.py · MIT License"
    footer_right = "1024×1024 PNG"
    draw.text((34, 974), footer_left, font=f_foot, fill=INK_MUTED)
    fr_w = draw.textlength(footer_right, font=f_foot)
    draw.text((WIDTH - 34 - fr_w, 974), footer_right, font=f_foot, fill=INK_MUTED)

    return img


def resolve_output_path(argv: Sequence[str]) -> Path:
    if len(argv) >= 2 and argv[0] in ("--output", "-o"):
        return Path(argv[1])
    if len(argv) >= 1 and not argv[0].startswith("-"):
        return Path(argv[0])
    return Path("/output/entry.png")


def main(argv: Sequence[str] | None = None) -> int:
    out_path = resolve_output_path(sys.argv[1:] if argv is None else argv)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = render_image()
    img.save(out_path, format="PNG", optimize=True, compress_level=9)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
