#!/usr/bin/env python3
"""Tiny non-interactive FluidNC serial helper.
Usage:
  fnc_serial.py [--port COM19] read <seconds>                 # just listen
  fnc_serial.py [--port COM19] cmd <seconds> "<line>" [...]   # send line(s), then listen
Opens serial @ 115200, toggles DTR/RTS low so it does NOT reset FluidNC.
"""
import argparse, os, sys, time, serial

DEFAULT_PORT = os.environ.get("FLUIDNC_PORT", "COM19")
DEFAULT_BAUD = 115200


def main():
    parser = argparse.ArgumentParser(description="Non-interactive FluidNC serial helper.")
    parser.add_argument("-p", "--port", default=DEFAULT_PORT, help=f"Serial port (default: {DEFAULT_PORT} or $FLUIDNC_PORT)")
    parser.add_argument("-b", "--baud", type=int, default=DEFAULT_BAUD, help=f"Baud rate (default: {DEFAULT_BAUD})")
    parser.add_argument("mode", choices=["read", "cmd"], help="read or cmd")
    parser.add_argument("secs", type=float, help="Seconds to listen")
    parser.add_argument("lines", nargs="*", help="Lines to send in cmd mode")
    args = parser.parse_args()

    s = serial.Serial()
    s.port = args.port
    s.baudrate = args.baud
    s.timeout = 0.1
    # Do NOT reset the ESP32 on open (keep DTR/RTS from yanking EN/IO0)
    s.dtr = False
    s.rts = False
    s.open()
    try:
        time.sleep(0.2)

        if args.mode == "cmd":
            for ln in args.lines:
                s.write((ln + "\n").encode())
                s.flush()
                time.sleep(0.15)

        end = time.time() + args.secs
        while time.time() < end:
            data = s.read(4096)
            if data:
                sys.stdout.write(data.decode("utf-8", "replace"))
                sys.stdout.flush()
    finally:
        s.close()


if __name__ == "__main__":
    main()
