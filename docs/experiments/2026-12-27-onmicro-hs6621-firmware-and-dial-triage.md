# Experiment Log: OnMicro HS6621 Firmware OTA & Watchface Binary Triage

## Metadata

- **Experiment ID:** `EXP-20261227-02`
- **Date/Time:** `2026-12-27 21:23–21:30 +07:00`
- **Objective:** Melakukan intake read-only artefak lokal aplikasi `com.xiaoxun.xunoversea.mibrofit` (`v1.6.14.17749`) dari perangkat Android pemilik dan melakukan triage struktur biner terhadap paket `ota/` serta `dial/`.
- **Skills Used:** `firmware-analysis`, `embedded-systems`, `python-binary-analysis`, `technical-documentation`
- **Immutable Original Artifacts (`data/original/` — disimpan lokal, di-gitignore):**
  - `data/original/mibrofit_ota/1069_2_dial.bin` (570,284 B) — `SHA-256: 28C9A9FBE4C46D0C3AD3E74A7C43061EAB2F1017D8735B6340BD31B4E018824E`
  - `data/original/mibrofit_ota/1320_2_dial.bin` (327,439 B) — `SHA-256: A4426B651FC5B4A9C33AB27E436B42F95869CA65E8363FD0EB3C1B1EB9DA95C2`
  - `data/original/mibrofit_ota/1322_2_dial.bin` (302,364 B) — `SHA-256: C69396151810B87EAD5471CF565040DA7B2D6CC6E8873E6633978C86AB94C8A7`
  - `data/original/mibrofit_ota/4491_2_dial.bin` (615,234 B) — `SHA-256: E5AB2D3CA111E54D7785CB195B26456FEFF6BD24689BEAE0667D4A8DC60449F6`
  - `data/original/mibrofit_ota/4549_2_dial.bin` (599,086 B) — `SHA-256: 5777B951F68C45C383E03F8CB9B7AE92BF13604C59434184902CFCF2E686D846`
  - `data/original/mibrofit_ota/1654575963894_dial.zip` (236,591 B) — `SHA-256: EC4383DBA6255BB5A6EAEDE36E1CC1420D1582AB7E7073D39FB9D3268E83F813`
  - `data/original/mibrofit_ota/1654576192109_dial.zip` (236,591 B) — `SHA-256: EC4383DBA6255BB5A6EAEDE36E1CC1420D1582AB7E7073D39FB9D3268E83F813` *(identik byte-per-byte dengan di atas)*
  - `data/original/mibrofit_apk/base.apk` (122,930,058 B) — `SHA-256: 10C87FB54228EA52592C8C6668500E8893082D295F5773B3310822BBB77D22CD`
- **Working Copies:** `data/working/mibrofit_ota/`, `data/working/extracted_1654575963894/`, `data/working/mibrofit_apk/`
- **Tools & Versions:** `adb 37.0.3`, Python 3.10.6, `scripts/inspect_binary.py`, `scripts/parse_onmicro_dfu.py`

## Safety Pre-Checks

- [x] Seluruh file asli ditarik ke `data/original/` dan tidak pernah dimodifikasi.
- [x] Folder foto pribadi (`DCIM/image`) tidak disentuh.
- [x] Seluruh ekstraksi dan analisis dilakukan pada salinan di `data/working/`.
- [x] Tidak ada operasi hardware destruktif, tidak ada BLE write, dan tidak ada flashing.

## Method / Commands

```powershell
# Triage seluruh biner working copy
.venv\Scripts\python.exe scripts\inspect_binary.py data\working\mibrofit_ota --json-out data\working\ota_triage_report.json

# Validasi paket OnMicro DFU
.venv\Scripts\python.exe scripts\parse_onmicro_dfu.py data\working\mibrofit_ota\1654575963894_dial.zip --json-out data\working\dfu_report.json
```

## Raw Observations

### 1. Paket `1654575963894_dial.zip` (Nordic/OnMicro DFU ZIP)
- Berisi 3 anggota ZIP:
  - `manifest.json` (178 B): `{"manifest": {"application": {"bin_file": "firmware.bin", "dat_file": "firmware.dat"}}}`
  - `firmware.dat` (36 B, `SHA-256: 6021475e98e5d4e5a17e302f7c54308137d0abdaad7f4d7cfca4949cb2867d52`):
    - `+0x00`: `0xDF55` (`magic`), `+0x02`: `0x01BF`, `+0x04`: `0x00000003`, `+0x08`: `0x00020000`
    - Entri 0 (`+0x0C`): `f0=0x0004`, `f1=0xDDCF`, `f2=0x00000001`, `length=0x0003E4C4` (255,172 B)
    - Entri 1 (`+0x18`): `f0=0x015F`, `f1=0x0000`, `f2=0x000D1000`, `length=0x00027C44` (162,884 B)
  - `firmware.bin` (418,056 B, `SHA-256: 00e23bbeb01a11c10f81c0ecdb7b00b7d8901e455b0b11d150052add1f248f0a`, entropi `6.6968`):
    - `255,172 + 162,884 = 418,056` B (tepat 100% ukuran `firmware.bin`).
    - **Partisi 0 (`0x000000`–`0x03E4C4`, entropi `7.0769`):**
      - `0x000000`: Initial SP `0x2003CFB0`
      - `0x000004`: Reset Handler `0x12006055`
      - `0x000028`: ASCII `R2SF`
      - `0x000034`: `0x66210300` (`00 03 21 66`)
      - `CRC16-CCITT (poly=0x1021, init=0x0000)` = **`0xDDCF`** (identik dengan `firmware.dat+0x0E`).
      - String kunci: `XPAW005`, `onmicro_dfu.c`, `dfu.c`, `tspps.c`, `hogpd.c`, `ancsc.c`, `LIB_P: Jul 31 2021 13:18:47`.
    - **Partisi 1 (`0x03E4C4`–`0x066108`, entropi `5.4965`):**
      - Magic 8 byte: `gnal1266` (`6621lang` terbalik)
      - Header `+0x08`: `19`, `+0x0C`: `185`, `+0x10`: `306`, `+0x14`: `0x601D`, `+0x18`: `0x23715`
      - Memuat string multibahasa UTF-16LE.
      - Ekor (`0x0660CE`): `CSW_2110256_CST816D_DWS_WK_TG0001_HQ8414_XX_AW1004.hex`.

### 2. Lima File Watchface (`*_2_dial.bin`)
- Entropi rendah (`3.5634`–`5.5566`, tidak terenkripsi).
- Seluruh 5 file dimulai dengan `uint32` kecil (`0x0F`, `0x12`, `0x1C`, `0x22`, `0x2A`) diikuti struktur berulang yang selalu memuat `09 01 00 00 00 00 00 00 68 01 68 01` (`0x0168 = 360`, resolusi `360x360`).

## Interpretation

### Confirmed Findings (`[CONFIRMED]`)
- `XPAW005` (Mibro Watch X1) menggunakan platform **OnMicro `HS6621`** (`ARM Cortex-M4F`, 256 KB SRAM, 256 KB ROM, BLE 5.0), dibuktikan langsung oleh string `onmicro_dfu.c`, chip ID `0x66210300`, magic `gnal1266` (`6621lang`), vector table SRAM `0x2003CFB0` + XIP Flash `0x12006055`, serta string perangkat `XPAW005` di dalam `firmware.bin`.
- Paket OTA `1654575963894_dial.zip` berisi **firmware aplikasi ARM Cortex-M + paket bahasa `6621lang` yang tidak terenkripsi**, dibungkus kontainer DFU OnMicro (`manifest.json` + 36-byte `firmware.dat` + `firmware.bin`).
- Integritas Partisi 0 (`firmware.bin[0x00000:0x3E4C4]`) pada `firmware.dat+0x0E` menggunakan **`CRC16-CCITT (poly=0x1021, init=0x0000)`** (`0xDDCF`).
- Tidak terdapat tanda tangan kriptografis ECDSA/RSA di dalam `firmware.dat` (total hanya 36 byte).
- Kelima file `*_2_dial.bin` adalah paket watchface 360×360 yang tidak terenkripsi.

### Hypotheses (`[HYPOTHESIS]`)
- Kontroler layar sentuh kemungkinan `CST816D` berdasarkan string build `CSW_2110256_CST816D_..._AW1004.hex` (perlu konfirmasi PCB/driver I2C).
- Layanan GATT yang sebelumnya tersembunyi di celah handle `0x000D`–`0x0026` kemungkinan mencakup profil `hogpd` (HID) / `ancsc` (ANCS) yang terbukti dikompilasi ke dalam `firmware.bin`.
- Bootloader ROM/DFU OnMicro pada perangkat ini kemungkinan hanya memverifikasi `CRC16` (tanpa Secure Boot kriptografis), tetapi ini **harus diverifikasi dari analisis statis `onmicro_dfu.c` / Ghidra** sebelum mengambil kesimpulan apa pun.
- Versi build `firmware.bin` ini (`Jul 31 2021` / `AW1004`) mungkin lebih lama atau sama dengan `v1.13` yang terpasang di jam pemilik—perlu cek string versi eksak di dalam biner.

### Open Questions (`[OPEN QUESTION]`)
- Apakah aset gambar/ikon/font UI sistem berada di partisi flash eksternal terpisah (di luar `firmware.bin` 418 KB), mengingat `firmware.bin` hanya berisi kode aplikasi (255 KB) + paket teks bahasa `6621lang` (162 KB)?
- Bagaimana arti pasti field `0x01BF` (`firmware.dat+0x02`), `0x00000003` (`+0x04`), dan `0x00020000` (`+0x08`)?
- Versi firmware apakah persisnya `CSW_2110256_CST816D_DWS_WK_TG0001_HQ8414_XX_AW1004.hex`?
- Apa prosedur recovery perangkat keras (SWD/UART) untuk HS6621 pada Mibro X1 bila terjadi kegagalan update?

## Post-Check & Next Steps

- **SHA-256 Post-Check:** Diverifikasi ulang pada `data/original/mibrofit_ota/*` bahwa seluruh hash tidak berubah.
- **Next Safe Action:**
  1. Jalankan parser `scripts/parse_onmicro_dfu.py` dan unit test `pytest`.
  2. Bedah lebih dalam format **watchface `*_2_dial.bin`** (ekstraksi gambar/layout 360×360) atau bedah **paket bahasa `gnal1266` (`6621lang`)** dan **kode `firmware.bin` di Ghidra** (`reverse-engineering`, base address `0x12006000`) untuk melihat di mana ikon/UI sistem disimpan.
