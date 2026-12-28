"""Passive BLE advertising scanner for MibroX1-Lab (read-only, no connections).

Captures BLE advertising payloads via bleak, classifies Bluetooth SIG vs
vendor-specific UUIDs, and writes a deterministic JSON capture without ever
overwriting an existing file in data/original/.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from bleak import BleakScanner

SIG_BASE_SUFFIX = "-0000-1000-8000-00805f9b34fb"


def classify_uuid(uuid: str) -> str:
    """Classify a normalized UUID as Bluetooth SIG standard or vendor-specific."""
    normalized = uuid.lower()
    if normalized.endswith(SIG_BASE_SUFFIX) and normalized.startswith("0000"):
        return f"SIG-16bit (0x{normalized[4:8].upper()})"
    return "Vendor-128bit"


def serialize_scan_results(
    discovered: dict[str, tuple[Any, Any]],
    *,
    duration_seconds: float,
    name_filter: str | None = None,
) -> dict[str, Any]:
    """Convert bleak discover(return_adv=True) results into deterministic JSON."""
    devices: list[dict[str, Any]] = []
    needle = name_filter.lower() if name_filter else None

    for address in sorted(discovered.keys()):
        device, adv = discovered[address]
        dev_name = device.name or adv.local_name or ""
        if needle and needle not in dev_name.lower():
            continue

        manufacturer_data = {
            f"0x{company_id:04X}": payload.hex()
            for company_id, payload in sorted(adv.manufacturer_data.items())
        }
        service_data = {
            uuid.lower(): payload.hex()
            for uuid, payload in sorted(adv.service_data.items())
        }
        service_uuids = [
            {"uuid": uuid.lower(), "classification": classify_uuid(uuid)}
            for uuid in sorted(adv.service_uuids)
        ]

        devices.append(
            {
                "address": device.address,
                "name": device.name,
                "local_name": adv.local_name,
                "rssi": adv.rssi,
                "tx_power": adv.tx_power,
                "service_uuids": service_uuids,
                "manufacturer_data": manufacturer_data,
                "service_data": service_data,
            }
        )

    devices.sort(key=lambda d: (d["rssi"] is None, -(d["rssi"] or -999), d["address"]))

    return {
        "schema_version": "1.0",
        "capture_type": "passive_ble_advertising",
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": duration_seconds,
        "name_filter": name_filter,
        "device_count": len(devices),
        "devices": devices,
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


async def run_scan(duration: float) -> dict[str, tuple[Any, Any]]:
    """Run a passive BLE advertisement discovery scan."""
    return await BleakScanner.discover(timeout=duration, return_adv=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Passive BLE advertising scanner for MibroX1-Lab (read-only)."
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=10.0,
        help="Scan duration in seconds (default: 10.0).",
    )
    parser.add_argument(
        "--filter",
        type=str,
        default=None,
        help="Optional case-insensitive substring filter on device name.",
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
    if args.duration <= 0 or args.duration > 120:
        raise ValueError("duration must be between 0 and 120 seconds")

    discovered = asyncio.run(run_scan(args.duration))
    report = serialize_scan_results(
        discovered, duration_seconds=args.duration, name_filter=args.filter
    )

    print(
        f"Scan complete ({args.duration:.1f}s): found {report['device_count']} device(s)."
    )
    for dev in report["devices"]:
        display_name = dev["name"] or dev["local_name"] or "<unnamed>"
        mfg = ", ".join(
            f"{cid}={hx}" for cid, hx in dev["manufacturer_data"].items()
        ) or "-"
        uuids = ", ".join(u["uuid"] for u in dev["service_uuids"]) or "-"
        print(
            f"  {dev['address']} | RSSI={dev['rssi']} | Name={display_name} | "
            f"UUIDs={uuids} | Mfg={mfg}"
        )

    if args.output is not None:
        digest = write_immutable_json(report, args.output)
        print(f"Saved capture: {args.output}")
        print(f"SHA-256: {digest}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
