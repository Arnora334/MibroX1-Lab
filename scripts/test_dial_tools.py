"""Unit tests for Mibro X1 *_dial.bin parser, RGB565 conversion, and bit-exact repack."""

from __future__ import annotations

import hashlib
import struct
from pathlib import Path

import pytest

import parse_dial
import build_tva_dial


def _build_synthetic_dial() -> bytes:
    # 2 elements: 360x360 background (2 colors) + 4x4 static icon (3 colors)
    count = 2
    table_size = 4 + count * 20

    pal0 = struct.pack("<2H", 0x0000, parse_dial.rgb888_to_rgb565_le(255, 140, 0))
    pix0 = bytes([1] * (360 * 360))
    off1_0 = table_size
    off2_0 = off1_0 + len(pal0)

    pal1 = struct.pack("<3H", 0x0000, 0xFFFF, 0x4208)
    pix1 = bytes([0, 1, 1, 0, 1, 2, 2, 1, 1, 2, 2, 1, 0, 1, 1, 0])
    off1_1 = off2_0 + len(pix0)
    off2_1 = off1_1 + len(pal1)

    header = struct.pack("<I", count)
    desc0 = struct.pack("<4B4H2I", 0x09, 0x01, 0x00, 0x00, 0, 0, 360, 360, off1_0, off2_0)
    desc1 = struct.pack("<4B4H2I", 0x09, 0x01, 0x00, 0x00, 10, 20, 4, 4, off1_1, off2_1)
    return header + desc0 + desc1 + pal0 + pix0 + pal1 + pix1


def test_rgb565_roundtrip_extremes() -> None:
    assert parse_dial.rgb565_le_to_rgb888(0x0000) == (0, 0, 0)
    assert parse_dial.rgb565_le_to_rgb888(0xFFFF) == (255, 255, 255)
    w = parse_dial.rgb888_to_rgb565_le(255, 153, 0)  # TVA amber
    r, g, b = parse_dial.rgb565_le_to_rgb888(w)
    assert r >= 248 and 148 <= g <= 158 and b == 0


def test_parse_and_repack_synthetic_dial_bit_exact(tmp_path: Path) -> None:
    raw = _build_synthetic_dial()
    dial_path = tmp_path / "synth_dial.bin"
    dial_path.write_bytes(raw)
    before = hashlib.sha256(raw).hexdigest()

    pkg = parse_dial.parse_dial_file(dial_path)
    assert hashlib.sha256(dial_path.read_bytes()).hexdigest() == before
    assert len(pkg.elements) == 2

    repacked = parse_dial.repack_dial_exact(pkg)
    assert repacked == raw

    meta = parse_dial.extract_dial_to_dir(pkg, tmp_path / "out")
    assert meta["roundtrip_bit_exact"] is True
    assert (tmp_path / "out" / "preview_360x360.png").is_file()


def test_parse_rejects_out_of_bounds_offsets() -> None:
    bad = bytearray(_build_synthetic_dial())
    # Corrupt off2 of element 1 past EOF
    struct.pack_into("<I", bad, 4 + 20 + 16, len(bad) + 100)
    with pytest.raises(parse_dial.DialFormatError):
        parse_dial.parse_dial_bytes(bytes(bad))


def test_build_tva_dial_valid_and_bit_exact() -> None:
    raw = build_tva_dial_dial_bytes = build_tva_dial.build_tva_dial_binary()
    # Size budget check: must fit comfortably within standard Mibro X1 dial range (< 550 KB)
    assert 130_000 <= len(raw) <= 550_000
    pkg = parse_dial.parse_dial_bytes(raw, source_name="tva_loki_2_dial.bin")
    assert len(pkg.elements) == 25
    assert pkg.elements[0].width == 360 and pkg.elements[0].height == 360
    assert pkg.elements[5].type_bytes == (0x1B, 0x8A, 0x82, 0x00)
    assert pkg.elements[6].type_bytes == (0x1B, 0x8A, 0x82, 0x00)
    assert parse_dial.repack_dial_exact(pkg) == raw
    mockup = build_tva_dial.render_realistic_watch_mockup(raw)
    assert mockup.size == (360, 360)


def test_frame_count_uses_b1_high_bit() -> None:
    raw = build_tva_dial.build_tva_dial_binary()
    pkg = parse_dial.parse_dial_bytes(raw)
    by_type = {el.type_bytes[:2]: el.infer_frame_count() for el in pkg.elements}
    assert by_type[(0x09, 0x01)] == 1
    assert by_type[(0x00, 0x8A)] == 10
    assert by_type[(0x06, 0x87)] == 7
    assert by_type[(0x0B, 0x8B)] == 11


def test_build_tva_dial_animated_candidate() -> None:
    raw = build_tva_dial.build_tva_dial_binary(animated=True, anim_speed_div=5)
    pkg = parse_dial.parse_dial_bytes(raw)
    assert len(pkg.elements) == 26
    anim = pkg.elements[-1]
    assert anim.type_bytes == (0xFD, 0x88, 0x00, 5)
    assert anim.infer_frame_count() == 8
    assert parse_dial.repack_dial_exact(pkg) == raw
    with pytest.raises(ValueError):
        build_tva_dial.build_tva_dial_binary(animated=True, anim_speed_div=0)

