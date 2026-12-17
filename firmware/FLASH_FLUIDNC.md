# Flashing FluidNC onto the iCraft ESP32

> 🚨 **Call for help:** the bare config below runs motors + buttons only. The limit/home
> pins are already known (X `GPIO25` — often dead, Z `GPIO39`, Y none), but the **mat /
> material sensor** and **tool-depth sensor** still need tracing. Help map them — PR a
> sensor-enabled YAML to [`machines/`](machines/) or open an issue. Full map + details in
> the [main README](README.md#-call-for-community-help--contributions).

Replace the stock `Grbl_ESP32` firmware with **FluidNC v4.0.3** using `esptool`.
This was done on a real iCraft board (`ESP32-D0WD-V3`, 8 MB flash). FluidNC is
then configured with a YAML file — see
[`machines/icraft-bareboard-nohoming.yaml`](machines/icraft-bareboard-nohoming.yaml)
(no homing / no sensors — motors + buttons only, the factory motion tune).

> ⚠️ **This erases the stock firmware. Back it up first (Step 0) and keep a second
> hash-verified copy — it is the only way back.** Remove the blade holder, clear X/Y/Z
> travel, and **unplug the 24 V power brick (flash on USB-only)** before running
> `esptool` — stock firmware can auto-home on reset, and floating `GPIO23` during erase
> can energize standalone drivers if 24 V is connected. Reconnect 24 V before using the
> Wi-Fi AP or moving motors. You are responsible for what you flash to your own hardware.

## Requirements

```sh
pip install esptool pyserial xmodem
```

- A USB cable to the board. Note its serial port (Windows `COMx`; Linux/macOS
  `/dev/ttyUSB0` etc.). Examples below use `COM19` — substitute yours.
- The firmware images in [`fluidnc-firmware/v4.0.3-esp32/`](fluidnc-firmware/v4.0.3-esp32/).

Confirm the board responds (read-only):

```sh
python -m esptool --port COM19 chip-id
# expect: Chip type ... ESP32-D0WD-V3 ... and a MAC address
```

## Step 0 — Back up the stock firmware (do NOT skip)

```sh
python -m esptool --port COM19 --baud 921600 read-flash 0 ALL stock_backup.bin
```

This pulls the full 8 MB image. Keep it safe — it is your restore point.
If the machine still runs stock GRBL, also capture its settings from a GRBL
sender: run `$$` and save the output (steps/mm, rates, accel, etc.).

## Step 1–3 — Erase, Flash, and Verify (USB-only)

Run from the `firmware/` directory (paths point into `fluidnc-firmware/v4.0.3-esp32/`).

> **Note on `esptool` `v4.x` vs `v5.x` and `verify_flash`:** `esptool v4.x` uses
> underscore subcommands (`erase_flash`, `write_flash`, `verify_flash`) while `v5+`
> accepts hyphens. `v4.0.3-esp32/bootloader.bin` ships with a `4 MB / 80 MHz` header
> (`e9 03 02 2f`), whereas `write_flash` patches 33 bytes (size/freq + SHA) at `0x1000`.
> Pass `--after no_reset` and **identical** explicit `--flash-mode dio --flash-freq 40m --flash-size 8MB`
> flags (matching stock's conservative `40 MHz` DIO clock) on both write and verify so
> `verify_flash` does not report a false digest mismatch at `0x1000`:

```sh
python -m esptool --chip esp32 --port COM19 --baud 921600 \
  --before default-reset --after no-reset erase-flash

python -m esptool --chip esp32 --port COM19 --baud 921600 \
  --before no-reset --after no-reset write-flash -z \
  --flash-mode dio --flash-freq 40m --flash-size 8MB \
  0x1000   fluidnc-firmware/v4.0.3-esp32/bootloader.bin \
  0x8000   fluidnc-firmware/v4.0.3-esp32/partitions.bin \
  0xe000   fluidnc-firmware/v4.0.3-esp32/boot_app0.bin \
  0x10000  fluidnc-firmware/v4.0.3-esp32/firmware.bin \
  0x3d0000 fluidnc-firmware/v4.0.3-esp32/littlefs.bin

python -m esptool --chip esp32 --port COM19 --baud 921600 \
  --before no-reset --after hard-reset verify-flash \
  --flash-mode dio --flash-freq 40m --flash-size 8MB \
  0x1000   fluidnc-firmware/v4.0.3-esp32/bootloader.bin \
  0x8000   fluidnc-firmware/v4.0.3-esp32/partitions.bin \
  0xe000   fluidnc-firmware/v4.0.3-esp32/boot_app0.bin \
  0x10000  fluidnc-firmware/v4.0.3-esp32/firmware.bin \
  0x3d0000 fluidnc-firmware/v4.0.3-esp32/littlefs.bin
```

## Step 4 — Confirm it boots

Open a serial terminal at **115200 baud** (e.g. `fluidnc-firmware/tools/fnc_serial.py`,
or any terminal) and send `$I`. You should see:

```
[VER:4.0 FluidNC v4.0.3 (esp32-wifi) :]
[MSG:Machine: Default (Test Drive no I/O)]
```

It boots the default machine until you upload a config (next step).

## Step 5 — Upload the machine config

Send the YAML to the board's filesystem **overwriting `config.yaml`** (note that
`littlefs.bin` ships with a pre-populated `/config.yaml` for `Default (Test Drive no I/O)`,
so uploading under another filename still boots error-free into the wrong machine). For
production `MAIN-CUT-G2 V1.0` (`CMB01`, stock `v01–v10`), use
`machines/icraft-main-cut-g2-v10-fluidnc.yaml`.

**Over USB serial (no WiFi)** — uses XMODEM, avoiding any `192.168.0.1` LAN IP collision:

```sh
python fluidnc-firmware/tools/fnc_upload.py --port COM19 machines/icraft-main-cut-g2-v10-fluidnc.yaml config.yaml
# -> [MSG:INFO: Received NNNN bytes to file /littlefs/config.yaml]
```

**Or over WiFi:** Reconnect the 24 V brick (USB+WiFi can brown out on some hosts),
connect to the `FluidNC` AP at `192.168.0.1`, open the web UI, and upload as
`config.yaml`. *(If your home LAN already uses `192.168.0.x`, upload from a phone,
temporarily disconnect Ethernet, or use USB XMODEM above.)*

Then restart and verify a clean parse (in PowerShell, single-quote `'$Bye'` so `$Bye` is
not expanded as an empty variable):

```sh
python fluidnc-firmware/tools/fnc_serial.py --port COM19 cmd 9 '$Bye'
# look for: [MSG:INFO: Machine LOKLiK iCraft ...] and NO [MSG:ERR ...] lines
```

## Step 6 — (optional) Join your WiFi

Using `STA>AP` falls back to the `FluidNC` AP automatically if the router is unreachable:

```sh
python fluidnc-firmware/tools/fnc_serial.py --port COM19 cmd 4 '$Sta/SSID=YOURSSID' '$Sta/Password=YOURPASS' '$WiFi/Mode=STA>AP'
python fluidnc-firmware/tools/fnc_serial.py --port COM19 cmd 12 '$Bye'
# watch for: [MSG:INFO: Connected - IP is ...]
```

Then browse to that IP (or `http://fluidnc.local`) for the full web UI: jogging,
config editing, sending G-code.

## Bring-up

With motors wired, bring axes up **one at a time**: clear any alarm (`$X`), jog a
few mm, check direction, then calibrate steps/mm against a ruler before trusting
distances. Watch driver temperature.

## Restore the stock firmware (USB-only, verify before booting)

Keep the ESP32 in download mode (`--after no-reset`) during `write-flash` so stock
firmware cannot boot, auto-home, or mutate NVS before `verify-flash` completes:

```sh
python -m esptool --chip esp32 --port COM19 --baud 921600 \
  --before default-reset --after no-reset write-flash \
  --flash-mode dio --flash-freq 40m --flash-size 8MB 0x0 stock_backup.bin

python -m esptool --chip esp32 --port COM19 --baud 921600 \
  --before no-reset --after hard-reset verify-flash \
  --flash-mode dio --flash-freq 40m --flash-size 8MB 0x0 stock_backup.bin
```

## FluidNC YAML gotchas (learned the hard way)

- **No inline `#` comments after a value** — FluidNC's parser rejects them
  (`Expected a float/integer`). Put comments on their own lines only. ASCII only.
- `step_pin` / `direction_pin` live **inside** the `tmc_2209:` (or `stepstick:`)
  block, not directly under `motor0`.
- Invert a direction with a `:low` modifier on the pin
  (`direction_pin: gpio.32:low`) — there is no `direction_invert` key.
- Input-only pins (ESP32 GPIO34–39) have **no internal pull** — a control/limit
  pin there floats and can false-trigger; needs an external pull-up.

## Config schema note

YAML schema can change between FluidNC versions. These configs target **v4.0.3**.
Validate against the [FluidNC wiki](https://github.com/bdring/FluidNC/wiki) if you
flash a different release.
