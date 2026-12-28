---
name: embedded-systems
description: >-
  Guides embedded systems analysis including MCU architecture assessment,
  memory mapping, bootloader analysis, and UART, SPI, and SWD interface
  fundamentals for MibroX1-Lab. Use this skill when mapping flash and RAM
  regions, analyzing boot flows, or documenting debug and serial buses.
---

# Embedded Systems

Use this skill to analyze MCU architecture, memory maps, bootloader behavior, and hardware bus interfaces (UART, SPI, SWD) using non-destructive, evidence-based methods.

## Safety & Hardware Guardrails

- **Never perform destructive hardware operations**: Do not recommend or perform desoldering, trace cutting, voltage glitching, unverified pin shorting, or applying power without confirmed voltage levels.
- **Never flash firmware without explicit approval and verified recovery procedures**: Read-only inspection only unless the user explicitly approves a write operation and a tested backup/recovery path exists.
- **Keep original firmware immutable**: Any dumped memory or flash image must be hashed immediately and preserved read-only.
- **Never fabricate Mibro X1 hardware or MCU specifications**: Do not assume a specific MCU family, flash size, RAM base address, or pinout without direct evidence (chip marking + datasheet, binary vector table, or verified measurement).
- **Evidence labeling**: Explicitly label every architectural detail as `[CONFIRMED]`, `[HYPOTHESIS]`, or `[OPEN QUESTION]`.

## Practical Workflow

### 1. MCU Architecture Assessment
1. Gather confirmed evidence before naming an ISA or MCU family:
   - Physical chip marking + official datasheet, OR
   - Binary indicators (e.g., reset vector/stack pointer patterns, instruction prologue/epilogue density, compiler/SDK strings).
2. Document core properties only when verified: ISA (e.g., ARM Cortex-M, RISC-V, proprietary), endianness, word size, and privilege/MPU features.

### 2. Memory Mapping
1. Start from confirmed datasheet memory regions (Flash/ROM, SRAM, peripheral MMIO, external XIP/SPI flash) if the MCU is confirmed.
2. When inferring from a firmware binary:
   - Check initial stack pointer (SRAM range clue) and reset/interrupt vector addresses (Flash/ROM base clue).
   - Cross-check literal pools, jump tables, and pointer tables to validate candidate base addresses.
3. Maintain a memory map table (`Region | Start | End | Size | Access | Source/Evidence | Status`).

### 3. Bootloader Concepts & Boot Flow
1. Identify boot stages (ROM bootloader, primary/secondary bootloader, application image, OTA staging area) based on observed headers, vector tables, or strings.
2. Document boot verification mechanisms (CRC, hash, signature, rollback counters) only when evidenced.
3. Before any future firmware modification is even considered, document recovery entry mechanisms (button combo, UART/SWD recovery, full flash backup) and verify they are `[CONFIRMED]`.

### 4. UART, SPI, and SWD Fundamentals (Non-Destructive)
- **Pre-connection checks**: Confirm logic voltage level (`1.8V` vs `3.3V`) and common ground with a multimeter before attaching any logic analyzer or adapter.
- **UART**: Identify TX/RX/GND passively (idle high on TX, measure baud rate with a logic analyzer). Capture boot logs read-only before sending any input.
- **SPI**: Identify `SCK`, `MOSI`, `MISO`, `CS` passively via continuity/datasheet/logic analyzer; observe bus traffic during boot to understand external flash or sensor communication.
- **SWD**: Identify `SWDIO`, `SWCLK`, `GND`, `VREF` (and optional `NRST`) via datasheet/pinout verification; check whether debug access is enabled or locked without attempting destructive bypasses.

## Verification Checklist

- [ ] MCU family, ISA, and memory addresses are backed by datasheet or binary evidence, never fabricated.
- [ ] Memory map clearly distinguishes `[CONFIRMED]` regions from `[HYPOTHESIS]` estimates.
- [ ] All bus/interface checks are non-destructive and verify logic voltage levels first.
- [ ] No flashing or memory-write commands were executed without explicit approval and verified recovery.
- [ ] Any memory dumps are hashed (`SHA-256`) and treated as immutable originals.
