---
name: hardware-identification
description: >-
  Guides non-destructive PCB component identification, IC chip marking
  lookup, official datasheet research, and hardware architecture documentation
  for MibroX1-Lab. Use this skill when identifying chips or components on a
  PCB, researching datasheets, or documenting verified hardware block diagrams.
---

# Hardware Identification

Use this skill to identify PCB components and integrated circuits, verify parts against primary datasheets, and document hardware architecture without fabricating specifications or damaging hardware.

## Safety & Integrity Guardrails

- **Never perform destructive hardware operations**: Do not recommend desoldering, chip decapping, destructive probing, prying shielded cans without care, or powering boards with unverified voltages.
- **Never fabricate Mibro X1 hardware specifications**: Do not guess part numbers, pinouts, clock speeds, flash capacities, or sensor models. If a marking is unreadable or matches multiple ICs, record it as `[HYPOTHESIS]` or `[OPEN QUESTION]`.
- **Primary-source verification**: Prefer official manufacturer datasheets, application notes, and FCC/regulatory filings over unverified forum claims.
- **Evidence labeling**: Tag every component identification and interconnect as `[CONFIRMED]` (verified marking + package + datasheet/measurement), `[HYPOTHESIS]` (candidate match pending verification), or `[OPEN QUESTION]`.

## Practical Workflow

### 1. Non-Destructive PCB Component Identification
1. Work from clear, high-resolution, well-lit photographs (macro shots from multiple angles) with a reference scale.
2. Assign consistent reference designators (e.g., `U1`, `J1`, `TP1`) if silkscreen labels are absent, and annotate them on a copy of the PCB photo.
3. Catalog passive and electromechanical parts by package and role (crystals/oscillators, antennas, battery connectors, test pads, buttons, sensors) without guessing unseen values.

### 2. Chip Identification
1. Transcribe exact IC markings line-by-line, noting orientation dot/pin-1 indicator, package type (QFN, BGA, WLCSP, SOIC, SOT), and pin count.
2. Account for date codes, lot codes, and abbreviated SMD marking codes—do not confuse lot codes with part numbers.
3. Narrow candidate parts using physical constraints:
   - Exact package dimensions and pin count
   - Observed power/ground/antenna/crystal connections
   - Role on the PCB (MCU, BLE SoC, external NOR flash, PMIC, PPG/HR sensor, IMU, display driver)

### 3. Datasheet Research
1. Locate the official manufacturer datasheet or product brief for each candidate IC.
2. Cross-check at least three independent attributes before marking a chip `[CONFIRMED]`:
   - Top marking code format matches datasheet marking section
   - Package type and pin count match
   - Pinout/surrounding circuit (e.g., crystal pins, VDD/GND, SPI flash lines, antenna matching) matches the PCB layout
3. Record datasheet document ID, revision, publication date, and URL/source.

### 4. Hardware Architecture Documentation
1. Build a component inventory table: `Ref | Marking | Package | Candidate/Confirmed Part | Function | Datasheet Ref | Status`.
2. Document verified interconnections (power rails, SPI/I2C/UART buses, debug pads) in a block diagram or connection table, separating `[CONFIRMED]` traces from `[HYPOTHESIS]` links.
3. List unresolved markings and next non-destructive verification steps (e.g., better lighting angle, continuity check on powered-off board).

## Verification Checklist

- [ ] No destructive hardware operations were performed or recommended.
- [ ] Exact IC markings, package types, and pin counts are recorded verbatim.
- [ ] Every `[CONFIRMED]` IC is backed by an official datasheet matching marking, package, and circuit context.
- [ ] Ambiguous or partially legible markings are explicitly marked `[HYPOTHESIS]` or `[OPEN QUESTION]`.
- [ ] No Mibro X1 hardware specifications were fabricated.
