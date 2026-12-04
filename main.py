#!/usr/bin/env python3
"""
Offline deterministic infographic generator for 3 December 2026 world news.

Guarantees:
- Strictly offline: zero network imports, HTTP calls, or external asset fetches.
- Strictly deterministic: no randomness, no current timestamps, and an empty
  ``PngInfo`` block so consecutive runs emit byte-identical 1024x1024 PNG files.
- Strict output budget: validates 1024x1024 RGB dimensions and < 1 MiB file size.
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

CANVAS_WIDTH = 1024
CANVAS_HEIGHT = 1024
DEFAULT_OUTPUT_PATH = Path("/output/entry.png")
MAX_PNG_BYTES = 1024 * 1024

# Editorial broadsheet color palette
PAPER_BG = (246, 242, 234)
CARD_BG = (255, 254, 251)
HEADER_NAVY = (18, 27, 44)
TEXT_PRIMARY = (21, 26, 35)
TEXT_SECONDARY = (55, 65, 81)
TEXT_MUTED = (100, 110, 125)
RULE_LIGHT = (214, 206, 192)
SHADOW_TONE = (226, 220, 209)
GOLD_ACCENT = (234, 179, 8)

COLOR_CRIMSON = (180, 32, 37)
COLOR_COBALT = (29, 78, 216)
COLOR_OCHRE = (180, 83, 9)
COLOR_VIOLET = (109, 40, 217)
COLOR_EMERALD = (5, 122, 85)
COLOR_CYAN = (14, 116, 144)

SERIF_BOLD_CANDIDATES = (
    "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
    "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
)

SANS_BOLD_CANDIDATES = (
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
)

SANS_REGULAR_CANDIDATES = (
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
)


@dataclass(frozen=True)
class NewsDispatch:
    category: str
    headline: str
    summary: str
    sources: str
    accent: tuple[int, int, int]
    key_metric: str


LEAD_DISPATCH = NewsDispatch(
    category="LEAD · MIDDLE EAST & DEFENSE",
    headline="Iran Energy Hub Warning & $1.5T Defense Push",
    summary=(
        "A senior Iranian military official warned regional energy hubs face strikes amid "
        "US-Iran tensions and Gulf tanker incidents, while President Trump pressed Congress "
        "to approve a $1.5T defense budget as a federal shutdown looms."
    ),
    sources="Al Jazeera · Just Security",
    accent=COLOR_CRIMSON,
    key_metric="$1.5T",
)

GRID_DISPATCHES: tuple[NewsDispatch, ...] = (
    NewsDispatch(
        category="TECH & CYBERSECURITY",
        headline="Canada Confirms Suspected AI Cyberattack",
        summary=(
            "Canadian officials confirmed public data was compromised in a suspected "
            "AI-assisted intrusion, forcing multiple government portals offline during containment."
        ),
        sources="AP News",
        accent=COLOR_COBALT,
        key_metric="OFFLINE",
    ),
    NewsDispatch(
        category="US POLICY & TRADE",
        headline="Lutnick to Testify on China Chip Exports",
        summary=(
            "Commerce Sec. Howard Lutnick agreed to testify under oath before the Senate Banking "
            "Committee on Dec 17; the Senate also passed the Epstein files lawsuit bill."
        ),
        sources="Al Jazeera · AP News",
        accent=COLOR_OCHRE,
        key_metric="DEC 17",
    ),
    NewsDispatch(
        category="SCIENCE & AI",
        headline="$1M Riemann Prize Debate Over Claude AI",
        summary=(
            "Mathematicians and AI researchers are debating whether a claimed proof of the "
            "Riemann hypothesis built with Anthropic's Claude AI qualifies for the Clay $1M prize."
        ),
        sources="Global Math & Tech Press",
        accent=COLOR_VIOLET,
        key_metric="$1M",
    ),
    NewsDispatch(
        category="EUROPE & DIPLOMACY",
        headline="EU Omnibus V Defense & Vatican Warning",
        summary=(
            "The EU's Omnibus V defense-industry package enters force; Pope Leo XIV condemned "
            "West Bank church attacks while UN monitors flagged potential crimes in Lebanon."
        ),
        sources="AP News · IMF",
        accent=COLOR_EMERALD,
        key_metric="OMNIBUS V",
    ),
)

BOTTOM_DISPATCH = NewsDispatch(
    category="AVIATION & INFRASTRUCTURE · NEW YORK",
    headline="JFK Opens $4.2B Terminal 6 (Phase 1)",
    summary=(
        "Phase 1 of New York JFK's Terminal 6 officially launched flight operations—the "
        "airport's first new terminal since 2008 and a centerpiece of its $19B overhaul."
    ),
    sources="Metro Airport News",
    accent=COLOR_CYAN,
    key_metric="$4.2B · PHASE 1",
)


def pick_font(candidates: Sequence[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Return the first available TrueType font or deterministic Pillow default."""
    for candidate in candidates:
        path = Path(candidate)
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size=size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def wrap_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
    max_width: int,
    max_lines: int,
) -> list[str]:
    """Deterministically wrap prose to fit within max_width."""
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
            if len(lines) >= max_lines:
                break
    if current and len(lines) < max_lines:
        lines.append(current)
    return lines


def draw_pill_tag(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    label: str,
    color: tuple[int, int, int],
    font: ImageFont.ImageFont,
) -> int:
    text_w = int(math.ceil(draw.textlength(label, font=font)))
    pad_x = 10
    height = 22
    draw.rounded_rectangle([x, y, x + text_w + pad_x * 2, y + height], radius=4, fill=color)
    draw.text((x + pad_x, y + 4), label, font=font, fill=(255, 255, 255))
    return x + text_w + pad_x * 2


def draw_metric_chip(
    draw: ImageDraw.ImageDraw,
    right_x: int,
    y: int,
    label: str,
    accent: tuple[int, int, int],
    font: ImageFont.ImageFont,
) -> None:
    """Draw a subtle right-aligned key-metric chip on the card footer line."""
    tw = int(math.ceil(draw.textlength(label, font=font)))
    pad_x = 8
    chip_w = tw + pad_x * 2
    x0 = right_x - chip_w
    draw.rounded_rectangle(
        [x0, y - 3, right_x, y + 15],
        radius=4,
        fill=(244, 241, 235),
        outline=accent,
        width=1,
    )
    draw.text((x0 + pad_x, y), label, font=font, fill=accent)


def draw_panel(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    accent: tuple[int, int, int],
) -> None:
    x0, y0, x1, y1 = box
    draw.rounded_rectangle([x0 + 3, y0 + 4, x1 + 3, y1 + 4], radius=10, fill=SHADOW_TONE)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=CARD_BG, outline=RULE_LIGHT, width=2)
    draw.rounded_rectangle([x0 + 2, y0 + 2, x0 + 8, y1 - 2], radius=3, fill=accent)


def draw_lead_graphic(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int) -> None:
    """Maritime radar + budget callout graphic for the lead story."""
    draw.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=HEADER_NAVY, outline=(52, 65, 88), width=1)
    cx, cy = x + 68, y + h // 2
    for radius in (18, 34, 50):
        draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], outline=COLOR_CRIMSON, width=1)
    draw.line([cx - 54, cy, cx + 54, cy], fill=(66, 80, 104), width=1)
    draw.line([cx, cy - 54, cx, cy + 54], fill=(66, 80, 104), width=1)
    draw.pieslice([cx - 50, cy - 50, cx + 50, cy + 50], start=300, end=352, fill=(135, 30, 35))
    for bx, by in ((cx + 18, cy - 18), (cx + 31, cy - 5), (cx - 16, cy + 16)):
        draw.ellipse([bx - 4, by - 4, bx + 4, by + 4], fill=(252, 165, 165))
    # Tanker hull silhouette
    draw.polygon([(cx - 28, cy + 32), (cx + 24, cy + 32), (cx + 30, cy + 25), (cx - 22, cy + 25)], fill=(203, 213, 225))
    draw.rectangle([cx - 14, cy + 18, cx + 2, cy + 25], fill=(148, 163, 184))

    f_num = pick_font(SANS_BOLD_CANDIDATES, 26)
    f_lbl = pick_font(SANS_BOLD_CANDIDATES, 11)
    f_sub = pick_font(SANS_REGULAR_CANDIDATES, 11)
    tx = x + 136
    draw.text((tx, y + 18), "$1.5T", font=f_num, fill=(254, 202, 202))
    draw.text((tx, y + 48), "DEFENSE BUDGET", font=f_lbl, fill=(226, 232, 240))
    draw.line([tx, y + 69, x + w - 14, y + 69], fill=(71, 85, 105), width=1)
    draw.text((tx, y + 78), "ENERGY HUBS", font=f_lbl, fill=(248, 113, 113))
    draw.text((tx, y + 95), "GULF TENSIONS", font=f_sub, fill=(203, 213, 225))


def draw_cyber_badge(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    draw.rounded_rectangle([x, y, x + 54, y + 54], radius=10, fill=(239, 246, 255), outline=(191, 219, 254), width=1)
    shield = [(x + 27, y + 9), (x + 42, y + 15), (x + 40, y + 32), (x + 27, y + 44), (x + 14, y + 32), (x + 12, y + 15)]
    draw.polygon(shield, fill=COLOR_COBALT)
    draw.line([(x + 30, y + 16), (x + 23, y + 26), (x + 29, y + 26), (x + 24, y + 38)], fill=(255, 255, 255), width=3)


def draw_chip_badge(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    draw.rounded_rectangle([x, y, x + 54, y + 54], radius=10, fill=(255, 251, 235), outline=(253, 230, 138), width=1)
    draw.rounded_rectangle([x + 15, y + 15, x + 39, y + 39], radius=4, fill=COLOR_OCHRE)
    draw.rectangle([x + 21, y + 21, x + 33, y + 33], fill=(254, 243, 199))
    for pin in (20, 27, 34):
        draw.line([x + pin, y + 9, x + pin, y + 15], fill=COLOR_OCHRE, width=2)
        draw.line([x + pin, y + 39, x + pin, y + 45], fill=COLOR_OCHRE, width=2)
        draw.line([x + 9, y + pin, x + 15, y + pin], fill=COLOR_OCHRE, width=2)
        draw.line([x + 39, y + pin, x + 45, y + pin], fill=COLOR_OCHRE, width=2)


def draw_zeta_badge(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    draw.rounded_rectangle([x, y, x + 54, y + 54], radius=10, fill=(245, 243, 255), outline=(221, 214, 254), width=1)
    draw.line([x + 10, y + 42, x + 44, y + 42], fill=(148, 163, 184), width=1)
    draw.line([x + 27, y + 10, x + 27, y + 45], fill=COLOR_VIOLET, width=2)
    wave = [(x + 11 + i * 2, int(y + 27 + 9 * math.sin(i * 0.58))) for i in range(17)]
    draw.line(wave, fill=(124, 58, 237), width=2)
    for zy in (17, 27, 37):
        draw.ellipse([x + 24, y + zy - 3, x + 30, y + zy + 3], fill=(217, 70, 239))


def draw_diplomacy_badge(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    draw.rounded_rectangle([x, y, x + 54, y + 54], radius=10, fill=(236, 253, 245), outline=(167, 243, 208), width=1)
    cx, cy, r = x + 27, y + 27, 15
    draw.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=COLOR_EMERALD)
    for i in range(12):
        angle = 2.0 * math.pi * i / 12.0
        sx = int(round(cx + r * math.cos(angle)))
        sy = int(round(cy + r * math.sin(angle)))
        draw.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=(253, 224, 71))


def draw_airport_graphic(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int) -> None:
    """Flight trajectory + Terminal 6 canopy + $4.2B callout."""
    draw.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=(240, 249, 255), outline=(186, 230, 253), width=1)
    arc_points = []
    for i in range(25):
        t = i / 24.0
        px = int(x + 16 + t * (w - 122))
        py = int(y + h - 24 - (t ** 1.35) * (h - 48))
        arc_points.append((px, py))
    draw.line(arc_points, fill=COLOR_CYAN, width=3)
    tip_x, tip_y = arc_points[-1]
    draw.polygon([(tip_x + 11, tip_y - 4), (tip_x - 6, tip_y - 2), (tip_x - 2, tip_y + 8)], fill=COLOR_CYAN)

    ground_y = y + h - 16
    draw.line([x + 14, ground_y, x + w - 14, ground_y], fill=(100, 116, 139), width=2)
    draw.polygon(
        [(x + 20, ground_y), (x + 34, ground_y - 24), (x + 128, ground_y - 31), (x + 142, ground_y)],
        fill=COLOR_CYAN,
    )
    for wx in range(x + 42, x + 124, 15):
        draw.rectangle([wx, ground_y - 18, wx + 8, ground_y - 4], fill=(224, 242, 254))

    f_num = pick_font(SANS_BOLD_CANDIDATES, 22)
    f_lbl = pick_font(SANS_BOLD_CANDIDATES, 11)
    draw.text((x + w - 84, y + 22), "$4.2B", font=f_num, fill=COLOR_CYAN)
    draw.text((x + w - 84, y + 49), "JFK T6", font=f_lbl, fill=TEXT_PRIMARY)
    draw.text((x + w - 84, y + 66), "PHASE 1", font=f_lbl, fill=TEXT_MUTED)


def render_infographic() -> Image.Image:
    """Render the complete 1024x1024 broadsheet infographic."""
    img = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), PAPER_BG)
    draw = ImageDraw.Draw(img)

    # Outer frame border
    draw.rectangle([14, 14, CANVAS_WIDTH - 14, CANVAS_HEIGHT - 14], outline=HEADER_NAVY, width=2)
    draw.rectangle([20, 20, CANVAS_WIDTH - 20, CANVAS_HEIGHT - 20], outline=RULE_LIGHT, width=1)

    f_mast = pick_font(SERIF_BOLD_CANDIDATES, 40)
    f_sub = pick_font(SANS_BOLD_CANDIDATES, 12)
    f_badge = pick_font(SANS_BOLD_CANDIDATES, 10)
    f_h1 = pick_font(SERIF_BOLD_CANDIDATES, 22)
    f_h2 = pick_font(SERIF_BOLD_CANDIDATES, 18)
    f_body = pick_font(SANS_REGULAR_CANDIDATES, 14)
    f_src = pick_font(SANS_BOLD_CANDIDATES, 11)
    f_foot = pick_font(SANS_REGULAR_CANDIDATES, 12)

    # 1. Masthead banner
    draw.rounded_rectangle([32, 30, CANVAS_WIDTH - 32, 122], radius=8, fill=HEADER_NAVY)
    draw.text((48, 40), "THURSDAY · 3 DECEMBER 2026", font=f_sub, fill=GOLD_ACCENT)
    edition_label = "WORLD BRIEFING · 6 VERIFIED DISPATCHES"
    el_w = draw.textlength(edition_label, font=f_sub)
    draw.text((CANVAS_WIDTH - 48 - el_w, 40), edition_label, font=f_sub, fill=(203, 213, 225))
    draw.line([48, 60, CANVAS_WIDTH - 48, 60], fill=(51, 65, 85), width=1)

    title = "THE WORLD IN ONE FRAME"
    title_w = draw.textlength(title, font=f_mast)
    draw.text(((CANVAS_WIDTH - title_w) / 2, 67), title, font=f_mast, fill=(255, 255, 255))
    draw.line([32, 128, CANVAS_WIDTH - 32, 128], fill=COLOR_CRIMSON, width=2)

    # 2. Lead story card
    lead_box = (32, 138, CANVAS_WIDTH - 32, 326)
    draw_panel(draw, lead_box, LEAD_DISPATCH.accent)
    draw_pill_tag(draw, 54, 154, LEAD_DISPATCH.category, LEAD_DISPATCH.accent, f_badge)
    draw.text((54, 184), LEAD_DISPATCH.headline, font=f_h1, fill=TEXT_PRIMARY)

    ly = 218
    for line in wrap_lines(draw, LEAD_DISPATCH.summary, f_body, max_width=626, max_lines=3):
        draw.text((54, ly), line, font=f_body, fill=TEXT_SECONDARY)
        ly += 20
    draw.text((54, 300), f"Sources: {LEAD_DISPATCH.sources}", font=f_src, fill=TEXT_MUTED)
    draw_lead_graphic(draw, 706, 160, 266, 144)

    # 3. 2x2 grid of global dispatches
    grid_boxes = (
        (32, 340, 504, 556),
        (520, 340, CANVAS_WIDTH - 32, 556),
        (32, 570, 504, 786),
        (520, 570, CANVAS_WIDTH - 32, 786),
    )
    icon_painters: tuple[Callable[[ImageDraw.ImageDraw, int, int], None], ...] = (
        draw_cyber_badge,
        draw_chip_badge,
        draw_zeta_badge,
        draw_diplomacy_badge,
    )

    for item, box, painter in zip(GRID_DISPATCHES, grid_boxes, icon_painters):
        x0, y0, x1, y1 = box
        draw_panel(draw, box, item.accent)
        draw_pill_tag(draw, x0 + 20, y0 + 18, item.category, item.accent, f_badge)
        painter(draw, x1 - 72, y0 + 18)

        ty = y0 + 50
        for line in wrap_lines(draw, item.headline, f_h2, max_width=(x1 - x0) - 108, max_lines=2):
            draw.text((x0 + 20, ty), line, font=f_h2, fill=TEXT_PRIMARY)
            ty += 23

        by = max(ty + 6, y0 + 104)
        for line in wrap_lines(draw, item.summary, f_body, max_width=(x1 - x0) - 40, max_lines=3):
            draw.text((x0 + 20, by), line, font=f_body, fill=TEXT_SECONDARY)
            by += 19

        source_prefix = "Sources" if "·" in item.sources else "Source"
        draw.line([x0 + 20, y1 - 32, x1 - 18, y1 - 32], fill=(235, 230, 220), width=1)
        draw.text((x0 + 20, y1 - 24), f"{source_prefix}: {item.sources}", font=f_src, fill=TEXT_MUTED)
        draw_metric_chip(draw, x1 - 18, y1 - 25, item.key_metric, item.accent, f_badge)

    # 4. Bottom feature card
    bot_box = (32, 800, CANVAS_WIDTH - 32, 958)
    draw_panel(draw, bot_box, BOTTOM_DISPATCH.accent)
    draw_pill_tag(draw, 54, 814, BOTTOM_DISPATCH.category, BOTTOM_DISPATCH.accent, f_badge)
    draw.text((54, 842), BOTTOM_DISPATCH.headline, font=f_h1, fill=TEXT_PRIMARY)
    by = 874
    for line in wrap_lines(draw, BOTTOM_DISPATCH.summary, f_body, max_width=626, max_lines=2):
        draw.text((54, by), line, font=f_body, fill=TEXT_SECONDARY)
        by += 20
    draw.text((54, 932), f"Source: {BOTTOM_DISPATCH.sources}", font=f_src, fill=TEXT_MUTED)
    draw_airport_graphic(draw, 706, 818, 266, 122)

    # 5. Footer
    footer_left = "3 December 2026 · Offline deterministic Python/Pillow infographic · MIT License"
    footer_right = "1024 × 1024 PNG"
    draw.text((32, 974), footer_left, font=f_foot, fill=TEXT_MUTED)
    fr_w = draw.textlength(footer_right, font=f_foot)
    draw.text((CANVAS_WIDTH - 32 - fr_w, 974), footer_right, font=f_foot, fill=TEXT_MUTED)

    return img


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate deterministic 3 Dec 2026 news infographic.")
    parser.add_argument(
        "positional_output",
        nargs="?",
        type=Path,
        default=None,
        help="Optional positional destination PNG path.",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=None,
        help="Destination PNG file path (default: /output/entry.png).",
    )
    return parser.parse_args(argv)


def write_deterministic_png(image: Image.Image, out_path: Path) -> int:
    """
    Write ``image`` as a deterministic PNG with empty metadata chunks and verify
    the 1024x1024 resolution and < 1 MiB file size constraints.
    """
    if image.size != (CANVAS_WIDTH, CANVAS_HEIGHT):
        raise RuntimeError(f"Unexpected dimensions: {image.size}")
    if image.mode != "RGB":
        raise RuntimeError(f"Unexpected image mode: {image.mode}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    clean_info = PngImagePlugin.PngInfo()
    image.save(
        out_path,
        format="PNG",
        pnginfo=clean_info,
        optimize=True,
        compress_level=9,
    )
    byte_size = out_path.stat().st_size
    if byte_size >= MAX_PNG_BYTES:
        raise RuntimeError(f"PNG exceeds 1 MiB limit: {byte_size} bytes")
    return byte_size


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint supporting --output / -o or positional path (default /output/entry.png)."""
    args = parse_args(argv)
    out_path: Path = args.output or args.positional_output or DEFAULT_OUTPUT_PATH
    image = render_infographic()
    write_deterministic_png(image, out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
