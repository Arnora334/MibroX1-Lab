"""Unit tests and safety guardrail checks for MibroX1-Lab BLE scripts."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import pytest

import ble_gatt_read
import ble_scan

SCRIPTS_DIR = Path(__file__).resolve().parent


@dataclass
class _FakeDevice:
    address: str
    name: str | None


@dataclass
class _FakeAdv:
    local_name: str | None
    rssi: int | None
    tx_power: int | None
    service_uuids: list[str]
    manufacturer_data: dict[int, bytes]
    service_data: dict[str, bytes]


def test_classify_uuid_sig_and_vendor() -> None:
    assert ble_scan.classify_uuid("00001800-0000-1000-8000-00805f9b34fb") == "SIG-16bit (0x1800)"
    assert ble_scan.classify_uuid("0000FE59-0000-1000-8000-00805F9B34FB") == "SIG-16bit (0xFE59)"
    assert ble_scan.classify_uuid("6e400001-b5a3-f393-e0a9-e50e24dcca9e") == "Vendor-128bit"


def test_serialize_scan_results_deterministic_and_filtered() -> None:
    discovered = {
        "CE:90:6C:DD:C2:11": (
            _FakeDevice(address="CE:90:6C:DD:C2:11", name="XPAW005"),
            _FakeAdv(
                local_name="XPAW005",
                rssi=-80,
                tx_power=None,
                service_uuids=[],
                manufacturer_data={0xFFF0: bytes.fromhex("ce906cddc211")},
                service_data={},
            ),
        ),
        "11:22:33:44:55:66": (
            _FakeDevice(address="11:22:33:44:55:66", name="OtherDev"),
            _FakeAdv(
                local_name="OtherDev",
                rssi=-60,
                tx_power=4,
                service_uuids=["0000180f-0000-1000-8000-00805f9b34fb"],
                manufacturer_data={},
                service_data={},
            ),
        ),
    }

    report = ble_scan.serialize_scan_results(
        discovered, duration_seconds=5.0, name_filter="xpaw"
    )
    assert report["device_count"] == 1
    dev = report["devices"][0]
    assert dev["address"] == "CE:90:6C:DD:C2:11"
    assert dev["manufacturer_data"] == {"0xFFF0": "ce906cddc211"}


def test_write_immutable_json_refuses_overwrite(tmp_path: Path) -> None:
    out = tmp_path / "capture.json"
    digest = ble_scan.write_immutable_json({"ok": True}, out)
    assert digest == hashlib.sha256(out.read_bytes()).hexdigest()
    assert json.loads(out.read_text(encoding="utf-8")) == {"ok": True}

    with pytest.raises(FileExistsError):
        ble_scan.write_immutable_json({"ok": False}, out)


def test_decode_safe_sig_values() -> None:
    name = ble_gatt_read.decode_safe_value(
        "00002a00-0000-1000-8000-00805f9b34fb", b"XPAW005\x00"
    )
    assert name["utf8"] == "XPAW005"
    assert name["raw_hex"] == "5850415730303500"

    batt = ble_gatt_read.decode_safe_value(
        "00002a19-0000-1000-8000-00805f9b34fb", bytes([87])
    )
    assert batt["battery_percent"] == 87


def test_ble_scripts_contain_no_write_calls() -> None:
    """Safety guardrail: ensure read-only BLE scripts never invoke GATT writes."""
    for script_name in ("ble_scan.py", "ble_gatt_read.py"):
        src = (SCRIPTS_DIR / script_name).read_text(encoding="utf-8")
        assert ".write_gatt_char(" not in src
        assert ".write_gatt_descriptor(" not in src
