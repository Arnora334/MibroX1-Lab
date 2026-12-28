# MibroX1-Lab Research Playbook

Panduan alur kerja riset bertahap dari awal hingga dokumentasi kesimpulan berbasis bukti.

## Pemetaan Tahap ke Skills

| Tahap | Fokus | Skill Utama | Output |
|---|---|---|---|
| **0 — Persiapan** | Struktur folder, guardrail, template | `technical-documentation` | `AGENTS.md`, `README.md`, `docs/*` |
| **1 — Pengumpulan Bukti Pasif** | BLE capture pasif, foto PCB / datasheet publik, intake firmware | `ble-protocol-analysis`, `hardware-identification`, `firmware-analysis` | File asli di `data/original/` + `SHA-256` |
| **2 — Analisis Awal & Otomasi** | Header/entropi firmware, tabel GATT/UUID, skrip parser Python | `firmware-analysis`, `python-binary-analysis`, `ble-protocol-analysis`, `embedded-systems` | Skrip di `scripts/`, ringkasan awal di `docs/FINDINGS.md` |
| **3 — Deep Analysis** | Static analysis di Ghidra, verifikasi kode & unit test | `reverse-engineering`, `code-review` | Catatan fungsi/XREF, skrip teruji |
| **4 — Dokumentasi** | Log eksperimen, laporan teknis, audit kesimpulan | `technical-documentation` | Log di `docs/experiments/` & laporan final |

---

## Tahap 0 — Persiapan Workspace *(Selesai)*

- [x] 8 custom Agent Skills dibuat di `.agents/skills/`.
- [x] `AGENTS.md`, `README.md`, `docs/PLAYBOOK.md`, `docs/FINDINGS.md`, dan `docs/experiments/TEMPLATE.md` dibuat.
- [x] Folder `data/original/`, `data/working/`, dan `scripts/` disiapkan.

## Tahap 1 — Pengumpulan Bukti Pasif (Non-Destruktif)

Pilih satu atau lebih jalur sesuai aset yang tersedia:

### Jalur A: BLE Pasif (Jam Mibro X1 + HP Android)
1. Aktifkan *Developer Options* → *Enable Bluetooth HCI snoop log* di Android.
2. Lakukan penggunaan normal dengan aplikasi resmi (scan, connect, baca baterai/info, sync).
3. Ambil file `btsnoop_hci.log` dan simpan sebagai file asli di `data/original/`.
4. Catat `SHA-256`, salin ke `data/working/`, lalu analisis dengan skill `ble-protocol-analysis`.
5. **Larangan:** Jangan kirim perintah BLE `write` yang tidak terdokumentasi.

### Jalur B: File Firmware / Paket OTA
1. Simpan file firmware asli di `data/original/` (jangan diubah).
2. Hitung dan catat `SHA-256` dan ukuran byte persis.
3. Buat salinan di `data/working/`.
4. Jalankan identifikasi awal (magic bytes, entropi, strings) dengan skill `firmware-analysis`.

### Jalur C: Hardware & Sumber Publik
1. Kumpulkan foto PCB resolusi tinggi (tanpa operasi destruktif) atau dokumen resmi/FCC/datasheet publik.
2. Catat marking IC secara verbatim dan cari datasheet primer menggunakan skill `hardware-identification`.

## Tahap 2 — Analisis Awal & Skrip Otomasi

- Bangun skrip Python read-only di `scripts/` menggunakan `python-binary-analysis` (`"rb"`, explicit endianness, bounds checks).
- Petakan GATT services/characteristics & UUID standar SIG vs vendor dengan `ble-protocol-analysis`.
- Dokumentasikan arsitektur MCU / memory map hanya jika didukung bukti (`embedded-systems`).

## Tahap 3 — Deep Analysis & Quality Review

- Import **salinan kerja** firmware ke Ghidra (`reverse-engineering`); beri awalan tentatif pada nama fungsi yang belum terkonfirmasi.
- Review seluruh skrip analisis dan pastikan unit test lulus (`code-review`).

## Tahap 4 — Dokumentasi Berbasis Bukti

- Untuk setiap sesi eksperimen, salin [TEMPLATE.md](./experiments/TEMPLATE.md) menjadi `docs/experiments/YYYY-MM-DD-<topik>.md`.
- Perbarui [FINDINGS.md](./FINDINGS.md) dan pastikan tidak ada `[HYPOTHESIS]` yang ditulis seolah-olah `[CONFIRMED]`.
- Re-verifikasi `SHA-256` file di `data/original/` setelah setiap sesi analisis.
