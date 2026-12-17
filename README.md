# JF-Clock (Joey Frank binary clock), Rev4

Wi-Fi binary clock: Raspberry Pi Pico WH + 10 WS2812B LEDs (4 hour bits, 6 minute bits),
DS3231 backup clock, DFPlayer Mini sound, USB or 1-cell LiPo power.

## Start here
| Path | What it is |
|---|---|
| `JF-Clock_template_rpi.kicad_pro` | Current design (Rev4). Open in KiCad 9. |
| `parts/`, `fp-lib-table`, `sym-lib-table` | Project libraries the design needs. Keep next to the project. |
| `jlcpcb/production_files/` | JLCPCB order files: Gerber zip, BOM, CPL (placement). |
| `jlcpcb/project.db` | LCSC part numbers for the KiCad "JLCPCB Tools" plugin. |
| `software/JoeyRTCPimplePinkBinaryClock_PicoW/` | MicroPython firmware. See its `SETUP_FROM_SCRATCH_GUIDE.md`. |
| `progress-images/` | Photos of built boards (Rev3). |
| `image/`, `resources/` | Board artwork. |
| `archive/` | Older designs and pre-Rev4 files. Not needed to build Rev4. |

## Revisions
- Rev3 (silk "JPC003 REV3", built Sep 2025): works on USB and battery, but the battery
  switch transistor footprint is reversed (charger is bypassed, charge LEDs don't work,
  battery runs the clock at ~3.5 V instead of 5 V) and the dimmer is on GP3 (no analog input).
- Rev4 (Dec 2026): fixes those, adds JLCPCB-fitted sockets for the Pico WH (J16/J17),
  moves the DS3231 to 3.3 V with I2C pull-ups, and swaps out-of-stock parts.

## Firmware quick start
1. `cd software/JoeyRTCPimplePinkBinaryClock_PicoW && make deps`
2. `cp config.example.py config.py`, then set Wi-Fi, `TIMEZONE_OFFSET`, `DIMMER_PIN` (26 on Rev4).
3. Hold BOOTSEL, plug USB into the Pico, `make install`, then `make monitor`.

Never share or commit `config.py`: it holds Wi-Fi credentials.
