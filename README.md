# MibroX1-Lab

Workspace riset non-destruktif berbasis bukti untuk analisis perangkat, protokol BLE, struktur firmware, dan pembuatan **custom watchface (`360×360`)** pada **Mibro Watch X1 (`XPAW005`)**.

<p align="center">
  <img src="assets/tva_loki_anim_preview.gif" alt="TVA Loki Animated Watchface Preview (360x360)" width="260" />
  &nbsp;&nbsp;&nbsp;
  <img src="assets/tva_loki_mockup_360x360.png" alt="TVA Loki Static Watchface Preview (360x360)" width="260" />
</p>

## Ringkasan Pencapaian Utama (`[CONFIRMED]`)

- **Identifikasi Hardware & Platform:** Model `XPAW005` (`FCC ID: 2AXCI-XPAW005`) berbasis **OnMicro `HS6621`** (`ARM Cortex-M4F`, BLE 5.0), dengan firmware target perangkat uji `v1.13`.
- **Passive BLE & Read-Only GATT Discovery:** Memetakan advertising payload dan GATT service (`0x1800`, Nordic UART Service `6e400001-...`, dan OnMicro DFU `0xFE59`) tanpa perintah `BLE write` yang tidak terdokumentasi.
- **Triage Paket Firmware OTA:** Memetakan struktur kontainer DFU OnMicro (`manifest.json` + 36-byte `firmware.dat` magic `0xDF55` + `firmware.bin`) dan memverifikasi integritas Partisi 0 menggunakan **`CRC16-CCITT (poly=0x1021, init=0x0000)`**.
- **Reverse Engineering Format Watchface `*_2_dial.bin`:**
  - Header `uint32_le count` + `count × 20-byte` deskriptor (`<4B4H2I`) tanpa trailing checksum.
  - Mendukung mode **palet `RGB565` LE + `8-bit indexed`** (dan mengidentifikasi mode `16-bit RGB565` langsung pada `1058_2_dial.bin`).
  - *Bit-exact round-trip* terverifikasi pada sampel dial resmi (`SHA-256` identik).
- **Custom Watchface TVA Loki (`HH:MM:SS` + Animasi `0xFD`):**
  - Generator Python murni ([scripts/build_tva_dial.py](./scripts/build_tva_dial.py)) menghasilkan file `.bin` siap pakai dan merender preview langsung dari hasil *decode* byte.
  - Teruji berjalan langsung di **Mibro Watch X1 (`v1.13`)**:
    - Versi statis (`tva_loki_2_dial.bin`, `204.864` byte) — terpasang via alur resmi aplikasi **Mibro Fit**.
    - Versi animasi + detik (`tva_loki_anim_2_dial.bin`, `224.718` byte) — mengonfirmasi angka **detik real-time (`0x1B`)** dan animasi *sprite-strip* loop **`0xFD`** berpalet `RGB565`.

> Seluruh bukti teknis, hash `SHA-256`, dan pemisahan klaim `[CONFIRMED]` / `[HYPOTHESIS]` / `[OPEN QUESTION]` terdokumentasi lengkap di [docs/FINDINGS.md](./docs/FINDINGS.md) dan log eksperimen di [docs/experiments/](./docs/experiments/).

## Struktur Repository

```text
MibroX1-Lab/
├── AGENTS.md                  # Guardrail keselamatan & integritas riset
├── README.md                  # Ringkasan portfolio & panduan cepat
├── LICENSE                    # Lisensi MIT (untuk skrip & kode orisinal)
├── requirements.txt           # Dependensi Python (bleak, Pillow, pytest)
├── assets/                    # Preview visual watchface TVA Loki karya sendiri
├── .agents/skills/            # 8 custom Google Antigravity Agent Skills
├── docs/
│   ├── PLAYBOOK.md            # Alur kerja riset & pemetaan ke 8 skills
│   ├── FINDINGS.md            # Register temuan berbasis bukti
│   └── experiments/           # Log eksperimen terstruktur & template
├── data/
│   ├── original/              # Capture BLE JSON asli (binary vendor di-gitignore)
│   └── working/               # Salinan kerja lokal (di-gitignore)
└── scripts/                   # Skrip Python analisis, generator dial, & unit test
```

## Menjalankan Secara Lokal

```bash
# 1. Pasang dependensi
python -m venv .venv
.venv\Scripts\activate      # Windows (PowerShell)
pip install -r requirements.txt

# 2. Jalankan seluruh unit test (16/16 passed)
set PYTHONPATH=scripts
pytest scripts -v

# 3. Bangun custom watchface TVA Loki (versi statis & animasi + detik)
python scripts/build_tva_dial.py --out-dir data/working/tva_loki_dial
python scripts/build_tva_dial.py --animated --out-dir data/working/tva_loki_dial
```

## Prinsip Keselamatan & Integritas

- **Immutable Originals:** Artefak asli di `data/original/` hanya dibuka secara *read-only* (`"rb"`) dan diverifikasi dengan `SHA-256`.
- **Evidence-Based Claims:** Setiap temuan dipisahkan secara tegas dengan label `[CONFIRMED]`, `[HYPOTHESIS]`, dan `[OPEN QUESTION]`.
- **Non-Destructive & Safe BLE:** Tidak ada operasi hardware destruktif, tidak ada flashing firmware sistem tanpa persetujuan & prosedur recovery, serta tidak ada eksekusi perintah `BLE write` yang belum terdokumentasi.

## Disclaimer

Repository ini dibuat untuk tujuan **edukasi dan riset keamanan/interoperabilitas non-destruktif**. Tidak ada firmware, APK, maupun aset berhak cipta milik vendor yang disertakan (diblokir melalui `.gitignore`). Proyek ini independen dan tidak berafiliasi dengan Mibro, ZhenShi Information Technology, OnMicro, maupun Disney/Marvel.
