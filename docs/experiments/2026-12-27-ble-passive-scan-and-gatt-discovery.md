# Experiment Log: Passive BLE Advertising Scan & Read-Only GATT Discovery

## Metadata

- **Experiment ID:** `EXP-20261227-01`
- **Date/Time:** `2026-12-27 21:00–21:08 +07:00`
- **Objective:** Menangkap BLE advertising payload dari Mibro X1 (`v1.13`) secara pasif dari laptop Windows dan melakukan enumerasi tabel GATT secara *read-only* (tanpa perintah BLE `write`).
- **Skills Used:** `ble-protocol-analysis`, `python-binary-analysis`, `technical-documentation`
- **Output Artifacts (Immutable Originals):**
  - `data/original/2026-12-27_ble_scan_01.json` — `SHA-256: dc9d911d6e58f6fc64dd971fae1bb4d93e6bc110e8ead7ec7e4c932a5bd731cd`
  - `data/original/2026-12-27_ble_scan_02.json` — `SHA-256: 25847a31d61c428d74341f6504aa2dd6469a353a48c01d73d72a5a56e6ba13fa`
  - `data/original/2026-12-27_gatt_XPAW005_01.json` — `SHA-256: 18eb0c96ae0312f8a972d89887b8317d04c9cb0d059563bdb4144553d871c9fd`
- **Tools & Versions:** Windows 10/11 (`Realtek Bluetooth Adapter` + `Microsoft Bluetooth LE Enumerator`), Python 3.10, `bleak 3.1.0`, `scripts/ble_scan.py`, `scripts/ble_gatt_read.py`

## Safety Pre-Checks

- [x] Seluruh file capture disimpan sebagai file baru di `data/original/` tanpa menimpa file yang sudah ada.
- [x] Skrip `scripts/ble_scan.py` murni pasif (hanya `BleakScanner.discover`).
- [x] Skrip `scripts/ble_gatt_read.py` murni *read-only* (tidak mengandung panggilan `write_gatt_char` atau `write_gatt_descriptor` dan hanya membaca karakteristik standar Bluetooth SIG yang di-whitelist).
- [x] Tidak ada operasi hardware destruktif.
- [x] Tidak ada perintah BLE `write` dan tidak ada operasi OTA/DFU/flashing.

## Method / Commands

```powershell
# 1. Scan awal saat jam masih terhubung ke HP (baseline)
.venv\Scripts\python.exe scripts\ble_scan.py --duration 10 --output data\original\2026-12-27_ble_scan_01.json

# 2. Scan kedua setelah Bluetooth HP dimatikan sementara
.venv\Scripts\python.exe scripts\ble_scan.py --duration 12 --output data\original\2026-12-27_ble_scan_02.json

# 3. Enumerasi tabel GATT read-only terhadap XPAW005
.venv\Scripts\python.exe scripts\ble_gatt_read.py --address CE:90:6C:DD:C2:11 --timeout 25 --output data\original\2026-12-27_gatt_XPAW005_01.json
```

## Raw Observations

### Scan 01 (HP Bluetooth ON — Baseline)
- 3 perangkat terdeteksi (`0x004C` Apple x2, `0x0046` HID `0x1812` x1). Tidak ada perangkat bernama Mibro/XPAW005.

### Scan 02 (HP Bluetooth OFF)
- Perangkat baru muncul:
  - `Address`: `CE:90:6C:DD:C2:11`
  - `Name`: `XPAW005`
  - `RSSI`: `-100` dBm
  - `Service UUIDs` di advertising: tidak ada (`[]`)
  - `Manufacturer Specific Data`: Company ID `0xFFF0`, payload `ce906cddc211` (6 byte)

### Read-Only GATT Discovery (`CE:90:6C:DD:C2:11`)

| Handle | Level | UUID | Klasifikasi | Properties | Nilai Read-Only (SIG) |
|---|---|---|---|---|---|
| `0x0001` | Service | `00001800-0000-1000-8000-00805f9b34fb` | SIG-16bit (`0x1800` Generic Access) | — | — |
| `0x0002` | Char | `00002a00-0000-1000-8000-00805f9b34fb` | SIG-16bit (`0x2A00` Device Name) | `read` | `'XPAW005'` (`58504157303035`) |
| `0x0004` | Char | `00002a01-0000-1000-8000-00805f9b34fb` | SIG-16bit (`0x2A01` Appearance) | `read` | `0000` |
| `0x0006` | Char | `00002a04-0000-1000-8000-00805f9b34fb` | SIG-16bit (`0x2A04` PPCP) | `read` | *(tidak dibaca; belum di whitelist)* |
| `0x0008` | Service | `6e400001-b5a3-f393-e0a9-e50e24dcca9e` | Vendor-128bit (Nordic UART Service) | — | — |
| `0x0009` | Char | `6e400003-b5a3-f393-e0a9-e50e24dcca9e` | Vendor-128bit (NUS TX) | `notify` | CCCD `0x2902` di `0x000B` |
| `0x000C` | Char | `6e400002-b5a3-f393-e0a9-e50e24dcca9e` | Vendor-128bit (NUS RX) | `write-without-response` | *(tidak di-write)* |
| `0x0027` | Service | `0000fe59-0000-1000-8000-00805f9b34fb` | SIG-16bit (`0xFE59` Nordic Semiconductor ASA) | — | — |
| `0x0028` | Char | `8ec90001-f315-4f60-9fb8-838830daea50` | Vendor-128bit | `notify`, `write` | CCCD `0x2902` di `0x002A` *(tidak di-write)* |
| `0x002B` | Char | `8ec90002-f315-4f60-9fb8-838830daea50` | Vendor-128bit | `read`, `write-without-response` | *(tidak dibaca/di-write)* |
| `0x002D` | Char | `00000003-0000-1000-8000-00805f9b34fb` | SIG-16bit format (`0x0003`) | `notify`, `read`, `write` | CCCD `0x2902` di `0x002F` *(tidak dibaca/di-write)* |

## Interpretation

### Confirmed Findings (`[CONFIRMED]`)
- Setelah Bluetooth HP dimatikan, perangkat target memancarkan advertising BLE dengan Local Name / Device Name `XPAW005` (`58504157303035`), alamat `CE:90:6C:DD:C2:11`, dan Manufacturer Specific Data `0xFFF0` berisi 6 byte `ce906cddc211` yang identik dengan alamat MAC BLE-nya.
- Perangkat `XPAW005` mengekspose 3 GATT service ke klien BLE tidak ter-pair di Windows: Generic Access (`0x1800`), Nordic UART Service (`6e400001-b5a3-f393-e0a9-e50e24dcca9e`), dan service 16-bit Bluetooth SIG yang ditetapkan untuk Nordic Semiconductor ASA (`0xFE59`).
- Tidak ada standard Device Information Service (`0x180A`) atau Battery Service (`0x180F`) yang terekspos pada koneksi tidak ter-pair ini.

### Hypotheses (`[HYPOTHESIS]`)
- `H-001`: Nama BLE `XPAW005` adalah kode model internal untuk Mibro Watch X1 (konsisten dengan kemunculan tepat saat Bluetooth HP diputus; perlu verifikasi sekunder dari label box/manual/aplikasi resmi).
- `H-002`: Nordic UART Service (`6e400001-...`) kemungkinan merupakan kanal komunikasi protokol utama antara aplikasi `com.xiaoxun.xunoversea.mibrofit` dan jam (TX notify di `6e400003-...`, RX write-without-response di `6e400002-...`).
- `H-003`: Service `0xFE59` beserta karakteristik `8ec90001-...` dan `8ec90002-...` mengikuti pola UUID Nordic Secure DFU (OTA/firmware update). **DILARANG keras mengirim perintah `write` ke service ini.**
- `H-004`: Adanya UUID Nordic (`6e400001-...`, `0xFE59`) memberi petunjuk kemungkinan SDK/profil berbasis Nordic, namun **belum** membuktikan SoC fisik yang dipakai adalah Nordic (banyak vendor SoC BLE memakai ulang UUID NUS/DFU Nordic).

### Open Questions (`[OPEN QUESTION]`)
- Terdapat celah handle GATT cukup lebar antara `0x000C` (akhir NUS) dan `0x0027` (awal `0xFE59`). Service/atribut apa saja yang menempati handle `0x000D`–`0x0026` (mis. GATT `0x1801` yang disembunyikan Windows, atau service khusus setelah pairing/bonding)?
- Apa peran karakteristik `00000003-0000-1000-8000-00805f9b34fb` (`handle 0x002D`) di dalam service `0xFE59`, dan mengapa `8ec90002-...` memiliki properti `read`?
- Bagaimana format frame protokol di atas NUS (`6e400002` / `6e400003`) saat aplikasi Mibro Fit melakukan sync?

## Post-Check & Next Steps

- **SHA-256 Post-Check:** Diverifikasi ulang melalui unit test / checksum check bahwa file di `data/original/` tidak berubah.
- **Next Safe Action:**
  1. Konfirmasi kode model `XPAW005` pada boks/layar *About* jam Mibro X1 atau aplikasi Mibro Fit.
  2. Untuk melihat protokol di atas NUS (`6e400002`/`6e400003`) secara pasif tanpa mengirim perintah `write`, lanjutkan pengambilan `btsnoop_hci.log` dari HP Android (atau analisis statis pasif dari APK/sumber resmi bila tersedia).
