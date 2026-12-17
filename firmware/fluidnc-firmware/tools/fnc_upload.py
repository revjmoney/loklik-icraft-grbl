#!/usr/bin/env python3
"""Upload a file to FluidNC LocalFS over USB serial via XMODEM.
Replicates fluidterm's $Xmodem/Receive flow. No WiFi needed.
Usage: fnc_upload.py [--port COM19] [--baud 115200] <localfile> <destname>
"""
import argparse, os, sys, time, serial
from xmodem import XMODEM

DEFAULT_PORT = os.environ.get("FLUIDNC_PORT", "COM19")
DEFAULT_BAUD = 115200


def main():
    parser = argparse.ArgumentParser(description="Upload a file to FluidNC LocalFS via XMODEM.")
    parser.add_argument("-p", "--port", default=DEFAULT_PORT, help=f"Serial port (default: {DEFAULT_PORT} or $FLUIDNC_PORT)")
    parser.add_argument("-b", "--baud", type=int, default=DEFAULT_BAUD, help=f"Baud rate (default: {DEFAULT_BAUD})")
    parser.add_argument("localfile", help="Path to local file to upload")
    parser.add_argument("destname", help="Destination filename on FluidNC LocalFS (e.g. config.yaml)")
    args = parser.parse_args()

    s = serial.Serial()
    s.port, s.baudrate, s.timeout = args.port, args.baud, 1
    s.dtr = False           # don't reset the ESP32 on open
    s.rts = False
    s.open()
    try:
        time.sleep(0.3)
        s.reset_input_buffer()

        # Put FluidNC into receive mode
        s.write(f"$Xmodem/Receive={args.destname}\n".encode())
        s.flush()
        time.sleep(0.4)

        def getc(size, timeout=1):
            s.timeout = timeout
            return s.read(size) or None

        def putc(data, timeout=1):
            return s.write(data) or None

        with open(args.localfile, "rb") as stream:
            modem = XMODEM(getc, putc, mode="xmodem")
            ok = modem.send(stream, retry=16, timeout=3)
        print("\nXMODEM send result:", "OK" if ok else "FAILED")

        # drain trailing messages
        s.timeout = 0.2
        end = time.time() + 3
        while time.time() < end:
            d = s.read(4096)
            if d:
                sys.stdout.write(d.decode("utf-8", "replace"))
                sys.stdout.flush()
    finally:
        s.close()

    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
