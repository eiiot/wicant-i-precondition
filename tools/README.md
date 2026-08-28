# Tools

## WiCAN OTA uploader

`wican-ota-upload.py` uploads a built application image to WiCAN's HTTP OTA
endpoint. It avoids multipart framing behavior in some `curl` versions that can
leave older WiCAN firmware waiting indefinitely for the closing boundary.

Use the application image for your hardware (`wican-fw_obd_*.bin` for the
WiCAN-OBD/v300), not the bootloader, partition table, or OTA data image.

```sh
python3 tools/wican-ota-upload.py path/to/wican-fw_obd_VERSION.bin --host 192.168.80.1
```

The command exits successfully only after WiCAN returns `File uploaded
successfully`. Keep the device powered until it reboots.
