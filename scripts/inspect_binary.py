"""Read-only binary triage and container inspector for MibroX1-Lab.

Follows firmware-analysis and python-binary-analysis guardrails:
- Opens all input binaries strictly in read-only binary mode ("rb").
- Computes SHA-256, byte size, Shannon entropy, magic bytes, and hex+ASCII header dump.
- Inspects ZIP archive members safely (without extracting to disk) and detects
  Nordic DFU manifests or nested binaries.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any


def shannon_entropy(data: bytes | memoryview) -> float:
    """Calculate Shannon entropy in bits/byte (0.0 to 8.0)."""
    if not data:
        return 0.0
    counts = Counter(data)
    total = len(data)
    return -sum((c / total) * math.log2(c / total) for c in counts.values())


def format_hex_dump(data: bytes, *, base_offset: int = 0, width: int = 16) -> list[str]:
    """Return offset-annotated hex + ASCII dump lines."""
    lines: list[str] = []
    for off in range(0, len(data), width):
        chunk = data[off : off + width]
        hex_part = " ".join(f"{b:02x}" for b in chunk)
        ascii_part = "".join(chr(b) if 32 <= b <= 126 else "." for b in chunk)
        lines.append(f"0x{base_offset + off:08X}  {hex_part:<{width * 3 - 1}}  |{ascii_part}|")
    return lines


def inspect_file(path: Path, *, header_bytes: int = 64) -> dict[str, Any]:
    """Inspect a single binary file strictly read-only."""
    with path.open("rb") as fh:
        raw = fh.read()

    sha256 = hashlib.sha256(raw).hexdigest()
    size = len(raw)
    entropy = round(shannon_entropy(raw), 4)
    head = raw[:header_bytes]
    tail = raw[-32:] if size >= 32 else raw

    info: dict[str, Any] = {
        "file": path.name,
        "size_bytes": size,
        "sha256": sha256,
        "shannon_entropy": entropy,
        "magic_hex": raw[:8].hex(),
        "head_dump": format_hex_dump(head, base_offset=0),
        "tail_hex": tail.hex(),
        "is_zip": raw[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"),
        "zip_members": [],
    }

    if info["is_zip"]:
        with zipfile.ZipFile(path, "r") as zf:
            members = []
            for zi in zf.infolist():
                member_entry: dict[str, Any] = {
                    "filename": zi.filename,
                    "file_size": zi.file_size,
                    "compress_size": zi.compress_size,
                    "compress_type": zi.compress_type,
                    "crc32": f"0x{zi.CRC:08X}",
                }
                if zi.filename.lower().endswith(".json") and zi.file_size <= 65536:
                    try:
                        member_entry["json_preview"] = json.loads(
                            zf.read(zi).decode("utf-8", errors="replace")
                        )
                    except json.JSONDecodeError:
                        pass
                members.append(member_entry)
            info["zip_members"] = members

    return info


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Read-only binary triage inspector for MibroX1-Lab."
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="One or more working-copy binary files or directories to inspect.",
    )
    parser.add_argument(
        "--header-bytes",
        type=int,
        default=64,
        help="Number of leading bytes to dump (default: 64).",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Optional output JSON report path.",
    )
    return parser.parse_args()


def collect_targets(paths: list[Path]) -> list[Path]:
    targets: list[Path] = []
    for p in paths:
        if p.is_dir():
            targets.extend(sorted(child for child in p.iterdir() if child.is_file()))
        elif p.is_file():
            targets.append(p)
        else:
            raise FileNotFoundError(f"Input path does not exist: {p}")
    return targets


def main() -> int:
    args = parse_args()
    targets = collect_targets(args.inputs)
    results = [inspect_file(t, header_bytes=args.header_bytes) for t in targets]

    for item in results:
        print("=" * 72)
        print(
            f"FILE: {item['file']} | size={item['size_bytes']} bytes | "
            f"entropy={item['shannon_entropy']} | zip={item['is_zip']}"
        )
        print(f"SHA-256: {item['sha256']}")
        for line in item["head_dump"]:
            print(f"  {line}")
        if item["zip_members"]:
            print(f"  ZIP members ({len(item['zip_members'])}):")
            for m in item["zip_members"][:30]:
                print(
                    f"    - {m['filename']} ({m['file_size']} B, crc={m['crc32']})"
                )
                if "json_preview" in m:
                    print(f"      JSON: {json.dumps(m['json_preview'])}")

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps(results, indent=2) + "\n", encoding="utf-8"
        )
        print(f"Saved report: {args.json_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
