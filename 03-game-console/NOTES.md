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
- 2026-12-15: Steps 1 to 11 are filmed, so new steps go after step 11 and setup.sh's printed steps stay as they are. The screen and button test is step 12, downloaded with its own curl command instead of being added to setup.sh.
- 2026-12-15: `test-buttons.py` covers three of the five part tests in one go (screen, the screen's buttons, gamepad). It polls `read_button` and never uses `on_button_pressed`, so it doesn't depend on RPi.GPIO's edge detection. Camera and depth tests still to write.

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
- 2026-12-15, apt: every package setup.sh installs is in the Trixie arm64 package lists (Debian main plus archive.raspberrypi.com). Versions there today: python3 3.13.5, python3-numpy 2.2.4, python3-pil 11.1.0, python3-pygame 2.6.1, python3-spidev 3.6, python3-smbus2 0.4.3, python3-picamera2 0.3.39, zram-tools 0.3.7.
- 2026-12-15, PyPI: displayhatmini 0.0.2, qwstpad 0.0.1, st7789 1.0.1, onnxruntime 1.32.0. onnxruntime has a ready-built file for Python 3.13 on 64-bit ARM and only asks for numpy 1.21.6 or newer, so the pin to the system's numpy 2.2.4 holds.
- 2026-12-15, displayhatmini 0.0.2 source: buttons A 5, B 6, X 16, Y 24. LED red 17, green 27, blue 22. SPI port 0, chip select 1 (GPIO 7), data/command on GPIO 9, backlight 13, 60MHz, rotated 180. The screen doesn't use GPIO 8, and GPIO 9 is data/command, so the guide's table was changed from "SPI (7, 8, 9, 10, 11)".
  - `DisplayHATMini(buffer, backlight_pwm=False)`, where buffer is a 320x240 Pillow image (a numpy array works too). `display()`, `set_led(r, g, b)` from 0.0 to 1.0, `set_backlight(value)`, `read_button(pin)`, `on_button_pressed(callback)`.
  - It does `from ST7789 import ST7789`. st7789 1.0.1 renamed the module to lowercase but ships a small `ST7789.py` that still works, with a deprecation warning.
  - st7789 1.0.1 drives data/command and the backlight through gpiod and gpiodevice, not RPi.GPIO.
- 2026-12-15, qwstpad 0.0.1 source: default address 0x21 (others 0x23, 0x25, 0x27), opens `smbus2.SMBus(1)` itself. `QwSTPad().read_buttons()` returns a dict with the keys `U D L R A B X Y + -`. `set_led(1 to 4, state)`, `set_leds(bits)`, `clear_leds()`. The four LEDs start by showing the address.
- 2026-12-15, PiSugar S Plus, from https://docs.pisugar.com/docs/product-wiki/battery/pisugar-s-series: auto startup is a physical slide switch ("Auto startup switch"). With it on, SCL (GPIO 3) is held low while external power is connected, so I2C can't be used. "If you need to use Raspberry Pi's i2c-1 bus, please turn the auto switch to OFF." Pressing the PiSugar's button also pulls SCL low. No battery data ("does not support data communication"). 5000mAh, 5V 3A, pogo pins, four M2.5 screws.
- 2026-12-15, parts links and prices: not checked. thepihut.com and shop.pimoroni.com both refused automated requests (429).

- 2026-12-15, `test-buttons.py`: run on the laptop against stand-ins for the screen and gamepad. The drawing, the press tracking, the missing gamepad message and the tidy-up on ctrl+c all behave. Not yet run on the console.

## Still to check on the Pi

- `test-buttons.py` on the real console: the picture is the right way up, A and B draw on the same side as the real buttons, the gamepad drawing matches the gamepad, the screen's light and the gamepad's four lights come on, and the pictures a second figure (goes in Measured below)
- The Pi's `~/game-console/CLAUDE.md` was written by the first setup.sh, so it still says "SPI on 7, 8, 9, 10, 11". It gets replaced with confirmed facts after the tests anyway.
- RAM (Tigris thinks 8GB): `free -h`
- OS release, Python and library versions: in `~/game-console/setup-versions.txt` after setup.sh
- The RPi.GPIO build. displayhatmini asks pip for `RPi.GPIO`. The system's python3-rpi-lgpio doesn't count for pip, so pip compiles RPi.GPIO 0.7.1 (2022) into the venv, where it hides rpi-lgpio. Two things to watch in the filmed run:
  - Whether it compiles on Python 3.13. If the pip step dies here, the fix to try is `pip install --no-deps displayhatmini` plus `st7789`, with `sudo apt install python3-rpi-lgpio`.
  - Whether `on_button_pressed` works. RPi.GPIO's edge detection is known to fail on newer kernels (Project 02 hit this with blinkt). `read_button` should be fine.
- spidev: st7789 wants 3.6 or newer and the system has exactly 3.6, so pip shouldn't build one. PyPI has no ready-built spidev for this Pi, so if pip does decide to build it, that's why the step is slow.
- displayhatmini and qwstpad: read their source in the venv and compare with the notes above
- Where the PiSugar's auto startup switch is on the board, and how it's labelled
- Parts list links and prices, and the cradle's print settings
- setup.sh says "See troubleshooting.md" when pip or the load check fails, and `03-game-console/troubleshooting.md` doesn't exist yet. Write it from the real failures below.

## Commands that worked, in order

- 2026-12-15: Tigris ran `bash setup.sh` on the Pi (the first version on GitHub) and it finished. The output and `setup-versions.txt` haven't been copied here yet.

## Failures and fixes

(none yet)

## Measured

| What | Value | How |
|---|---|---|
| Screen full updates per second | | test 2 |
| Seconds per depth photo | | test 5 |
| Memory used by the game | | `free -h` while running |
