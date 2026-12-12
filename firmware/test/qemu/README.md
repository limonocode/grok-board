# Full firmware in Espressif QEMU (pending)

- Emulator: Espressif QEMU fork, target esp32s3 (`idf.py qemu`, ESP-IDF 5.x+).
- Display: QEMU has no GC9A01. The UI is built against an LVGL display driver interface; under QEMU it uses the virtual RGB panel (`esp_lcd_qemu_rgb` from idf-extra-components), headless with `screendump` for snapshots.
- Audio and Wi-Fi are stubbed in QEMU (no I2S, no radio): network goes through QEMU's emulated Ethernet (OpenCores), audio through a file-backed codec stub.
- Wokwi: ESP32-S3 is supported, GC9A01 is not in the official parts list (there is an open request), so Wokwi runs use an ILI9341 stand-in or the same display stub.
