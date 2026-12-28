"""Unit tests for MibroX1-Lab read-only binary inspection and OnMicro DFU tools."""

from __future__ import annotations

import hashlib
import json
import struct
import zipfile
from pathlib import Path

import pytest

import inspect_binary
import parse_onmicro_dfu


def _make_synthetic_dfu_zip(
    path: Path, *, bad_crc: bool = False, truncated_bin: bool = False
) -> Path:
    p1 = bytearray(0x60)
    struct.pack_into("<II", p1, 0x00, 0x2003CFB0, 0x12006055)
    p1[0x28:0x2C] = b"R2SF"
    struct.pack_into("<I", p1, 0x34, 0x66210300)
    p2 = b"gnal1266" + b"\x00" * 24

    crc_p1 = parse_onmicro_dfu.crc16_ccitt_zero(p1)
    if bad_crc:
        crc_p1 ^= 0xFFFF

    dat = struct.pack(
        "<HHIIHHIIHHII",
        0xDF55,
        0x01BF,
        3,
        0x00020000,
        0x0004,
        crc_p1,
        1,
        len(p1),
        0x015F,
        0x0000,
        0x000D1000,
        len(p2),
    )
    fw_bin = bytes(p1) + (p2[:-4] if truncated_bin else p2)
    manifest = {
        "manifest": {
            "application": {
                "bin_file": "firmware.bin",
                "dat_file": "firmware.dat",
            }
        }
    }
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("manifest.json", json.dumps(manifest))
        zf.writestr("firmware.dat", dat)
        zf.writestr("firmware.bin", fw_bin)
    return path


def test_shannon_entropy_bounds() -> None:
    assert inspect_binary.shannon_entropy(b"") == 0.0
    assert inspect_binary.shannon_entropy(b"\x00" * 64) == 0.0
    assert inspect_binary.shannon_entropy(bytes(range(256))) == pytest.approx(8.0)


def test_inspect_file_read_only_and_immutable(tmp_path: Path) -> None:
    sample = tmp_path / "sample.bin"
    payload = b"\x01\x02\x03\x04TEST" + b"\x00" * 24
    sample.write_bytes(payload)
    before = hashlib.sha256(sample.read_bytes()).hexdigest()

    result = inspect_binary.inspect_file(sample, header_bytes=16)
    after = hashlib.sha256(sample.read_bytes()).hexdigest()

    assert before == after == result["sha256"]
    assert result["size_bytes"] == len(payload)
    assert result["is_zip"] is False


def test_parse_onmicro_dfu_valid_fixture(tmp_path: Path) -> None:
    zp = _make_synthetic_dfu_zip(tmp_path / "valid_dfu.zip")
    before = hashlib.sha256(zp.read_bytes()).hexdigest()

    report = parse_onmicro_dfu.parse_dfu_zip(zp)
    after = hashlib.sha256(zp.read_bytes()).hexdigest()

    assert before == after == report.input_sha256
    assert report.dat_magic_u16 == 0xDF55
    assert report.arm_initial_sp == 0x2003CFB0
    assert report.arm_reset_handler == 0x12006055
    assert report.header_magic_0x28 == "R2SF"
    assert report.chip_id_0x34 == 0x66210300
    assert report.partition_sum_matches_bin_size is True
    assert len(report.partitions) == 2
    assert report.partitions[0].crc16_matches_field1 is True


def test_parse_onmicro_dfu_detects_bad_crc(tmp_path: Path) -> None:
    zp = _make_synthetic_dfu_zip(tmp_path / "bad_crc.zip", bad_crc=True)
    report = parse_onmicro_dfu.parse_dfu_zip(zp)
    assert report.partitions[0].crc16_matches_field1 is False


def test_parse_onmicro_dfu_rejects_out_of_bounds(tmp_path: Path) -> None:
    zp = _make_synthetic_dfu_zip(tmp_path / "trunc.zip", truncated_bin=True)
    with pytest.raises(parse_onmicro_dfu.BinaryFormatError):
        parse_onmicro_dfu.parse_dfu_zip(zp)
