# Experiment Log: Mibro X1 `*_2_dial.bin` Watchface Format & Bit-Exact Round-Trip Verification

## Metadata

- **Experiment ID:** `EXP-20261227-03`
- **Date/Time:** `2026-12-27 21:33–21:40 +07:00`
- **Objective:** Memetakan 100% struktur byte dari ke-5 file watchface `*_2_dial.bin` Mibro Watch X1 (`XPAW005`), mengekstrak seluruh sprite ke PNG beserta composite preview `360×360`, dan memverifikasi *bit-exact round-trip repack* (`SHA-256` identik).
- **Skills Used:** `firmware-analysis`, `python-binary-analysis`, `code-review`, `technical-documentation`
- **Working Inputs (`data/working/mibrofit_ota/`):** `1069_2_dial.bin`, `1320_2_dial.bin`, `1322_2_dial.bin`, `4491_2_dial.bin`, `4549_2_dial.bin`
- **Outputs:** `data/working/extracted_dials/<dial_name>/` (`preview_360x360.png`, `metadata.json`, `sprites/*.png`)
- **Tools:** Python 3.10.6, `Pillow`, `scripts/parse_dial.py`, `scripts/test_dial_tools.py`

## Safety Pre-Checks

- [x] File asli di `data/original/mibrofit_ota/` tidak disentuh sama sekali.
- [x] Semua pembacaan menggunakan mode `"rb"` pada salinan di `data/working/mibrofit_ota/`.
- [x] Output PNG ditulis terpisah ke `data/working/extracted_dials/`.

## Confirmed Binary Specification (`*_2_dial.bin`)

### 1. File Header & Descriptor Table (`[CONFIRMED]`)
- `0x00..0x03`: `uint32_le element_count` (`N`)
- `0x04..(4 + 20*N)`: `N` buah deskriptor berukuran **20 byte** (`<4B4H2I`):
  - `b0, b1, b2, b3` (`4 × uint8`): kode tipe elemen & format tampilan
  - `x, y, width, height` (`4 × uint16_le`): posisi dan ukuran piksel pada kanvas `360×360` (untuk strip multi-frame vertikal, `height = frame_height × frame_count`)
  - `off1, off2` (`2 × uint32_le`): offset absolut di dalam file `.bin`

### 2. Pixel & Palette Encoding (`[CONFIRMED]`)
- **Untuk elemen sprite/strip standar (`b0 != 0x1A`):**
  - `[off1 : off2]` = **Palet warna `RGB565` Little-Endian** (`(off2 - off1) / 2` warna, maks 256 warna; indeks `0` = transparan pada layer overlay, opak pada background `360×360` layer 0).
  - `[off2 : off2 + (width * height)]` = **Piksel `8-bit indexed` mentah** (`1 byte/piksel`, urutan *row-major* kiri-ke-kanan, atas-ke-bawah), tanpa kompresi.
- **Untuk elemen jarum jam analog (`b0 == 0x1A`):**
  - `[off1 : off2]` = data piksel jarum jam pra-rotasi
  - `[off2 : off2 + (width * 128)]` = tabel lookup rotasi
- **Trailing Checksum:** **Tidak ada** (`0 byte` sisa; pada ke-5 file, gabungan header + seluruh blok `[off1..end2]` menutupi `100%` ukuran file dari byte `0` sampai `EOF`).
- **Bit-Exact Round-Trip:** Kelima file lolos `roundtrip_bit_exact = True` (`SHA-256` hasil `repack_dial_exact` sama 100% dengan file sumber).

### 3. Confirmed Widget Type Codes (`(b0, b1, b2, b3)`)
Diverifikasi silang antara koordinat `(x, y)` dan ikon visual pada hasil render `preview_360x360.png` (`1069`, `1320`, `4549`):

| `type` (hex) | Peran Terkonfirmasi | Struktur Frame & Urutan Digit |
|---|---|---|
| `09 01 00 00` | Gambar statis (background `360×360`, titik dua `:`, ikon statis) | 1 frame (`w × h`) |
| `00 8a 82 00` | Digit **Jam (`HH`)** | Strip vertikal 10 angka (`0..9`), 2 entri diurutkan dari **satuan (kanan)** ke **puluhan (kiri)** |
| `01 8a 82 00` | Digit **Menit (`MM`)** | Strip vertikal 10 angka (`0..9`), 2 entri (**satuan** dulu, lalu **puluhan**) |
| `02 8a 82 00` | Digit **Tanggal / Hari (`DD`)** | Strip 10 angka (`0..9`), 2 entri (satuan → puluhan) |
| `03 8a 82 00` | Digit **Bulan (`MM`)** | Strip 10 angka (`0..9`), 2 entri (satuan → puluhan) |
| `06 87 00 82` | Strip **Nama Hari (`MON..SUN`)** | Strip vertikal 7 frame (`Senin..Minggu`), selalu berpasangan 2 entri (Mandarin lalu Inggris) |
| `08 02 80 82` | Label **AM / PM** | 4 entri (`上午`, `下午`, `AM`, `PM`) |
| `0b 8a 03 00` | Digit **Persentase Baterai (`%`)** | Strip 10 angka (`0..9`), 3 entri (satuan → puluhan → ratusan) di sebelah ikon petir |
| `0b 8b 00 00` | **Bar / Ring Indikator Baterai** | Strip vertikal **11 frame** (`0%..100%` per 10%) |
| `0e 8a 85 00` | Digit **Langkah (`Steps`)** | Strip 10 angka (`0..9`), 5 entri (satuan → puluhan ribu) di sebelah ikon orang berlari/sepatu |
| `0f 8a 84 00` | Digit **Kalori (`kcal`)** | Strip 10 angka (`0..9`), 4 entri (satuan → ribuan) di sebelah ikon api |
| `10 8a 83 00` | Digit **Detak Jantung (`BPM`)** | Strip 10 angka (`0..9`), 3 entri (satuan → ratusan) di sebelah ikon hati |
| `13 8a 92 00` | Digit **Durasi Tidur** | Strip 10 angka (`0..9`) di sebelah ikon bulan `zZ` (`1320`) |
| `14 8a 81/82 00` | Digit **Jarak (`km`)** | Strip 10 angka (`0..9`) dengan desimal di sebelah ikon pin lokasi (`1320`) |
| `1a 13 XX 00/01/02` | **Jarum Analog** (`00`=jam, `01`=menit, `02`=detik) | Berpusat di `(180, 180)` (atau sub-dial `1322`) |

## Next Safe Step

Karena dial digital murni seperti `1320_2_dial.bin` **100% hanya menggunakan elemen gambar & strip angka standar (`RGB565` palette + `8-bit indexed pixels`) tanpa jarum analog `0x1A`**, kita sudah memiliki spesifikasi lengkap dan deterministik untuk **membangun generator Watchface Custom TVA Loki (`360×360`)**!
