"""Read-only parser and verifier for OnMicro HS6621 DFU ZIP packages.

Follows firmware-analysis and python-binary-analysis guardrails:
- Opens input ZIP files strictly read-only.
- Uses explicit little-endian struct formats with full bounds checking.
- Separates [CONFIRMED] fields from [HYPOTHESIS] / unknown fields.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


class BinaryFormatError(ValueError):
    """Raised when an OnMicro DFU package fails structural validation."""


def crc16_ccitt_zero(data: bytes | memoryview) -> int:
    """Compute CRC16-CCITT (poly=0x1021, init=0x0000, refin=False, refout=False)."""
    crc = 0x0000
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


@dataclass(frozen=True)
class DfuPartitionEntry:
    index: int
    field0_u16: int  # [HYPOTHESIS] image type / identifier
    field1_u16: int  # [CONFIRMED for entry 0] CRC16-CCITT(init=0x0000)
    field2_u32: int  # [HYPOTHESIS] version/slot (entry 0) or flash addr (entry 1)
    length: int
    bin_offset: int
    computed_crc16_ccitt_zero: int
    crc16_matches_field1: bool


@dataclass(frozen=True)
class OnMicroDfuReport:
    input_file: str
    input_sha256: str
    manifest: dict[str, Any]
    dat_size: int
    dat_sha256: str
    dat_magic_u16: int
    dat_unknown_0x02_u16: int
    dat_unknown_0x04_u32: int
    dat_unknown_0x08_u32: int
    bin_size: int
    bin_sha256: str
    arm_initial_sp: int
    arm_reset_handler: int
    header_magic_0x28: str
    chip_id_0x34: int
    partitions: list[DfuPartitionEntry]
    partition_sum_matches_bin_size: bool


def parse_dfu_zip(zip_path: Path) -> OnMicroDfuReport:
    """Parse and validate an OnMicro DFU ZIP package strictly read-only."""
    with zip_path.open("rb") as fh:
        zip_raw = fh.read()
    input_sha256 = hashlib.sha256(zip_raw).hexdigest()

    with zipfile.ZipFile(zip_path, "r") as zf:
        try:
            manifest_raw = zf.read("manifest.json")
        except KeyError as exc:
            raise BinaryFormatError("Missing manifest.json in DFU ZIP") from exc

        manifest = json.loads(manifest_raw.decode("utf-8"))
        app_info = manifest.get("manifest", {}).get("application", {})
        dat_name = app_info.get("dat_file")
        bin_name = app_info.get("bin_file")
        if not dat_name or not bin_name:
            raise BinaryFormatError("manifest.json missing application dat_file/bin_file")

        dat_bytes = zf.read(dat_name)
        bin_bytes = zf.read(bin_name)

    if len(dat_bytes) < 12 or (len(dat_bytes) - 12) % 12 != 0:
        raise BinaryFormatError(
            f"Unexpected firmware.dat size {len(dat_bytes)} (expected 12 + 12*N)"
        )
    if len(bin_bytes) < 0x40:
        raise BinaryFormatError(f"firmware.bin too short ({len(bin_bytes)} bytes)")

    magic, unk_02, unk_04, unk_08 = struct.unpack_from("<HHII", dat_bytes, 0)
    if magic != 0xDF55:
        raise BinaryFormatError(f"Unexpected firmware.dat magic: 0x{magic:04X}")

    entry_count = (len(dat_bytes) - 12) // 12
    partitions: list[DfuPartitionEntry] = []
    cursor = 0
    for idx in range(entry_count):
        f0, f1, f2, length = struct.unpack_from("<HHII", dat_bytes, 12 + idx * 12)
        if cursor + length > len(bin_bytes):
            raise BinaryFormatError(
                f"Partition {idx} range [0x{cursor:X}:0x{cursor + length:X}] "
                f"exceeds firmware.bin size 0x{len(bin_bytes):X}"
            )
        part_view = memoryview(bin_bytes)[cursor : cursor + length]
        comp_crc = crc16_ccitt_zero(part_view)
        partitions.append(
            DfuPartitionEntry(
                index=idx,
                field0_u16=f0,
                field1_u16=f1,
                field2_u32=f2,
                length=length,
                bin_offset=cursor,
                computed_crc16_ccitt_zero=comp_crc,
                crc16_matches_field1=(comp_crc == f1),
            )
        )
        cursor += length

    initial_sp, reset_handler = struct.unpack_from("<II", bin_bytes, 0)
    header_magic = bin_bytes[0x28:0x2C].decode("ascii", errors="replace")
    (chip_id,) = struct.unpack_from("<I", bin_bytes, 0x34)

    return OnMicroDfuReport(
        input_file=zip_path.name,
        input_sha256=input_sha256,
        manifest=manifest,
        dat_size=len(dat_bytes),
        dat_sha256=hashlib.sha256(dat_bytes).hexdigest(),
        dat_magic_u16=magic,
        dat_unknown_0x02_u16=unk_02,
        dat_unknown_0x04_u32=unk_04,
        dat_unknown_0x08_u32=unk_08,
        bin_size=len(bin_bytes),
        bin_sha256=hashlib.sha256(bin_bytes).hexdigest(),
        arm_initial_sp=initial_sp,
        arm_reset_handler=reset_handler,
        header_magic_0x28=header_magic,
        chip_id_0x34=chip_id,
        partitions=partitions,
        partition_sum_matches_bin_size=(cursor == len(bin_bytes)),
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Read-only OnMicro HS6621 DFU ZIP parser for MibroX1-Lab."
    )
    parser.add_argument("zip_path", type=Path, help="Path to working-copy DFU ZIP.")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional JSON output path.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = parse_dfu_zip(args.zip_path)
    print(f"File: {report.input_file} | SHA-256: {report.input_sha256}")
    print(
        f"firmware.dat: {report.dat_size} B | magic=0x{report.dat_magic_u16:04X} | "
        f"unk02=0x{report.dat_unknown_0x02_u16:04X} | unk04=0x{report.dat_unknown_0x04_u32:08X} | "
        f"unk08=0x{report.dat_unknown_0x08_u32:08X}"
    )
    print(
        f"firmware.bin: {report.bin_size} B | SP=0x{report.arm_initial_sp:08X} | "
        f"Reset=0x{report.arm_reset_handler:08X} | Magic@0x28={report.header_magic_0x28!r} | "
        f"ChipID@0x34=0x{report.chip_id_0x34:08X}"
    )
    print(f"Partition sum matches bin_size: {report.partition_sum_matches_bin_size}")
    for p in report.partitions:
        print(
            f"  [Part {p.index}] off=0x{p.bin_offset:06X} len={p.length} (0x{p.length:X}) "
            f"f0=0x{p.field0_u16:04X} f1=0x{p.field1_u16:04X} f2=0x{p.field2_u32:08X} "
            f"crc16_ccitt_zero=0x{p.computed_crc16_ccitt_zero:04X} match={p.crc16_matches_field1}"
        )

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps(asdict(report), indent=2) + "\n", encoding="utf-8"
        )
        print(f"Saved report: {args.json_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
