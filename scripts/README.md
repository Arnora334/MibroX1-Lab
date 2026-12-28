# scripts

Simpan skrip Python analisis (read-only terhadap input biner) dan unit test di folder ini.
Gunakan skill `python-binary-analysis` saat menulis skrip baru dan `code-review` sebelum mengandalkan hasilnya.

## Daftar Skrip & Unit Test

- `ble_scan.py` & `ble_gatt_read.py` — Pemindaian pasif BLE advertising dan enumerasi GATT read-only (tanpa operasi `write`), diuji oleh `test_ble_scripts.py`.
- `inspect_binary.py` & `parse_onmicro_dfu.py` — Inspeksi biner read-only (`SHA-256`, entropi, magic header) dan parser paket OnMicro HS6621 DFU (`firmware.dat` + `CRC16-CCITT`), diuji oleh `test_binary_tools.py`.
- `parse_dial.py` — Parser, ekstraktor PNG (`RGB565` LE + `8-bit indexed`), perender preview `360×360`, dan *bit-exact repacker* untuk format watchface `*_2_dial.bin`.
- `build_tva_dial.py` — Generator watchface kustom **TVA Loki (`360×360`)** versi statis (`tva_loki_2_dial.bin`) maupun kandidat animasi *sprite-strip* `--animated` (`tva_loki_anim_2_dial.bin` + preview GIF), diuji oleh `test_dial_tools.py`.
