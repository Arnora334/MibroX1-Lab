---
name: firmware-analysis
description: >-
  Guides non-destructive firmware binary identification, structural layout
  analysis, resource extraction, and integrity verification for MibroX1-Lab.
  Use this skill when inspecting unknown firmware binaries, analyzing headers
  and partitions, extracting embedded assets, or verifying checksums and hashes.
---

# Firmware Analysis

Use this skill to inspect, map, extract, and verify firmware images safely without modifying original artifacts or fabricating Mibro X1 specifications.

## Safety & Integrity Guardrails

- **Keep original firmware immutable**: Never write to, patch, or overwrite original firmware files. Copy the target binary into a working directory before running any tool or script.
- **No unapproved flashing**: Never flash or upload firmware to a device without explicit user approval and a verified recovery procedure.
- **No destructive hardware operations**: Do not recommend or execute destructive extraction techniques.
- **Never fabricate Mibro X1 specifications**: Do not invent flash sizes, partition layouts, encryption schemes, or header formats. Report only what is observed in the binary or cited from primary sources.
- **Evidence labeling**: Classify every claim as `[CONFIRMED]` (directly evidenced by binary bytes, hash, or tool output), `[HYPOTHESIS]` (inferred pattern requiring further proof), or `[OPEN QUESTION]` (unknown).

## Practical Workflow

### 1. Intake & Immutability Setup
1. Record the original file path, exact byte size, and cryptographic hashes (`SHA-256`, `MD5`) before touching the file.
2. Mark the original file read-only or store it in an immutable input folder, and create a working copy for analysis.
3. Verify the working copy's `SHA-256` matches the original.

### 2. Firmware Binary Identification
1. Inspect leading and trailing bytes (magic numbers, ASCII banners, version strings, vector tables).
2. Run file-type and signature scans (e.g., `file`, `binwalk`, entropy plots) on the working copy.
3. Evaluate Shannon entropy across regions:
   - Low/medium entropy: uncompressed code, strings, bitmaps, or lookup tables.
   - High entropy (near 8.0 bits/byte): likely compressed or encrypted regions (mark as `[HYPOTHESIS]` until confirmed by headers or disassembly).

### 3. Firmware Structure Analysis
1. Identify candidate header fields (magic, version, payload length, load address, entry point, CRC/hash) using offset-annotated hex dumps.
2. Check endianness and alignment consistency across candidate fields (e.g., length fields matching actual section boundaries).
3. Map sections/partitions in a table with start offset, end offset, length, entropy, and evidence status (`[CONFIRMED]` vs `[HYPOTHESIS]`).

### 4. Resource Extraction
1. Extract embedded resources (strings, fonts, icons, compressed blobs, filesystem images) into a separate output directory—never in place.
2. Preserve source offsets in extracted filenames or a manifest file (e.g., `0x00120000_blob.bin`) so every extracted artifact traces back to the original image.
3. Verify extracted blobs cleanly decompress or parse before labeling their format as `[CONFIRMED]`.

### 5. Firmware Integrity Verification
1. Locate candidate integrity fields (CRC16/CRC32, checksums, SHA hashes, or cryptographic signatures).
2. Test candidate algorithms and byte ranges programmatically on the working copy without assuming standard parameters.
3. Document the exact algorithm, polynomial/init/xorout (for CRC), covered byte range, expected value, and computed value.
4. Re-verify the original firmware file's `SHA-256` at the end of the session to prove immutability.

## Verification Checklist

- [ ] Original firmware `SHA-256` recorded before and after analysis and remains identical.
- [ ] All analysis and extraction performed exclusively on working copies.
- [ ] Every offset, header field, and resource type is labeled `[CONFIRMED]` or `[HYPOTHESIS]`.
- [ ] No Mibro X1 firmware specifications were assumed or fabricated.
- [ ] Checksum/integrity findings include exact byte range and reproducible verification steps.
- [ ] No flashing or destructive steps were executed.
