# Game Console build notes

Raw notes for writing the guide. Newest at the bottom of each section.

## Decisions

- 2026-12-15: Claude Code runs on the Pi (Pi 4), like Project 01, not on the laptop like Project 02.
- 2026-12-15: Hostname `game-console`, user `pi`. Repo folder `03-game-console/`, project folder `~/game-console` on the Pi.
- 2026-12-15: Raspberry Pi OS (64-bit), the desktop image, because that's what the filmed flash used. setup.sh switches it to boot to the terminal (`raspi-config nonint do_boot_behaviour B1`) to save memory. Earlier plan was Lite.
- 2026-12-15: setup.sh is downloaded with curl (like Project 02), not git clone.
- 2026-12-15: setup.sh writes a starter CLAUDE.md with the hardware marked NOT CONFIRMED YET. It's replaced with confirmed facts once the five tests pass. setup.sh never overwrites an existing CLAUDE.md.
- 2026-12-15: Auto-start service is installed and enabled by setup.sh. `ConditionPathExists` on game.py means it does nothing until the game exists. Stop it before running hardware scripts by hand: `sudo systemctl stop game-console`.
- 2026-12-15: The venv pip install is pinned to the system numpy version, so onnxruntime can't pull in a second numpy that picamera2 wasn't built against. Not yet tested on the Pi.
- 2026-12-15: Gamepad cradle STL is in the repo as `gamepad-cradle.stl`.

## Flashing (from the footage, 01-setting-pi.mov)

- Raspberry Pi Imager v2.0.12
- Device: Raspberry Pi 4
- OS: Raspberry Pi OS (64-bit), "A port of Debian Trixie with the Raspberry Pi Desktop", released 2026-12-12
- Hostname `game-console`, user `pi`, localisation London, SSH with password authentication, Raspberry Pi Connect off
- Write took about 3 minutes 45 seconds including verifying

## Screenshots

- `images/pi-imager-setup-1.png` to `-14.png` are Tigris's window screenshots (GAME-CONSOLE/SCREENSHOTS/pi-setup-1 to 14), copied unchanged except:
  - `-6` (user): the typed password was shown in plain text. Replaced with nine dots and the hidden-password eye icon, both taken from the Wi-Fi confirm field in `-8`.
  - `-8` (Wi-Fi, filled in): the real network name replaced by the inside of the same box from `-7`, which reads WIFI-NAME.
- The OS screen in the screenshots shows the 64-bit image released 2026-12-14. The footage flashed the one released 2026-12-12.
- `images/ssh-first-login.png` is Project 02's screenshot with `field-sampler` changed to `game-console`. Terminal letters were moved and copied from the screenshot itself; the window title was redrawn in SF Pro Bold. The host key fingerprint and address are still the Field Sampler's, which nobody will be able to tell.

## Checked from the laptop

- MiDaS v2.1 small ONNX: https://github.com/isl-org/MiDaS/releases/download/v2_1/model-small.onnx
  - 66,764,249 bytes
  - sha256 `2d8c6cb8f415229daf1eb041024208e2608c9f98e17c81cc7c6ecb449c56fd58`
- `bash -n setup.sh` passes. The script hasn't been run on a Pi yet.

## Still to check on the Pi

- RAM (Tigris thinks 8GB): `free -h`
- OS release, Python and library versions: in `~/game-console/setup-versions.txt` after setup.sh
- Whether every apt package in setup.sh exists on this OS release
- displayhatmini and qwstpad: read their source in the venv and compare pins, address and API with the hardware notes
- Whether the PiSugar S Plus auto power on setting is a switch, a pad or software
- Parts list links and prices, and the cradle's print settings

## Commands that worked, in order

(none run on the Pi yet)

## Failures and fixes

(none yet)

## Measured

| What | Value | How |
|---|---|---|
| Screen full updates per second | | test 2 |
| Seconds per depth photo | | test 5 |
| Memory used by the game | | `free -h` while running |
