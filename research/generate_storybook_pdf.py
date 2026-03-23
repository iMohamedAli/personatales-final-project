import argparse
import base64
import io
import json
import math
import os
from pathlib import Path
from typing import Optional

from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as rl_canvas

# Page geometry
PW, PH = landscape(A4)  # 841.89 × 595.28 pt  (≈ 297 × 210 mm)

HALF = PW / 2  # split point between illustration / text halves
MARGIN = 18 * mm  # inner text margin

# Colour palette (R,G,B in 0-1)
C_DEEP_PURPLE = (0.28, 0.09, 0.61)
C_MID_PURPLE = (0.43, 0.21, 0.77)
C_LIGHT_PURPLE = (0.75, 0.52, 0.99)
C_GOLD = (0.98, 0.84, 0.31)
C_DARK_GOLD = (0.78, 0.55, 0.08)
C_CREAM = (0.99, 0.97, 0.92)
C_PARCHMENT = (0.99, 0.98, 0.96)
C_INK = (0.16, 0.10, 0.27)
C_MUTED = (0.55, 0.43, 0.67)
C_WHITE = (1.00, 1.00, 1.00)

# Font sizes
FS_COVER_TITLE = 52
FS_COVER_SUB = 18
FS_COVER_BRAND = 11
FS_PAGE_NUM = 9
FS_STORY = 15  # body text
FS_LEAD = 38  # drop-cap / first letter


# Drawing helpers


def rgb(c: rl_canvas.Canvas, colour: tuple):
    c.setFillColorRGB(*colour)


def srgb(c: rl_canvas.Canvas, colour: tuple):
    c.setStrokeColorRGB(*colour)


def star(c: rl_canvas.Canvas, cx: float, cy: float, r: float):
    """Draw a filled 5-pointed star."""
    pts = []
    for i in range(10):
        angle = math.pi / 5 * i - math.pi / 2
        radius = r if i % 2 == 0 else r * 0.42
        pts.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    path = c.beginPath()
    path.moveTo(*pts[0])
    for p in pts[1:]:
        path.lineTo(*p)
    path.close()
    c.drawPath(path, fill=1, stroke=0)


def diamond(c: rl_canvas.Canvas, cx: float, cy: float, r: float):
    path = c.beginPath()
    path.moveTo(cx, cy - r)
    path.lineTo(cx + r, cy)
    path.lineTo(cx, cy + r)
    path.lineTo(cx - r, cy)
    path.close()
    c.drawPath(path, fill=1, stroke=0)


def rounded_rect(
    c: rl_canvas.Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    radius: float = 6 * mm,
    fill: bool = True,
    stroke: bool = False,
):
    path = c.beginPath()
    path.roundRect(x, y, w, h, radius)
    c.drawPath(path, fill=int(fill), stroke=int(stroke))


def load_image_bytes(src: str) -> Optional[bytes]:
    if not src:
        return None
    try:
        # base64 data-URL  (data:image/png;base64,iVBORw...)
        if src.startswith("data:"):
            header, b64 = src.split(",", 1)
            return base64.b64decode(b64)

        # Absolute local path
        p = Path(src)
        if p.is_absolute() and p.exists():
            return p.read_bytes()

        # HTTP/HTTPS url — derive local path from URL if it points to our own server
        # URL pattern: http://localhost:8000/outputs/<job>/<folder>/<file>
        if src.startswith("http://") or src.startswith("https://"):
            # Try to map to a local file first
            from urllib.parse import urlparse

            parsed = urlparse(src)
            # Strip leading slash and prepend data/ to match FastAPI StaticFiles mount
            rel = parsed.path.lstrip("/")  # e.g. "outputs/job_id/folder/file.png"
            local_candidates = [
                Path("data") / rel,  # research/data/outputs/...
                Path(rel),  #
            ]
            for candidate in local_candidates:
                if candidate.exists():
                    return candidate.read_bytes()
            # Try a short HTTP fetch
            try:
                import urllib.request

                with urllib.request.urlopen(src, timeout=4) as resp:
                    return resp.read()
            except Exception:
                pass

        # Relative path
        if p.exists():
            return p.read_bytes()

    except Exception as e:
        print(f"  warning: could not load image ({e}): {src[:80]}")
    return None


def draw_image_cover(
    c: rl_canvas.Canvas,
    img_bytes: Optional[bytes],
    x: float,
    y: float,
    w: float,
    h: float,
):
    """Draw an image scaled to cover (fill) the given rect, centred & clipped."""
    if not img_bytes:
        return
    try:
        pil = PILImage.open(io.BytesIO(img_bytes))
        iw, ih = pil.size
        scale = max(w / iw, h / ih)
        nw, nh = iw * scale, ih * scale
        ox = x + (w - nw) / 2
        oy = y + (h - nh) / 2
        buf = io.BytesIO(img_bytes)
        # clip to rect
        c.saveState()
        p = c.beginPath()
        p.rect(x, y, w, h)
        c.clipPath(p, stroke=0)
        c.drawImage(
            rl_canvas.ImageReader(buf),
            ox,
            oy,
            nw,
            nh,
            preserveAspectRatio=False,
            mask="auto",
        )
        c.restoreState()
    except Exception as e:
        print(f"Image draw failed: {e}")


def wrap_text(
    text: str, font_name: str, font_size: float, max_width: float, c: rl_canvas.Canvas
) -> list[str]:
    """Word-wrap text to fit max_width in points."""
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        test = (current + " " + word).strip()
        if c.stringWidth(test, font_name, font_size) <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_story_text(
    c: rl_canvas.Canvas,
    text: str,
    x: float,
    y: float,
    w: float,
    h: float,
    page_num: int,
    total_pages: int,
):
    """Render story text with drop-cap first letter and soft leading."""
    body_font = "Times-Roman"
    drop_font = "Times-Bold"
    body_size = FS_STORY
    line_height = body_size * 1.55

    # Drop cap
    first_char = text[0] if text else ""
    rest_text = text[1:] if len(text) > 1 else ""

    drop_size = FS_LEAD
    drop_w = c.stringWidth(first_char, drop_font, drop_size) + 4 * mm
    drop_h = drop_size * 1.1
    drop_x = x + MARGIN
    drop_y_base = y + h - MARGIN - drop_h + 6  # baseline

    c.setFont(drop_font, drop_size)
    rgb(c, C_DARK_GOLD)
    c.drawString(drop_x, drop_y_base, first_char)

    # First line alongside drop cap
    first_line_x = drop_x + drop_w
    first_line_w = w - MARGIN * 2 - drop_w
    body_x = x + MARGIN
    body_w = w - MARGIN * 2

    c.setFont(body_font, body_size)
    rgb(c, C_INK)

    first_words = rest_text.split()
    first_part = ""
    rest_part = ""
    for i, word in enumerate(first_words):
        test = (first_part + " " + word).strip()
        if c.stringWidth(test, body_font, body_size) <= first_line_w:
            first_part = test
        else:
            rest_part = " ".join(first_words[i:])
            break

    # draw first line
    draw_y = drop_y_base
    c.drawString(first_line_x, draw_y, first_part)
    draw_y -= line_height

    # continue below drop cap
    remaining = (rest_part + " " + " ".join([])).strip() if rest_part else ""
    if not remaining and not rest_part:
        # all fit on first line
        remaining = ""
    full_remaining = rest_part if rest_part else ""

    # Remaining lines
    c.setFont(body_font, body_size)
    rgb(c, C_INK)
    for line in wrap_text(full_remaining, body_font, body_size, body_w, c):
        if draw_y < y + MARGIN + body_size:
            break
        c.drawString(body_x, draw_y, line)
        draw_y -= line_height

    # Page number
    c.setFont("Helvetica", FS_PAGE_NUM)
    rgb(c, C_MUTED)
    page_label = f"{page_num}  ·  {total_pages}"
    lw = c.stringWidth(page_label, "Helvetica", FS_PAGE_NUM)
    c.drawString(x + w / 2 - lw / 2, y + 7 * mm, page_label)


# Page builders


def draw_cover(c: rl_canvas.Canvas, child_name: str, book_title: str):
    rgb(c, C_DEEP_PURPLE)
    c.rect(0, 0, PW, PH, fill=1, stroke=0)

    # Large soft blob top-right
    rgb(c, C_MID_PURPLE)
    c.ellipse(PW * 0.72, PH * 0.55, PW * 1.05, PH * 1.1, fill=1, stroke=0)

    # Smaller blob bottom-left
    rgb(c, (0.22, 0.07, 0.50))
    c.ellipse(-PW * 0.05, -PH * 0.1, PW * 0.38, PH * 0.52, fill=1, stroke=0)

    # Gold star cluster — top-left
    rgb(c, C_GOLD)
    positions = [
        (48, PH - 44, 9),
        (80, PH - 28, 5.5),
        (30, PH - 72, 5),
        (PW - 52, PH - 36, 7),
        (PW - 32, PH - 68, 4.5),
        (PW - 80, 38, 6),
        (44, 40, 5),
        (PW / 2 - 80, PH / 2 + 30, 4),
    ]
    for sx, sy, sr in positions:
        star(c, sx, sy, sr)

    # Lavender diamond accents
    rgb(c, C_LIGHT_PURPLE)
    for dx, dy, dr in [(PW * 0.12, PH * 0.42, 5), (PW * 0.9, PH * 0.25, 4)]:
        diamond(c, dx, dy, dr)

    # Frosted centre panel
    c.saveState()
    c.setFillColorRGB(1, 1, 1)
    c.setFillAlpha(0.09)
    rounded_rect(c, PW * 0.1, PH * 0.18, PW * 0.8, PH * 0.64, radius=10 * mm)
    c.restoreState()

    # "A STORY FOR" eyebrow
    c.setFont("Helvetica", 10)
    rgb(c, C_GOLD)
    label = "A  M A G I C A L  S T O R Y  F O R"
    lw = c.stringWidth(label, "Helvetica", 10)
    c.drawString(PW / 2 - lw / 2, PH * 0.72, label)

    # Child name
    c.setFont("Times-Bold", FS_COVER_TITLE)
    rgb(c, C_WHITE)
    nw = c.stringWidth(child_name, "Times-Bold", FS_COVER_TITLE)
    c.drawString(PW / 2 - nw / 2, PH * 0.56, child_name)

    # Gold rule
    srgb(c, C_GOLD)
    c.setLineWidth(1.2)
    c.line(PW / 2 - 70, PH * 0.52, PW / 2 + 70, PH * 0.52)

    # Book title
    c.setFont("Times-Italic", FS_COVER_SUB)
    rgb(c, (0.88, 0.78, 1.0))
    tw = c.stringWidth(book_title, "Times-Italic", FS_COVER_SUB)
    c.drawString(PW / 2 - tw / 2, PH * 0.44, book_title)

    # Open-book icon (geometric)
    bx, by = PW / 2 - 28, PH * 0.26
    rgb(c, (0.99, 0.97, 0.88))
    rounded_rect(c, bx - 26, by, 26, 18, 2 * mm)
    rounded_rect(c, bx, by, 26, 18, 2 * mm)
    rgb(c, (0.70, 0.55, 0.32))
    c.rect(bx - 1, by, 2, 18, fill=1, stroke=0)
    srgb(c, (0.78, 0.65, 0.44))
    c.setLineWidth(0.4)
    for li in range(3):
        ly = by + 4 + li * 4.5
        c.line(bx - 23, ly, bx - 3, ly)
        c.line(bx + 3, ly, bx + 23, ly)

    # Brand footer
    c.setFont("Helvetica", FS_COVER_BRAND)
    rgb(c, C_LIGHT_PURPLE)
    br = "PersonaTales"
    bw = c.stringWidth(br, "Helvetica", FS_COVER_BRAND)
    c.drawString(PW / 2 - bw / 2, 14, br)


def draw_back_cover(c: rl_canvas.Canvas, child_name: str):
    # Same background as cover
    rgb(c, C_DEEP_PURPLE)
    c.rect(0, 0, PW, PH, fill=1, stroke=0)
    rgb(c, C_MID_PURPLE)
    c.ellipse(-PW * 0.1, -PH * 0.1, PW * 0.45, PH * 0.55, fill=1, stroke=0)
    rgb(c, (0.22, 0.07, 0.50))
    c.ellipse(PW * 0.65, PH * 0.5, PW * 1.05, PH * 1.1, fill=1, stroke=0)

    # Large central star
    rgb(c, C_GOLD)
    star(c, PW / 2, PH / 2 + 28, 30)

    # Star row
    for offset in [-46, -23, 0, 23, 46]:
        star(c, PW / 2 + offset, PH / 2 - 24, 5)

    # "The End"
    c.setFont("Times-Bold", 38)
    rgb(c, C_GOLD)
    te = "The End"
    tw = c.stringWidth(te, "Times-Bold", 38)
    c.drawString(PW / 2 - tw / 2, PH / 2 - 12, te)

    # Sub-line
    c.setFont("Times-Italic", 14)
    rgb(c, (0.82, 0.72, 1.0))
    sub = f"A story made with love for {child_name}"
    sw = c.stringWidth(sub, "Times-Italic", 14)
    c.drawString(PW / 2 - sw / 2, PH / 2 - 34, sub)

    # Brand
    c.setFont("Helvetica", 9)
    rgb(c, C_LIGHT_PURPLE)
    br = "PersonaTales"
    bw = c.stringWidth(br, "Helvetica", 9)
    c.drawString(PW / 2 - bw / 2, 14, br)


def draw_spread(
    c: rl_canvas.Canvas,
    text: str,
    img_bytes: Optional[bytes],
    page_num: int,
    total_pages: int,
    flip: bool = False,  # flip=True puts text on left
):
    """Render one story spread: illustration + text side by side."""

    # Background
    rgb(c, C_CREAM)
    c.rect(0, 0, PW, PH, fill=1, stroke=0)

    # Soft gradient half on illustration side
    ill_x = 0 if not flip else HALF
    txt_x = HALF if not flip else 0

    # Illustration panel background (lavender)
    rgb(c, (0.94, 0.90, 1.0))
    c.rect(ill_x, 0, HALF, PH, fill=1, stroke=0)

    # Illustration
    ill_pad = 6 * mm
    draw_image_cover(
        c,
        img_bytes,
        ill_x + ill_pad,
        ill_pad,
        HALF - ill_pad * 2,
        PH - ill_pad * 2,
    )

    # Soft inner shadow on illustration edge (decorative stripe)
    # facing the text side
    shadow_x = ill_x + HALF - 3 * mm if not flip else ill_x
    rgb(c, (0.75, 0.52, 0.99))
    c.rect(shadow_x, 0, 3 * mm, PH, fill=1, stroke=0)

    # Text panel
    rgb(c, C_PARCHMENT)
    c.rect(txt_x, 0, HALF, PH, fill=1, stroke=0)

    # Decorative top corner star cluster
    rgb(c, C_GOLD)
    corner_x = txt_x + (HALF - 16 * mm) if not flip else txt_x + 16 * mm
    star(c, corner_x, PH - 14 * mm, 5)
    rgb(c, C_LIGHT_PURPLE)
    star(c, corner_x + (12 * mm if not flip else -12 * mm), PH - 18 * mm, 3)

    # Top rainbow stripe
    stripe_colours = [
        (0.75, 0.52, 0.99),
        (0.96, 0.62, 0.04),
        (0.20, 0.83, 0.60),
        (0.38, 0.65, 0.98),
    ]
    sw = HALF / len(stripe_colours)
    for si, sc in enumerate(stripe_colours):
        rgb(c, sc)
        c.rect(txt_x + si * sw, PH - 3 * mm, sw, 3 * mm, fill=1, stroke=0)

    # Story text
    draw_story_text(
        c,
        text,
        txt_x,
        0,
        HALF,
        PH,
        page_num,
        total_pages,
    )

    # Light dividing line between panels
    srgb(c, (0.75, 0.52, 0.99))
    c.setLineWidth(0.3)
    c.line(HALF, 10 * mm, HALF, PH - 10 * mm)


# Main entry point
def generate(
    child_name: str,
    book_title: str,
    pages: list[dict],  # [{text: str, image: str|None}, ...]
    output_path: str,
):
    """Generate the storybook PDF and write it to output_path."""
    c = rl_canvas.Canvas(output_path, pagesize=landscape(A4))
    c.setTitle(book_title)
    c.setAuthor("PersonaTales")
    c.setSubject(f"A personalised story for {child_name}")

    # Cover
    draw_cover(c, child_name, book_title)
    c.showPage()

    # Story spreads
    for i, page in enumerate(pages):
        img_bytes = None
        if page.get("image"):
            img_bytes = load_image_bytes(page["image"])

        draw_spread(
            c,
            text=page["text"],
            img_bytes=img_bytes,
            page_num=i + 1,
            total_pages=len(pages),
            flip=(i % 2 == 1),  # alternate layout each page
        )
        c.showPage()

    # Back cover
    draw_back_cover(c, child_name)
    c.showPage()

    c.save()
    print(f"  ✓  Saved: {output_path}  ({len(pages)} story pages)")


# CLI
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a children's storybook PDF")
    parser.add_argument("--child", required=True, help="Child's name")
    parser.add_argument("--title", default="My Magical Story", help="Book title")
    parser.add_argument(
        "--pages", required=True, help="Path to JSON file [{text, image}]"
    )
    parser.add_argument("--output", default="storybook.pdf", help="Output PDF path")
    args = parser.parse_args()

    with open(args.pages) as f:
        page_data = json.load(f)
    if isinstance(page_data, dict):  # support storyboard.json format
        page_data = page_data.get("pages", page_data)

    generate(args.child, args.title, page_data, args.output)
