# Machine definitions

Everything you need to rebuild, repair, or convert a LOKLiK iCraft — derived from
the factory firmware source.

---

## 🚨 Call for Community Help & Contributions

The core motion system works — **this project now needs your help to map the rest of the hardware.**

**What we already know** (reverse-engineered from the factory `Grbl_Esp32` source, `src/Device/SJMachine.h`):

| Function | Pin | Status |
|---|---|---|
| X limit / home | `GPIO25` | Known — **active-HIGH with pull-up** (`gpio.25:pu`) on `MAIN-CUT-G2 V1.0` (`v01–v10`), overriding 2023 `CRAFTER_1` (`LIMIT_TOUCH = 0`); verified live (`clear -> Pn:X -> +3 mm clear`, `$HX`). Note: IR sensor is commonly dead on damaged units — verify in `?` before homing. |
| Z limit | `GPIO39` | Known (input-only) — **active-LOW lower-zone optical flag** (`gpio.39:low`) on single-clamp `MAIN-CUT-G2 V1.0`, active across the entire cutting zone and clear above (`$HZ` verified with `pulloff_mm: 0.300`; keep Z `hard_limits` and `soft_limits` `false`). |
| Y limit | — | Factory has none (Y is continuous material feed). |
| Power button | `GPIO13` | Front-panel Power button (`OneButton`, `>800 ms` drops `GPIO15` after `5 s` startup lockout) — not Cycle Start. |
| Pause / Play / Load-Unload | `GPIO36` | Input-only ADC1 **3-button analog resistor ladder** (`FV:10` windows: Pause `0..19`, Play `501..1199`, Load/Unload `1501..2199`); do not map as a digital `feed_hold_pin`. |
| Optical mark eye (RX / TX) | `GPIO35` / `GPIO22` | `GPIO35` = analog photodiode (`analogRead`); on `MAIN-CUT-G2 V1.0`, **`GPIO22`** is reclaimed from `CRAFTER_1` `TMC_UART_TX` to drive the blue illuminator LED (`XUN1`). |
| 5th status LED | `GPIO21` | Reclaimed from `CRAFTER_1` `TMC_UART_RX` on `MAIN-CUT-G2 V1.0`. |
| Mat / paper switch (`PIN_PAPER`) | `GPIO26` | Configured `INPUT_PULLDOWN` in `FV:10`, but a full IROM scan (`0x400d0018..0x401a9104`) finds **zero** `digitalRead(26)`/`analogRead(26)` calls (`SV` bit 3 reads `GPIO12` paper LED; `Pn:P` returns constant `0`). Reference `MAIN-CUT-G2 V1.0` `board.jpg` shows 6 populated perimeter headers (`KEY`, `Z` FPC, `PWR`, `X`, `LIM`, `Y`) with no dedicated mat-sensor header; physical spare pins inside the 15-pin `Z` FPC remain untraced. |

These are mapped **but disabled** in the configs here (`must_home: false`, `hard_limits: false`) for safe bring-up — not because they're unknown.

**What we still need — this is where you come in:**
- **Mat / material-presence sensor** and **tool-depth sensor** — not in the factory pin list; trace them with a multimeter / logic analyzer.
- **Confirm or repair the X IR home sensor** so X homing can be re-enabled.
- Any other limit / sensor inputs on your specific iCraft revision.

**How to help:** trace a sensor back to its GPIO → add a sensor-enabled YAML to this `machines/` folder via PR → or open an issue with what you find.

---

| File | What it is |
|---|---|
| [`icraft-pinmap-and-tune.md`](icraft-pinmap-and-tune.md) | The factory pin map, TMC2209 settings, and motion tune (steps/mm, rates, accel, homing) pulled from `src/Device/SJMachine.h`. Includes the equivalent grbl `$$` settings. |
| [`icraft-main-cut-g2-v10-fluidnc.yaml`](icraft-main-cut-g2-v10-fluidnc.yaml) | **Live-verified FluidNC v4.0.3 config for production `MAIN-CUT-G2 V1.0` (`CMB01`, stock `v01–v10`).** `standard_stepper:` (standalone 32 µsteps), real-mm `318.570 / 320.910 / 1607.450`, and working `$HZ` / `$HX` / `$H` homing (`gpio.25:pu`, `gpio.39:low`). |
| [`icraft-bareboard-nohoming.yaml`](icraft-bareboard-nohoming.yaml) | **FluidNC config tested on a real iCraft board (v4.0.3).** 2023 `CRAFTER_1` (`SJMachine.h`) 16-µstep tune (`160 / 188.4 / 90`), `tmc_2209` on `GPIO21/22`, no homing / no sensors. See [`../FLASH_FLUIDNC.md`](../FLASH_FLUIDNC.md). |
| [`icraft-fluidnc-config.yaml`](icraft-fluidnc-config.yaml) | Earlier **FluidNC** config reproducing the factory tune (reference). Note: uses `I2S_static` and `r_sense 0.110`; the bare-board file above corrects these to `RMT` / `0.100` after on-hardware testing. |
| [`marlin-cutter-config.md`](marlin-cutter-config.md) | Notes for running the machine on **Marlin** (e.g. a Creality 4.2.7 / STM32 board). |
| [`diy-esp32-tb6600-fluidnc-config.yaml`](diy-esp32-tb6600-fluidnc-config.yaml) | FluidNC config for a **bare ESP32 + TB6600** external-driver build (3-axis). |
| [`diy-esp32-tb6600-wiring.md`](diy-esp32-tb6600-wiring.md) | Common-anode ESP32→TB6600 wiring, pin map, and bring-up steps. |

## Which firmware should I use?

| Route | Board | Firmware | Notes |
|---|---|---|---|
| Stay stock-but-unlocked | the iCraft's own ESP32 | this repo's Grbl_ESP32 | flash a clean image, talk G-code |
| Upgrade | the iCraft's own ESP32 | **FluidNC** | YAML config, no recompile; flash [`../fluidnc-firmware/`](../fluidnc-firmware/) + use `icraft-bareboard-nohoming.yaml` ([guide](../FLASH_FLUIDNC.md)) |
| Reuse a printer board | Creality 4.2.7 (**STM32**) | **Marlin** | FluidNC will NOT run on STM32 |
| PC-based | breakout board | Mach3/grbl | older; overkill for a cutter |

> The factory machine names are `LOKLIK_CRAFTER_1` (in source) and
> `LOKLIK_CRAFTER_2` (in the FlashTool path); both ship as the **iCraft**.
