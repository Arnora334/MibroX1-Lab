"""Generator for the custom TVA Loki (Time Variance Authority) 360x360 watchface
for Mibro Watch X1 (XPAW005 / OnMicro HS6621) in confirmed *_dial.bin format.

Outputs:
- Valid Mibro X1 `tva_loki_2_dial.bin` binary (RGB565 LE palettes + 8-bit indexed pixels)
- Realistic 360x360 mockup PNG rendered by decoding the generated `.bin` directly
"""

from __future__ import annotations

import argparse
import hashlib
import math
import struct
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import parse_dial

# TVA Retro CRT Amber Color Theme
BG_DEEP = (7, 4, 1)
BG_PANEL = (18, 10, 2)
GRID_DIM = (44, 23, 4)
AMBER_DARK = (105, 54, 6)
AMBER_MID = (196, 104, 10)
AMBER_BRIGHT = (255, 153, 0)
AMBER_GLOW = (255, 196, 77)
AMBER_HOT = (255, 228, 158)


@dataclass(frozen=True)
class PackedSprite:
    width: int
    height: int
    palette_bytes: bytes  # Little-endian RGB565 words (<= 256 colors)
    pixel_bytes: bytes  # width * height 8-bit palette indices


def _load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    win_fonts = Path("C:/Windows/Fonts")
    for name in candidates:
        fp = win_fonts / name
        if fp.is_file():
            return ImageFont.truetype(str(fp), size=size)
    return ImageFont.load_default()


def quantize_rgba_to_rgb565_sprite(
    img: Image.Image, *, max_colors: int = 250, transparent_bg: bool = True
) -> PackedSprite:
    """Quantize an RGBA Pillow image into Mibro X1 RGB565 LE palette + 8-bit indices.

    For overlay sprites (`transparent_bg=True`), palette index 0 is reserved for
    transparent pixels (`0x0000`), and all opaque pixels map to indices `1..N-1`.
    """
    rgba = img.convert("RGBA")
    w, h = rgba.size

    if not transparent_bg:
        rgb = rgba.convert("RGB")
        quant = rgb.quantize(colors=min(max_colors, 255), method=Image.Quantize.MEDIANCUT)
        raw_pal = quant.getpalette() or []
        q_bytes = quant.tobytes()
        used_max = max(q_bytes) if w * h > 0 else 0
        color_count = max(1, min(used_max + 1, max_colors, 255))

        pal_words = []
        for idx in range(color_count):
            r, g, b = raw_pal[idx * 3 : idx * 3 + 3]
            pal_words.append(parse_dial.rgb888_to_rgb565_le(r, g, b))
        # Ensure index 0 is pure black if background corners are masked
        pix = bytes(min(p, color_count - 1) for p in q_bytes)
        pal_bytes = struct.pack(f"<{len(pal_words)}H", *pal_words)
        return PackedSprite(w, h, pal_bytes, pix)

    # Overlay mode: index 0 = transparent, indices 1..K = opaque quantized colors
    src_bytes = rgba.tobytes()
    alpha_mask = [src_bytes[i * 4 + 3] >= 36 for i in range(w * h)]
    if not any(alpha_mask):
        pal_bytes = struct.pack("<2H", 0x0000, 0x0000)
        return PackedSprite(w, h, pal_bytes, bytes(w * h))

    # Composite onto dark matte before RGB quantization to avoid fringe artifacts
    matte = Image.new("RGB", (w, h), BG_PANEL)
    matte.paste(rgba, mask=rgba.split()[3])
    cap = min(max_colors - 1, 254)
    quant = matte.quantize(colors=cap, method=Image.Quantize.MEDIANCUT)
    raw_pal = quant.getpalette() or []
    q_data = quant.tobytes()

    remap: dict[int, int] = {}
    pal_words: list[int] = [0x0000]  # Index 0 reserved for transparent
    out_pixels = bytearray(w * h)

    for px_i, is_opaque in enumerate(alpha_mask):
        if not is_opaque:
            out_pixels[px_i] = 0
            continue
        q_idx = q_data[px_i]
        mapped = remap.get(q_idx)
        if mapped is None:
            r, g, b = raw_pal[q_idx * 3 : q_idx * 3 + 3]
            word = parse_dial.rgb888_to_rgb565_le(r, g, b)
            if word == 0x0000:
                word = 0x0820  # Near-black non-zero word for opaque dark pixels
            pal_words.append(word)
            mapped = len(pal_words) - 1
            remap[q_idx] = mapped
        out_pixels[px_i] = mapped

    pal_bytes = struct.pack(f"<{len(pal_words)}H", *pal_words)
    return PackedSprite(w, h, pal_bytes, bytes(out_pixels))


def _draw_glow_text(
    canvas: Image.Image,
    xy: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    *,
    fill: tuple[int, int, int, int],
    glow: tuple[int, int, int, int],
    blur_radius: float = 2.2,
    anchor: str = "mm",
) -> None:
    """Draw crisp retro CRT phosphor text with a soft amber halo."""
    glow_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow_layer)
    gdraw.text(xy, text, font=font, fill=glow, anchor=anchor)
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    canvas.alpha_composite(glow_layer)

    cdraw = ImageDraw.Draw(canvas)
    cdraw.text(xy, text, font=font, fill=fill, anchor=anchor)


def render_tva_background() -> Image.Image:
    """Render the 360x360 TVA Loki Sacred Timeline CRT background."""
    bg = Image.new("RGBA", (360, 360), (0, 0, 0, 255))
    draw = ImageDraw.Draw(bg)

    # 1. Warm CRT radial phosphor vignette inside circle
    for r in range(178, 0, -2):
        t = 1.0 - (r / 178.0)
        cr = int(BG_DEEP[0] + 18 * (t**1.6))
        cg = int(BG_DEEP[1] + 9 * (t**1.6))
        cb = int(BG_DEEP[2] + 2 * (t**1.6))
        draw.ellipse((180 - r, 180 - r, 180 + r, 180 + r), fill=(cr, cg, cb, 255))

    # 2. Retro TVA CRT grid lines
    for gx in range(30, 331, 30):
        draw.line([(gx, 14), (gx, 346)], fill=(*GRID_DIM, 255), width=1)
    for gy in range(30, 331, 30):
        draw.line([(14, gy), (346, gy)], fill=(*GRID_DIM, 255), width=1)

    # 3. Sacred Timeline branching curve behind the central terminal
    sacred_pts = []
    branch_up = []
    branch_dn = []
    for x in range(22, 339, 3):
        norm = (x - 180) / 150.0
        y_main = 152 + int(6.0 * math.sin(norm * 3.4))
        sacred_pts.append((x, y_main))
        if x >= 150:
            dx = (x - 150) / 188.0
            branch_up.append((x, y_main - int(34 * (dx**1.7))))
            branch_dn.append((x, y_main + int(28 * (dx**1.8))))
    if len(branch_up) > 1:
        draw.line(branch_up, fill=(135, 45, 8, 255), width=1)
        draw.line(branch_dn, fill=(120, 40, 8, 255), width=1)
    draw.line(sacred_pts, fill=(110, 58, 8, 255), width=2)

    # 4. Subtle CRT horizontal scanlines
    for sy in range(0, 360, 3):
        draw.line([(0, sy), (359, sy)], fill=(0, 0, 0, 88), width=1)

    # 5. Top Header: TVA Badge + SACRED TIMELINE + Date frame (all inside r <= 160)
    font_tva = _load_font(["bahnschrift.ttf", "arialbd.ttf", "consolab.ttf"], 19)
    font_micro = _load_font(["consolab.ttf", "consola.ttf", "lucon.ttf"], 10)
    font_label = _load_font(["consolab.ttf", "consola.ttf", "lucon.ttf"], 11)
    font_colon = _load_font(["consolab.ttf", "arialbd.ttf"], 52)

    # TVA orange stamp box centered cleanly inside upper chord (y=26..48 -> safe x=116..244)
    draw.rounded_rectangle((116, 26, 166, 48), radius=3, fill=(*AMBER_BRIGHT, 255))
    draw.rounded_rectangle((118, 28, 164, 46), radius=2, outline=(*BG_DEEP, 255), width=1)
    draw.text((141, 37), "TVA", font=font_tva, fill=(*BG_DEEP, 255), anchor="mm")
    draw.text((174, 32), "CHRONO-OS", font=font_micro, fill=(*AMBER_GLOW, 255), anchor="lm")
    draw.text((174, 43), "TIMELINE:OK", font=font_micro, fill=(*AMBER_MID, 255), anchor="lm")

    # Date & Weekday bar (y = 55..81 -> safe x=84..276)
    draw.rounded_rectangle(
        (84, 55, 276, 81), radius=4, fill=(*BG_PANEL, 235), outline=(*AMBER_DARK, 255), width=1
    )
    draw.line([(178, 59), (178, 77)], fill=(*AMBER_MID, 255), width=1)
    # Hyphen between MM (x=188..210) and DD (x=224..246)
    draw.text((217, 68), "-", font=font_label, fill=(*AMBER_BRIGHT, 255), anchor="mm")

    # 6. Central Chronometer CRT Terminal Frame (y = 89..197 -> safe x=46..314)
    draw.rounded_rectangle(
        (46, 89, 314, 197), radius=6, fill=(14, 8, 2, 228), outline=(*AMBER_MID, 255), width=2
    )
    draw.rounded_rectangle(
        (50, 93, 310, 193), radius=4, outline=(*AMBER_DARK, 255), width=1
    )
    # Corner reticle brackets
    for cx, cy, sx, sy in ((46, 89, 1, 1), (314, 89, -1, 1), (46, 197, 1, -1), (314, 197, -1, -1)):
        draw.line([(cx, cy), (cx + sx * 12, cy)], fill=(*AMBER_GLOW, 255), width=2)
        draw.line([(cx, cy), (cx, cy + sy * 12)], fill=(*AMBER_GLOW, 255), width=2)

    draw.text((58, 101), "TEMPAD // LOCAL TIME", font=font_micro, fill=(*AMBER_MID, 255), anchor="lm")
    draw.text((302, 101), "V1.13", font=font_micro, fill=(*AMBER_DARK, 255), anchor="rm")

    # Glowing central colon ':' between HH and MM, plus small ':' and 'SEC' label for SS
    _draw_glow_text(
        bg,
        (148, 146),
        ":",
        font_colon,
        fill=(*AMBER_HOT, 255),
        glow=(*AMBER_BRIGHT, 220),
        blur_radius=2.6,
    )
    font_sec_colon = _load_font(["consolab.ttf", "arialbd.ttf"], 30)
    _draw_glow_text(
        bg,
        (247, 157),
        ":",
        font_sec_colon,
        fill=(*AMBER_GLOW, 255),
        glow=(*AMBER_BRIGHT, 180),
        blur_radius=1.8,
    )
    draw.text((277, 127), "SEC", font=font_micro, fill=(*AMBER_MID, 255), anchor="mm")

    # 7. Battery Bar Frame (y = 204..226 -> safe x=56..304)
    draw.rounded_rectangle(
        (56, 204, 304, 226), radius=4, fill=(*BG_PANEL, 240), outline=(*AMBER_DARK, 255), width=1
    )
    draw.text((64, 215), "CHARGE", font=font_micro, fill=(*AMBER_MID, 255), anchor="lm")

    # 8. Bottom 3 TVA Terminal Modules (y = 233..291 -> at y=291 dy=111, safe x=62..298!)
    boxes = [
        (60, 122, "PWR"),
        (127, 233, "STEPS"),
        (238, 300, "BPM"),
    ]
    for x0, x1, title in boxes:
        draw.rounded_rectangle(
            (x0, 233, x1, 291),
            radius=4,
            fill=(*BG_PANEL, 238),
            outline=(*AMBER_MID, 255),
            width=1,
        )
        draw.rectangle((x0 + 1, 234, x1 - 1, 248), fill=(*AMBER_DARK, 255))
        draw.text(((x0 + x1) // 2, 241), title, font=font_micro, fill=(*AMBER_HOT, 255), anchor="mm")

    # Static '%' symbol in PWR box (right of 3 battery digits)
    draw.text((113, 270), "%", font=font_micro, fill=(*AMBER_BRIGHT, 255), anchor="mm")

    # 9. Bottom Motto Footer (y = 312 -> safe x=106..254)
    draw.text(
        (180, 312),
        "FOR ALL TIME . ALWAYS",
        font=font_micro,
        fill=(*AMBER_BRIGHT, 255),
        anchor="mm",
    )

    # 10. Outer Circular Chronometer Bezel & 60 Tick Marks + Hard Circular Mask
    draw.ellipse((3, 3, 356, 356), outline=(*AMBER_MID, 255), width=2)
    draw.ellipse((9, 9, 350, 350), outline=(*AMBER_DARK, 255), width=1)
    for tick in range(60):
        ang = math.radians(tick * 6 - 90)
        is_major = tick % 5 == 0
        r_outer = 175
        r_inner = 165 if is_major else 170
        col = (*AMBER_GLOW, 255) if is_major else (*AMBER_DARK, 255)
        w_line = 2 if is_major else 1
        x_a = 180 + r_inner * math.cos(ang)
        y_a = 180 + r_inner * math.sin(ang)
        x_b = 180 + r_outer * math.cos(ang)
        y_b = 180 + r_outer * math.sin(ang)
        draw.line([(x_a, y_a), (x_b, y_b)], fill=col, width=w_line)

    # Mask outside circle (r > 178) to pure #000000 for seamless round AMOLED blending
    mask = Image.new("L", (360, 360), 0)
    ImageDraw.Draw(mask).ellipse((1, 1, 358, 358), fill=255)
    black = Image.new("RGBA", (360, 360), (0, 0, 0, 255))
    return Image.composite(bg, black, mask)


def render_digit_strip(
    cell_w: int,
    cell_h: int,
    font_size: int,
    *,
    fill: tuple[int, int, int, int],
    glow: tuple[int, int, int, int],
    blur: float = 2.0,
    ghost_8: bool = True,
) -> Image.Image:
    """Render a 10-frame vertical digit strip ('0'..'9') of size (cell_w, cell_h * 10)."""
    strip = Image.new("RGBA", (cell_w, cell_h * 10), (0, 0, 0, 0))
    font = _load_font(["consolab.ttf", "bahnschrift.ttf", "arialbd.ttf"], font_size)
    draw = ImageDraw.Draw(strip)

    for digit in range(10):
        y_top = digit * cell_h
        center = (cell_w // 2, y_top + cell_h // 2)
        if ghost_8:
            # Subtle CRT/Nixie unlit ghost '8' behind active digit
            draw.text(center, "8", font=font, fill=(52, 26, 4, 150), anchor="mm")
        _draw_glow_text(
            strip,
            center,
            str(digit),
            font,
            fill=fill,
            glow=glow,
            blur_radius=blur,
        )
    return strip


def render_weekday_strip(cell_w: int = 72, cell_h: int = 18) -> Image.Image:
    """Render a 7-frame vertical weekday strip (MON..SUN) matching confirmed order."""
    days = ["MON // 01", "TUE // 02", "WED // 03", "THU // 04", "FRI // 05", "SAT // 06", "SUN // 07"]
    strip = Image.new("RGBA", (cell_w, cell_h * 7), (0, 0, 0, 0))
    font = _load_font(["consolab.ttf", "consola.ttf", "arialbd.ttf"], 12)
    for idx, label in enumerate(days):
        center = (cell_w // 2, idx * cell_h + cell_h // 2)
        _draw_glow_text(
            strip,
            center,
            label,
            font,
            fill=(*AMBER_GLOW, 255),
            glow=(*AMBER_BRIGHT, 160),
            blur_radius=1.2,
        )
    return strip


def render_battery_11frame_bar(cell_w: int = 188, cell_h: int = 14) -> Image.Image:
    """Render an 11-frame (0%..100%) segmented TVA amber battery bar."""
    strip = Image.new("RGBA", (cell_w, cell_h * 11), (0, 0, 0, 0))
    draw = ImageDraw.Draw(strip)
    seg_count = 10
    gap = 3
    seg_w = (cell_w - (seg_count - 1) * gap) // seg_count

    for level in range(11):
        y0 = level * cell_h + 1
        y1 = (level + 1) * cell_h - 2
        for seg in range(seg_count):
            x0 = seg * (seg_w + gap)
            x1 = x0 + seg_w
            if seg < level:
                col = AMBER_HOT if seg == level - 1 else AMBER_BRIGHT
                draw.rounded_rectangle((x0, y0, x1, y1), radius=2, fill=(*col, 255))
            else:
                draw.rounded_rectangle(
                    (x0, y0, x1, y1), radius=2, fill=(36, 18, 3, 220), outline=(78, 40, 6, 255)
                )
    return strip


def render_timeline_pulse_strip(cell_w: int = 180, cell_h: int = 12, frames: int = 8) -> Image.Image:
    """Render an N-frame 'Sacred Timeline' scanning pulse strip (vertical frames)."""
    strip = Image.new("RGBA", (cell_w, cell_h * frames), (0, 0, 0, 0))
    draw = ImageDraw.Draw(strip)
    mid = cell_h // 2
    for f in range(frames):
        y0 = f * cell_h
        draw.line([(0, y0 + mid), (cell_w - 1, y0 + mid)], fill=(*AMBER_DARK, 255), width=1)
        px = int((f + 0.5) * cell_w / frames)
        for dx in range(-14, 15):
            x = px + dx
            if 0 <= x < cell_w:
                t = 1.0 - abs(dx) / 14.0
                col = tuple(int(AMBER_DARK[i] + (AMBER_HOT[i] - AMBER_DARK[i]) * t) for i in range(3))
                draw.line([(x, y0 + mid - 1), (x, y0 + mid + 1)], fill=(*col, 255))
        draw.ellipse((px - 3, y0 + mid - 3, px + 3, y0 + mid + 3), fill=(*AMBER_HOT, 255))
        # Branch nexus tick that appears behind the pulse
        bx = max(0, px - 24)
        draw.line([(bx, y0 + mid), (bx + 8, y0 + 1)], fill=(150, 50, 8, 255), width=1)
    return strip


def build_tva_dial_binary(*, animated: bool = False, anim_speed_div: int = 5) -> bytes:
    """Assemble the complete TVA Loki *_dial.bin watchface binary.

    animated=True appends ONE experimental 0xFD (loop) sprite-strip element.
    [HYPOTHESIS] untested on hardware: frame selection and tick rate are unverified.
    """
    if not 1 <= anim_speed_div <= 255:
        raise ValueError("anim_speed_div must be 1..255 (0 risks divide-by-zero in firmware)")
    bg_sprite = quantize_rgba_to_rgb565_sprite(
        render_tva_background(), max_colors=252, transparent_bg=False
    )
    big_digits = quantize_rgba_to_rgb565_sprite(
        render_digit_strip(
            40,
            68,
            56,
            fill=(*AMBER_HOT, 255),
            glow=(*AMBER_BRIGHT, 235),
            blur=2.4,
            ghost_8=True,
        ),
        max_colors=64,
        transparent_bg=True,
    )
    sec_digits = quantize_rgba_to_rgb565_sprite(
        render_digit_strip(
            22,
            42,
            34,
            fill=(*AMBER_GLOW, 255),
            glow=(*AMBER_BRIGHT, 200),
            blur=1.8,
            ghost_8=True,
        ),
        max_colors=48,
        transparent_bg=True,
    )
    date_digits = quantize_rgba_to_rgb565_sprite(
        render_digit_strip(
            11,
            18,
            15,
            fill=(*AMBER_GLOW, 255),
            glow=(*AMBER_BRIGHT, 160),
            blur=1.0,
            ghost_8=False,
        ),
        max_colors=32,
        transparent_bg=True,
    )
    stat_digits = quantize_rgba_to_rgb565_sprite(
        render_digit_strip(
            14,
            24,
            19,
            fill=(*AMBER_GLOW, 255),
            glow=(*AMBER_BRIGHT, 190),
            blur=1.4,
            ghost_8=True,
        ),
        max_colors=48,
        transparent_bg=True,
    )
    weekday_sprite = quantize_rgba_to_rgb565_sprite(
        render_weekday_strip(82, 18), max_colors=32, transparent_bg=True
    )
    batt_bar_sprite = quantize_rgba_to_rgb565_sprite(
        render_battery_11frame_bar(184, 12), max_colors=32, transparent_bg=True
    )

    # Element specifications: (type_bytes, x, y, PackedSprite)
    # Remember confirmed digit ordering: LEAST-SIGNIFICANT DIGIT (RIGHTMOST X) FIRST!
    specs: list[tuple[tuple[int, int, int, int], int, int, PackedSprite]] = [
        # 0. Background 360x360
        ((0x09, 0x01, 0x00, 0x00), 0, 0, bg_sprite),
        # 1-2. Hours HH (ones at x=98, tens at x=56 -> tight cohesive HH:MM:SS)
        ((0x00, 0x8A, 0x82, 0x00), 98, 115, big_digits),
        ((0x00, 0x8A, 0x82, 0x00), 56, 115, big_digits),
        # 3-4. Minutes MM (ones at x=200, tens at x=158)
        ((0x01, 0x8A, 0x82, 0x00), 200, 115, big_digits),
        ((0x01, 0x8A, 0x82, 0x00), 158, 115, big_digits),
        # 5-6. Seconds SS (0x1B confirmed from 1320_2_dial.bin; ones at x=278, tens at x=254)
        ((0x1B, 0x8A, 0x82, 0x00), 278, 138, sec_digits),
        ((0x1B, 0x8A, 0x82, 0x00), 254, 138, sec_digits),
        # 7-8. Weekday (CN slot + EN slot paired, both pointing to TVA weekday strip)
        ((0x06, 0x87, 0x00, 0x82), 91, 59, weekday_sprite),
        ((0x06, 0x87, 0x00, 0x82), 91, 59, weekday_sprite),
        # 9-10. Month MM (ones at x=200, tens at x=188)
        ((0x03, 0x8A, 0x82, 0x00), 200, 59, date_digits),
        ((0x03, 0x8A, 0x82, 0x00), 188, 59, date_digits),
        # 11-12. Day DD (ones at x=236, tens at x=224)
        ((0x02, 0x8A, 0x82, 0x00), 236, 59, date_digits),
        ((0x02, 0x8A, 0x82, 0x00), 224, 59, date_digits),
        # 13. 11-level Battery Progress Bar (x=108, y=209, w=184, h=12*11)
        ((0x0B, 0x8B, 0x00, 0x00), 108, 209, batt_bar_sprite),
        # 14-16. Battery % 3-digit (ones x=93, tens x=79, hundreds x=65)
        ((0x0B, 0x8A, 0x03, 0x00), 93, 257, stat_digits),
        ((0x0B, 0x8A, 0x03, 0x00), 79, 257, stat_digits),
        ((0x0B, 0x8A, 0x03, 0x00), 65, 257, stat_digits),
        # 17-21. Steps 5-digit (ones x=201 .. ten-thousands x=145)
        ((0x0E, 0x8A, 0x85, 0x00), 201, 257, stat_digits),
        ((0x0E, 0x8A, 0x85, 0x00), 187, 257, stat_digits),
        ((0x0E, 0x8A, 0x85, 0x00), 173, 257, stat_digits),
        ((0x0E, 0x8A, 0x85, 0x00), 159, 257, stat_digits),
        ((0x0E, 0x8A, 0x85, 0x00), 145, 257, stat_digits),
        # 22-24. Heart Rate BPM 3-digit (ones x=279, tens x=265, hundreds x=251)
        ((0x10, 0x8A, 0x83, 0x00), 279, 257, stat_digits),
        ((0x10, 0x8A, 0x83, 0x00), 265, 257, stat_digits),
        ((0x10, 0x8A, 0x83, 0x00), 251, 257, stat_digits),
    ]
    if animated:
        anim_frames = 8
        anim_sprite = quantize_rgba_to_rgb565_sprite(
            render_timeline_pulse_strip(180, 12, anim_frames), max_colors=32, transparent_bg=True
        )
        # 0xFD = loop mode, b1 = 0x80 | frames, b3 = tick divisor
        specs.append(((0xFD, 0x80 | anim_frames, 0x00, anim_speed_div), 90, 295, anim_sprite))

    count = len(specs)
    table_size = 4 + count * 20
    payload = bytearray()
    sprite_offsets: dict[int, tuple[int, int]] = {}
    descriptors = bytearray()

    for type_bytes, x, y, sp in specs:
        key = id(sp)
        if key not in sprite_offsets:
            off1 = table_size + len(payload)
            payload.extend(sp.palette_bytes)
            off2 = table_size + len(payload)
            payload.extend(sp.pixel_bytes)
            sprite_offsets[key] = (off1, off2)
        else:
            off1, off2 = sprite_offsets[key]

        descriptors.extend(
            struct.pack(
                "<4B4H2I",
                *type_bytes,
                x,
                y,
                sp.width,
                sp.height,
                off1,
                off2,
            )
        )

    return struct.pack("<I", count) + bytes(descriptors) + bytes(payload)


def render_realistic_watch_mockup(dial_bytes: bytes, *, anim_frame: int = 0) -> Image.Image:
    """Decode `dial_bytes` via `parse_dial` and render a realistic live watch state."""
    pkg = parse_dial.parse_dial_bytes(dial_bytes, source_name="tva_loki_2_dial.bin")
    canvas = Image.new("RGBA", (360, 360), (0, 0, 0, 255))

    # Simulated live values: 10:38:42, FRI (idx 4), 12-27, Battery 87% (bar 9), Steps 08420, BPM 076
    state_frames: dict[int, int] = {
        0: 0,   # bg
        1: 0,   # hour ones -> 1[0]:38:42
        2: 1,   # hour tens -> [1]0:38:42
        3: 8,   # min ones  -> 10:3[8]:42
        4: 3,   # min tens  -> 10:[3]8:42
        5: 2,   # sec ones  -> 10:38:4[2]
        6: 4,   # sec tens  -> 10:38:[4]2
        7: -1,  # skip CN weekday slot in mockup so only EN slot renders
        8: 4,   # weekday EN -> FRI // 05
        9: 2,   # month ones -> 1[2]
        10: 1,  # month tens -> [1]2
        11: 7,  # day ones   -> 2[7]
        12: 2,  # day tens   -> [2]7
        13: 9,  # battery bar -> 90% (9/10 segments)
        14: 7,  # batt ones  -> 8[7]%
        15: 8,  # batt tens  -> [8]7%
        16: -1, # batt hundreds hidden when <100%
        17: 0,  # steps ones -> 0842[0]
        18: 2,  # steps tens -> 084[2]0
        19: 4,  # steps hund -> 08[4]20
        20: 8,  # steps thou -> 0[8]420
        21: 0,  # steps 10k  -> [0]8420
        22: 6,  # bpm ones   -> 7[6]
        23: 7,  # bpm tens   -> [7]6
        24: -1, # bpm hundreds hidden when <100
    }

    frame_counts = {
        7: 7,
        8: 7,
        13: 11,
    }

    for el in pkg.elements:
        pick = state_frames.get(el.index, 0)
        if pick < 0:
            continue
        sprite = parse_dial.element_to_image(el, transparent_zero=True)
        if el.type_bytes[0] in (0xFC, 0xFD, 0xFE, 0xFF):
            pick = anim_frame % el.infer_frame_count()
        frames = frame_counts.get(el.index, el.infer_frame_count())
        if frames > 1:
            fh = el.height // frames
            frame = sprite.crop((0, pick * fh, el.width, (pick + 1) * fh))
        else:
            frame = sprite
        canvas.alpha_composite(frame, dest=(el.x, el.y))

    return canvas


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build custom TVA Loki 360x360 watchface binary for Mibro Watch X1."
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("data/working/tva_loki_dial"),
        help="Output directory for generated .bin and preview PNGs.",
    )
    parser.add_argument(
        "--animated",
        action="store_true",
        help="Append one experimental 0xFD loop animation element (untested on hardware).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    dial_bytes = build_tva_dial_binary(animated=args.animated)
    stem = "tva_loki_anim" if args.animated else "tva_loki"
    bin_path = args.out_dir / f"{stem}_2_dial.bin"
    bin_path.write_bytes(dial_bytes)
    digest = hashlib.sha256(dial_bytes).hexdigest()

    # Validate generated binary through independent parse_dial verifier
    pkg = parse_dial.parse_dial_file(bin_path)
    meta = parse_dial.extract_dial_to_dir(pkg, args.out_dir / "extracted_check")

    mockup = render_realistic_watch_mockup(dial_bytes)
    mockup_path = args.out_dir / f"{stem}_mockup_360x360.png"
    mockup.save(mockup_path)
    if args.animated:
        gif_frames = [render_realistic_watch_mockup(dial_bytes, anim_frame=i).convert("RGB") for i in range(8)]
        gif_path = args.out_dir / f"{stem}_preview.gif"
        gif_frames[0].save(gif_path, save_all=True, append_images=gif_frames[1:], duration=150, loop=0)
        print(f"GIF:       {gif_path} (timing illustrative only)")

    print(f"Generated: {bin_path} ({len(dial_bytes)} bytes)")
    print(f"SHA-256:   {digest}")
    print(f"Elements:  {len(pkg.elements)} | roundtrip_bit_exact={meta['roundtrip_bit_exact']}")
    print(f"Mockup:    {mockup_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
