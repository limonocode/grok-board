# Flashing and rollback

> Pre-alpha. Do not flash a board you cannot recover. Always back up first.

## 1. Full backup (16 MB)

```bash
esptool.py --chip esp32s3 --port <PORT> read_flash 0 0x1000000 backup-full.bin
sha256sum backup-full.bin > backup-full.bin.sha256
```

Keep the backup outside the repository. It contains your Wi-Fi credentials (NVS) — never publish it.

## 2. Install into the spare slot

Expected layout (firmware/partitions.csv, same as XiaoZhi 2.x on 16 MB boards): nvs 0x9000, otadata 0xd000, phy_init 0xf000, ota_0 0x20000 and ota_1 0x410000 (0x3f0000 = 4,128,768 bytes each), assets 0x800000 (8 MB). Check yours first:

```bash
esptool.py --chip esp32s3 --port <PORT> read_flash 0x8000 0xc00 partitions.bin
python $IDF_PATH/components/partition_table/gen_esp32part.py partitions.bin
```

Continue only if it matches. The app image must fit one slot (0x3f0000); the ESP-IDF build fails if it does not. Release binaries go into the slot that is not running, usually ota_1, so the current firmware in ota_0 stays as a fallback:

```bash
esptool.py --chip esp32s3 --port <PORT> write_flash 0x410000 grok-board-app.bin
python $IDF_PATH/components/app_update/otatool.py --port <PORT> switch_ota_partition --slot 1
```

Automatic rollback after a failed boot works only if the bootloader already on the board was built with CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE. Flashing only the app does not replace the bootloader, so on a board with a stock bootloader treat rollback as manual (below).

## 3. Roll back

- Automatic: a failed boot returns to the previous slot (rollback-enabled bootloader only).
- Manual, previous slot: `python $IDF_PATH/components/app_update/otatool.py --port <PORT> switch_ota_partition --slot 0`
- Manual, full restore:

```bash
esptool.py --chip esp32s3 --port <PORT> write_flash 0 backup-full.bin
```
