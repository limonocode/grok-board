# Flashing and rollback

> Pre-alpha. Do not flash a board you cannot recover. Always back up first.

## 1. Full backup (16 MB)

```bash
esptool.py --chip esp32s3 --port <PORT> read_flash 0 0x1000000 backup-full.bin
sha256sum backup-full.bin > backup-full.bin.sha256
```

Keep the backup outside the repository. It contains your Wi-Fi credentials (NVS) — never publish it.

## 2. Install into the spare slot

Release binaries are flashed into the second app slot (`ota_1`, 0x410000) so the existing firmware in `ota_0` stays as a fallback; the bootloader rolls back automatically if the new app fails to confirm itself.

```bash
esptool.py --chip esp32s3 --port <PORT> write_flash 0x410000 grok-board-app.bin
# select ota_1 in otadata (script provided with the release)
```

## 3. Roll back

- Automatic: a failed boot returns to the previous slot.
- Manual, full restore:

```bash
esptool.py --chip esp32s3 --port <PORT> write_flash 0 backup-full.bin
```
