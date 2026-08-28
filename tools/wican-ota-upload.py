#!/usr/bin/env python3
"""Upload an application image through WiCAN's multipart OTA endpoint."""

import argparse
import socket
import sys
import time
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Upload WiCAN firmware without curl multipart quirks"
    )
    parser.add_argument("firmware", type=Path)
    parser.add_argument("--host", default="192.168.80.1")
    parser.add_argument("--port", type=int, default=80)
    args = parser.parse_args()

    try:
        firmware = args.firmware.read_bytes()
    except OSError as exc:
        parser.error(str(exc))

    boundary = "----wican-ota-boundary-7MA4YWxkTrZu0gW"
    prefix = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="ota_file"; filename="{args.firmware.name}"\r\n'
        "Content-Type: application/octet-stream\r\n"
        "\r\n"
    ).encode()
    suffix = f"\r\n--{boundary}--\r\n".encode()
    content_length = len(prefix) + len(firmware) + len(suffix)
    headers = (
        "POST /upload/ota.bin HTTP/1.1\r\n"
        f"Host: {args.host}\r\n"
        f"Content-Type: multipart/form-data; boundary={boundary}\r\n"
        f"Content-Length: {content_length}\r\n"
        "Connection: close\r\n"
        "\r\n"
    ).encode()

    print(f"Connecting to {args.host}:{args.port}...")
    try:
        sock = socket.create_connection((args.host, args.port), timeout=15)
    except OSError as exc:
        print(f"Connection failed: {exc}", file=sys.stderr)
        return 2

    with sock:
        sock.settimeout(120)
        sock.sendall(headers)
        sock.sendall(prefix)
        sent = 0
        for offset in range(0, len(firmware), 4096):
            chunk = firmware[offset : offset + 4096]
            sock.sendall(chunk)
            sent += len(chunk)
            if sent % (256 * 1024) < 4096:
                print(f"Uploaded {sent}/{len(firmware)} bytes", flush=True)
            time.sleep(0.002)

        # WiCAN's legacy parser expects to read the closing multipart boundary
        # separately from the firmware bytes.
        time.sleep(0.1)
        sock.sendall(suffix)
        sock.shutdown(socket.SHUT_WR)

        response = bytearray()
        try:
            while True:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                response.extend(chunk)
        except socket.timeout:
            print("Timed out waiting for WiCAN's response.", file=sys.stderr)
            return 2

    text = response.decode("utf-8", errors="replace")
    print(text)
    if "File uploaded successfully" not in text:
        print("WiCAN did not confirm the update.", file=sys.stderr)
        return 1

    print("Update accepted. WiCAN should reboot now.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
