---
name: ble-protocol-analysis
description: >-
  Guides passive Bluetooth Low Energy (BLE) advertising inspection, GATT
  service and characteristic enumeration, UUID mapping, and BLE packet capture
  analysis for MibroX1-Lab. Use this skill when analyzing HCI/BLE captures,
  mapping GATT tables, decoding advertising payloads, or documenting BLE
  protocol behavior.
---

# BLE Protocol Analysis

Use this skill to analyze BLE advertising data, GATT profiles, UUIDs, and packet captures safely and systematically.

## Safety & Protocol Guardrails

- **Do not execute undocumented BLE write commands**: Never send `Write Request`, `Write Command`, or unverified control-point payloads to a Mibro X1 device unless the exact command format, side effects, and recovery path are documented and explicitly approved by the user.
- **Passive-first policy**: Prefer passive sniffing, Android HCI snoop logs (`btsnoop_hci.log`), and read-only GATT discovery over active probing.
- **No flashing / OTA execution**: Never trigger BLE OTA/DFU write sequences without explicit approval and verified recovery procedures.
- **Never fabricate Mibro X1 BLE specifications**: Do not invent proprietary UUIDs, opcodes, or packet schemas. Document only observed captures and verified Bluetooth SIG assignments.
- **Evidence labeling**: Tag every protocol interpretation as `[CONFIRMED]` (directly observed with repeatable cause-and-effect or SIG standard), `[HYPOTHESIS]` (inferred field meaning or opcode), or `[OPEN QUESTION]`.

## Practical Workflow

### 1. BLE Advertising Analysis
1. Capture or load advertising packets (`ADV_IND`, `ADV_NONCONN_IND`, `SCAN_RSP`) from a passive capture or HCI log.
2. Parse AD structures (`Length | AD Type | AD Data`):
   - Flags (`0x01`), Local Name (`0x08`/`0x09`), Service UUIDs (`0x02`–`0x07`), TX Power (`0x0A`), Manufacturer Specific Data (`0xFF`).
3. Look up the 16-bit Company Identifier in Manufacturer Specific Data against the official Bluetooth SIG list; mark vendor payload bytes as `[HYPOTHESIS]` unless decoded from confirmed evidence.

### 2. GATT Services & Characteristics Enumeration
1. From an existing capture or authorized read-only connection, record:
   - Service handle range and UUID
   - Characteristic declaration handle, value handle, properties (`Read`, `Write`, `Write Without Response`, `Notify`, `Indicate`), and UUID
   - Descriptors (e.g., CCCD `0x2902`, User Description `0x2901`)
2. Read only safe, standard read-only characteristics (e.g., Device Information Service `0x180A`, Battery Service `0x180F`) when authorized. Do not write to undocumented characteristics.

### 3. UUID Mapping
1. Separate **Bluetooth SIG standard 16-bit UUIDs** (base `0000xxxx-0000-1000-8000-00805F9B34FB`) from **vendor-specific 128-bit UUIDs**.
2. Map each UUID in a structured table: `UUID | Type (SIG/Vendor) | Handle | Properties | Observed Role | Evidence Status`.
3. Cross-reference vendor UUIDs against captured traffic or companion app / firmware strings only when available; never guess ownership.

### 4. BLE Packet Analysis
1. Load packet captures (`.pcap`, `.pcapng`, `btsnoop_hci.log`) in Wireshark or a Python parser.
2. Filter by ATT/GATT traffic (`btatt`) and group exchanges by connection handle and attribute handle.
3. Reconstruct request/response and notification sequences chronologically:
   - Identify framing (preamble/header bytes, length field, sequence counter, payload, checksum/CRC, fragmentation across MTU).
   - Compare multiple captures of the same user action to isolate static bytes vs dynamic fields (timestamps, counters, sensor values).
4. Record raw hex payloads alongside decoded interpretations so findings remain verifiable.

## Verification Checklist

- [ ] No undocumented BLE write commands were executed.
- [ ] All advertising AD types and Bluetooth SIG UUIDs are verified against standard definitions.
- [ ] GATT table includes handles, UUIDs, properties, and descriptors as observed.
- [ ] Packet interpretations include raw hex, timestamps/frame numbers, and `[CONFIRMED]` vs `[HYPOTHESIS]` labels.
- [ ] No Mibro X1 BLE opcodes or proprietary schemas were fabricated.
