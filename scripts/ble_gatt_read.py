"""Strictly read-only GATT service/characteristic enumerator for MibroX1-Lab.

Safety guardrails:
- NEVER executes BLE write commands (no write_gatt_char, no write_gatt_descriptor).
- Enumerates GATT services, characteristics, properties, and descriptors.
- Only reads characteristics explicitly whitelisted as standard Bluetooth SIG
  read-only informational UUIDs (e.g., Generic Access, Device Information, Battery).
- Never overwrites an existing capture file.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from bleak import BleakClient

SIG_BASE_SUFFIX = "-0000-1000-8000-00805f9b34fb"

# Strictly whitelisted standard Bluetooth SIG read-only informational characteristics.
SAFE_SIG_READ_UUIDS: dict[str, str] = {
    "00002a00-0000-1000-8000-00805f9b34fb": "Device Name",
    "00002a01-0000-1000-8000-00805f9b34fb": "Appearance",
    "00002a19-0000-1000-8000-00805f9b34fb": "Battery Level",
    "00002a23-0000-1000-8000-00805f9b34fb": "System ID",
    "00002a24-0000-1000-8000-00805f9b34fb": "Model Number String",
    "00002a25-0000-1000-8000-00805f9b34fb": "Serial Number String",
    "00002a26-0000-1000-8000-00805f9b34fb": "Firmware Revision String",
    "00002a27-0000-1000-8000-00805f9b34fb": "Hardware Revision String",
    "00002a28-0000-1000-8000-00805f9b34fb": "Software Revision String",
    "00002a29-0000-1000-8000-00805f9b34fb": "Manufacturer Name String",
    "00002a50-0000-1000-8000-00805f9b34fb": "PnP ID",
}

UTF8_SIG_UUIDS = {
    "00002a00-0000-1000-8000-00805f9b34fb",
    "00002a24-0000-1000-8000-00805f9b34fb",
    "00002a25-0000-1000-8000-00805f9b34fb",
    "00002a26-0000-1000-8000-00805f9b34fb",
    "00002a27-0000-1000-8000-00805f9b34fb",
    "00002a28-0000-1000-8000-00805f9b34fb",
    "00002a29-0000-1000-8000-00805f9b34fb",
}


def classify_uuid(uuid: str) -> str:
    """Classify UUID as standard Bluetooth SIG 16-bit or Vendor 128-bit."""
    normalized = uuid.lower()
    if normalized.endswith(SIG_BASE_SUFFIX) and normalized.startswith("0000"):
        return f"SIG-16bit (0x{normalized[4:8].upper()})"
    return "Vendor-128bit"


def decode_safe_value(uuid: str, raw: bytes) -> dict[str, Any]:
    """Decode raw bytes for whitelisted standard SIG characteristics."""
    normalized = uuid.lower()
    result: dict[str, Any] = {"raw_hex": raw.hex(), "length": len(raw)}
    if normalized in UTF8_SIG_UUIDS:
        result["utf8"] = raw.decode("utf-8", errors="replace").rstrip("\x00")
    elif normalized == "00002a19-0000-1000-8000-00805f9b34fb" and len(raw) == 1:
        result["battery_percent"] = raw[0]
    return result


async def enumerate_gatt_readonly(
    address: str, *, timeout: float = 20.0, read_standard_sig: bool = True
) -> dict[str, Any]:
    """Connect read-only, enumerate GATT table, and optionally read safe SIG chars."""
    services_out: list[dict[str, Any]] = []

    async with BleakClient(address, timeout=timeout) as client:
        for service in client.services:
            svc_uuid = service.uuid.lower()
            chars_out: list[dict[str, Any]] = []
            for char in service.characteristics:
                char_uuid = char.uuid.lower()
                props = sorted(char.properties)
                descriptors_out = [
                    {
                        "handle": f"0x{desc.handle:04X}",
                        "uuid": desc.uuid.lower(),
                        "classification": classify_uuid(desc.uuid),
                        "description": desc.description,
                    }
                    for desc in char.descriptors
                ]

                read_result: dict[str, Any] | None = None
                if (
                    read_standard_sig
                    and "read" in props
                    and char_uuid in SAFE_SIG_READ_UUIDS
                ):
                    try:
                        raw = bytes(await client.read_gatt_char(char.uuid))
                        read_result = {
                            "status": "ok",
                            "sig_name": SAFE_SIG_READ_UUIDS[char_uuid],
                            **decode_safe_value(char_uuid, raw),
                        }
                    except Exception as exc:  # noqa: BLE001 - log BLE read failures cleanly
                        read_result = {
                            "status": "error",
                            "sig_name": SAFE_SIG_READ_UUIDS[char_uuid],
                            "error": str(exc),
                        }

                chars_out.append(
                    {
                        "handle": f"0x{char.handle:04X}",
                        "uuid": char_uuid,
                        "classification": classify_uuid(char_uuid),
                        "description": char.description,
                        "properties": props,
                        "descriptors": descriptors_out,
                        "standard_sig_read": read_result,
                    }
                )

            services_out.append(
                {
                    "handle": f"0x{service.handle:04X}",
                    "uuid": svc_uuid,
                    "classification": classify_uuid(svc_uuid),
                    "description": service.description,
                    "characteristics": chars_out,
                }
            )

    return {
        "schema_version": "1.0",
        "capture_type": "readonly_gatt_discovery",
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "target_address": address,
        "read_standard_sig_enabled": read_standard_sig,
        "service_count": len(services_out),
        "services": services_out,
    }


def write_immutable_json(payload: dict[str, Any], output_path: Path) -> str:
    """Write JSON without overwriting an existing file and return its SHA-256."""
    if output_path.exists():
        raise FileExistsError(
            f"Refusing to overwrite existing capture file: {output_path}"
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, indent=2, sort_keys=False) + "\n").encode("utf-8")
    output_path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Read-only GATT discovery for MibroX1-Lab (zero BLE writes)."
    )
    parser.add_argument(
        "--address",
        required=True,
        help="Target BLE MAC address (e.g. AA:BB:CC:DD:EE:FF).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=20.0,
        help="Connection timeout in seconds (default: 20.0).",
    )
    parser.add_argument(
        "--no-read-sig",
        action="store_true",
        help="Discover GATT structure only without reading standard SIG values.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output JSON path (must not already exist).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = asyncio.run(
        enumerate_gatt_readonly(
            args.address,
            timeout=args.timeout,
            read_standard_sig=not args.no_read_sig,
        )
    )

    print(
        f"GATT discovery complete for {args.address}: {report['service_count']} service(s)."
    )
    for svc in report["services"]:
        print(
            f"[Service {svc['handle']}] {svc['uuid']} ({svc['classification']}) - {svc['description']}"
        )
        for ch in svc["characteristics"]:
            props = ",".join(ch["properties"])
            extra = ""
            if ch["standard_sig_read"]:
                sr = ch["standard_sig_read"]
                if sr["status"] == "ok":
                    val = sr.get("utf8") or sr.get("battery_percent") or sr.get("raw_hex")
                    extra = f" => {sr['sig_name']}={val!r} (hex={sr['raw_hex']})"
                else:
                    extra = f" => READ ERROR: {sr['error']}"
            print(
                f"  [Char {ch['handle']}] {ch['uuid']} ({ch['classification']}) [{props}]{extra}"
            )
            for desc in ch["descriptors"]:
                print(
                    f"    [Desc {desc['handle']}] {desc['uuid']} ({desc['classification']})"
                )

    if args.output is not None:
        digest = write_immutable_json(report, args.output)
        print(f"Saved capture: {args.output}")
        print(f"SHA-256: {digest}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
