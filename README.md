<img src="icon.png" width="96" align="right">

# Model Ship Bridge Console

**English** | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md)

A control console for a Raspberry Pi 5 model ship, styled after the bridge of a merchant ship or warship.
It replaces the old manual routine (join Wi-Fi → `ssh` → `sudo python3 …` → arrow keys) with a single button.

## Download
**Download `ModelShipController.exe` from [Releases](../../releases/latest).** It runs on Windows 10/11 and needs no installation and no Python.

> **First run:** enter the SSH and Wi-Fi passwords once in **Settings**. You can find them in the operating instructions. This repository does not contain them.
>
> Windows SmartScreen may warn you because the exe is not signed. Click "More info" → "Run anyway".

![DUSK](docs/screenshot_dusk.png)

| DAY | NIGHT (alarm active) |
|---|---|
| ![DAY](docs/screenshot_day.png) | ![NIGHT](docs/screenshot_night.png) |

## Quick start
1. Connect the cables and secure the battery as usual. Press the "―" side of the power switch, then wait about 30 s for the Pi to boot.
2. Open **ModelShipController.exe** and press **Connect & start**. The console then joins the Wi-Fi, connects over SSH and starts the boat program by itself.
3. When the status at the top turns green ("IN CONTROL"), you can drive the boat.
4. When you are done, press **Shut down Pi**. Wait until the 60 s countdown says it is safe, then switch the power off.

Tick **Simulation** to practise or give a demo without the boat.

## Screen layout
- **Engine order telegraph** offers STOP and FULL AHEAD. The motor can only be switched on or off, so ASTERN is greyed out.
  The blue lever shows your order and the triangle on the rim shows what the boat reports. If they disagree, the triangle flashes red and an alarm sounds.
- **Rudder angle indicator** shows PORT in red and STBD in green. The blue triangle is the ordered angle and the needle is the actual angle reported by the boat.
  To give a helm order, click or drag on the dial, or use the P35 … MID … S35 buttons.
- **System status** shows the link, the boat program, the engine, the watchdog and the Pi CPU temperature.
- **Alarms** flash red and sound until you acknowledge them with **ACK** or the A key.
- **DAY / DUSK / NIGHT** switch the colour palette. NIGHT uses dim amber that is easy on the eyes after dark.
- The interface language can be switched between 中文, 日本語 and English.

## Keyboard
| Key | Action |
|---|---|
| ↑ / ↓ | AHEAD / STOP |
| ← / → | Helm 5° port / starboard (the step can be changed in Settings) |
| M | Midships |
| Space / 0 / Esc | **Emergency stop** (STOP + MIDSHIPS) |
| A | Acknowledge alarms |

## Safety
If the boat hears nothing from the laptop for 1 s, it stops the propeller by itself. This covers Wi-Fi dropping out, the laptop going to sleep or the app crashing. The telegraph returns to STOP, and the propeller does **not** restart on its own.

## Before the first run on the water
- Test with the boat on a stand or with the propeller removed.
- If PORT and STBD are swapped compared with the real rudder, tick **Settings → Reverse rudder direction**.
- Set **Rudder at limit [deg]** to the measured rudder angle at the servo limit (0.5). The degrees on the indicator are only correct once this is set.

## Settings
In **Settings** you can change the Pi IP, user, passwords, Wi-Fi SSID, PWM chip and channel, motor GPIO, rudder scaling, trim and watchdog time.
They are saved in `config.json` next to the exe. Passwords are stored as plain text there, so do not share that file.

## Files
| File | Purpose |
|---|---|
| `boat_gui.py` | Console GUI (laptop side) |
| `boat_link.py` | Settings, Wi-Fi join, SSH and simulation links |
| `boat_agent.py` | Boat-side program. On each connect it is uploaded to `~/boat_gui/` on the Pi and started with sudo. It drives the hardware the same way as the original demo: motor on GPIO 17, rudder servo on `pwmchip0/pwm0` at 50 Hz |
| `make_icon.py` | Draws `icon.ico` / `icon.png` |

## Build
```
pip install paramiko pyinstaller pillow
build_exe.bat
```
To run from source: `python boat_gui.py` (needs paramiko).

## License
[MIT](LICENSE) © 2026 Denny Hsu
