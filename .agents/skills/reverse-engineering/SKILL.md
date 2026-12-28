---
name: reverse-engineering
description: >-
  Guides static binary analysis, controlled dynamic analysis, Ghidra project
  workflows, and low-level binary inspection for MibroX1-Lab. Use this skill
  when disassembling firmware, configuring Ghidra, inspecting strings and
  symbols, tracing control flow, or documenting reverse-engineered functions.
---

# Reverse Engineering

Use this skill to inspect binaries, run structured Ghidra workflows, and perform safe static and dynamic analysis while keeping all conclusions strictly evidence-based.

## Safety & Integrity Guardrails

- **Keep original firmware immutable**: Import only a verified working copy into Ghidra or analysis tools; never modify the original binary.
- **Never fabricate Mibro X1 specifications**: Do not guess base addresses, calling conventions, or hardware register definitions without supporting evidence.
- **Safe dynamic analysis**: Never execute unknown host binaries outside an isolated sandbox/VM. For embedded targets, do not perform destructive debugging or unapproved firmware patching/flashing.
- **Evidence labeling**: Prefix or tag inferred function names, struct fields, and behavior summaries as `[CONFIRMED]` or `[HYPOTHESIS]` in notes and comments.

## Practical Workflow

### 1. Binary Inspection & Triage
1. Verify working copy `SHA-256` against the immutable original.
2. Extract metadata:
   - Container format (raw binary vs ELF/COFF/HEX).
   - ASCII/UTF-16 strings with offsets (log messages, SDK versions, BLE UUIDs, error strings).
   - Symbols, imports, exports, and section headers (if present).
3. Identify candidate architecture, endianness, and load base address before disassembling.

### 2. Ghidra Workflow
1. Create a dedicated Ghidra project in a working directory (separate from immutable firmware inputs).
2. Import the working copy with explicit language/processor ID and base address; record why that processor and base address were chosen (`[CONFIRMED]` or `[HYPOTHESIS]`).
3. Configure memory blocks (Flash, SRAM, peripheral MMIO) only as supported by datasheet or binary evidence.
4. Run auto-analysis conservatively, then manually verify:
   - Vector table / entry point disassembly.
   - String cross-references (`XREFs`) leading to logging, BLE handling, or command dispatchers.
   - Pointer tables and jump tables.
5. Apply disciplined naming and comments:
   - Use tentative prefixes (e.g., `hyp_ble_parse_frame`) until behavior is fully verified.
   - Add plate comments citing the exact evidence (string XREF, register address, or packet match).
6. Export bookmarks, notes, or annotated listings into repository documentation without overwriting raw binaries.

### 3. Static Analysis
1. Trace data flow from known anchors (strings, standard constants, CRC polynomials, BLE UUIDs, MMIO registers).
2. Reconstruct data structures incrementally from observed field offsets and access widths (`uint8_t`, `uint16_t`, `uint32_t`).
3. Verify assumptions against multiple call sites before promoting a `[HYPOTHESIS]` to `[CONFIRMED]`.

### 4. Dynamic Analysis (Controlled)
1. Prefer emulation (e.g., Unicorn/QEMU for isolated functions) or passive observation (UART logs, BLE captures) before hardware debugging.
2. When using a debugger on hardware, operate read-only (inspect registers/memory/breakpoints) unless explicit approval and recovery procedures exist.
3. Correlate runtime observations (register values, memory buffers, log lines) directly with static addresses in Ghidra.

## Verification Checklist

- [ ] Original firmware remains untouched (`SHA-256` verified).
- [ ] Processor, endianness, and base address choices are justified and labeled `[CONFIRMED]` or `[HYPOTHESIS]`.
- [ ] Function names, structs, and behavioral claims cite concrete XREFs, addresses, or runtime logs.
- [ ] No unverified Mibro X1 hardware registers or firmware specs were fabricated.
- [ ] No destructive hardware operations or unapproved flashing occurred.
