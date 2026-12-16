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
- 2026-12-15, later the same day: the guide's order changed so the tests come before Claude. Tigris agreed after I recommended it. Order now, with the depth test added on 2026-12-16: 9 setup script, 10 test the screen and buttons, 11 test the camera, 12 test the depth model, 13 install Claude Code, 14 start Claude. Nothing is refilmed, only cut in a different order: the "connect to the Pi again" moment now opens step 10. Notes above and below that say "step 12" for the button test or "step 13" for the camera test were written before the change.
- setup.sh's Done box still says "ssh back in and install Claude Code", which was true when it was filmed. The guide now tests first. Left alone so the printed output matches the footage.
- 2026-12-15: `troubleshooting.md` started, with the two real failures from today (GPIO 9 and the slow I2C clock wire).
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

- Whether the screen board's own light glows while a screen button is held, and the gamepad's four lights fill up during the test. Tigris hasn't said either way.
- The Pi's `~/game-console/CLAUDE.md` was written by the first setup.sh, so it still says "SPI on 7, 8, 9, 10, 11". It gets replaced with confirmed facts after the tests anyway.
- The RPi.GPIO build. displayhatmini asks pip for `RPi.GPIO`. The system's python3-rpi-lgpio doesn't count for pip, so pip compiles RPi.GPIO 0.7.1 (2022) into the venv, where it hides rpi-lgpio. Two things to watch in the filmed run:
  - Whether it compiles on Python 3.13. If the pip step dies here, the fix to try is `pip install --no-deps displayhatmini` plus `st7789`, with `sudo apt install python3-rpi-lgpio`.
  - Whether `on_button_pressed` works. RPi.GPIO's edge detection is known to fail on newer kernels (Project 02 hit this with blinkt). `read_button` should be fine.
- spidev: st7789 wants 3.6 or newer and the system has exactly 3.6, so pip shouldn't build one. PyPI has no ready-built spidev for this Pi, so if pip does decide to build it, that's why the step is slow.
- displayhatmini and qwstpad: read their source in the venv and compare with the notes above
- Where the PiSugar's auto startup switch is on the board, and how it's labelled
- Parts list links and prices, and the cradle's print settings

## Commands that worked, in order

- 2026-12-15: Tigris ran `bash setup.sh` on the Pi (the first version on GitHub) and it finished. `setup-versions.txt`:
  - Raspberry Pi 4 Model B Rev 1.5, Debian GNU/Linux 13 (trixie), kernel 6.18.65+rpt-rpi-v8, 7819MB RAM (the 8GB model)
  - Python 3.13.5, numpy 2.2.4, pillow 11.1.0, pygame 2.6.1, picamera2 0.3.39, onnxruntime 1.32.0, displayhatmini 0.0.2, qwstpad 0.0.1
- 2026-12-15: the GPIO 9 fix, run from the laptop over SSH: back up config.txt, append `[all]` and `dtoverlay=spi0-2cs,no_miso`, `sudo systemctl reboot`. The Pi was back about 40 seconds later.
- 2026-12-15: `timeout -s INT 8 venv/bin/python -u test-buttons.py` over SSH: `Screen:  on`, 23 full pictures a second, clean exit. Nobody was pressing buttons, and the picture on the screen hasn't been looked at yet.
- 2026-12-15: `rpicam-hello --list-cameras` finds `imx708_wide [4608x2592]`. That's the Camera Module 3 Wide, and the parts list links the standard one.
- `i2cdetect` lives in `/usr/sbin`. It's found in a normal SSH login, but not when a command is passed straight to `ssh`.

- 2026-12-15: step 12 passes on the real console. Tigris ran `venv/bin/python test-buttons.py` with the version now on GitHub and reports every button works: the four beside the screen and all ten on the gamepad.

- 2026-12-15: `test-camera.py` written (guide step 13): the screen as a viewfinder, A on the gamepad or beside the screen takes a 2304x1728 photo, saved as `test-photo.jpg`. Its camera code was run on the Pi without the screen, because the button test was using it: camera starts in 0.6 seconds, viewfinder frames are 240x320x3, a photo takes 0.5 seconds and is about 650KB, the viewfinder carries on afterwards, no temporary file is left behind. The frames were almost black (brightness 3, 1, 1 out of 255) and came at 16 a second, so the camera was facing the desk or the room was dark. Then the whole test ran with the screen for 12 seconds over SSH: `Camera:  imx708_wide`, `Gamepad: found`, 15 pictures a second on the viewfinder, clean exit. Nobody pressed A and nobody has looked at the picture yet, so which way up it is and whether the colours are right are still to check.
- 2026-12-15: Tigris asked for the camera's picture to be turned 90 degrees clockwise, so the camera sits on its side on the back of the console. `ROTATE = 90` is now the default in `test-camera.py`. The camera can only flip its own picture (half a turn), so for a quarter turn the test asks for a tall 240x320 picture and turns it with numpy, and turns the saved photo with Pillow. Checked on the Pi with a marked corner: the camera's top-left lands top-right on the screen and in the photo, which is clockwise. Saved photos are still 2304x1728 and take 0.7 seconds. The game will need the same turn.
- picamera2's format name "BGR888" gives red, green, blue in that order, which is what Pillow wants. "RGB888" gives them backwards.
- libcamera prints three warnings about `imx708_wide` having no static properties every time the camera starts. Harmless. The test sets `LIBCAMERA_LOG_LEVELS=*:ERROR` to hide them.

- A trap when checking the Pi over SSH: `pgrep -f test-buttons.py` matches the SSH command that contains those words, so it always says the test is running. Use `pgrep -a -x python` instead. This fooled me several times on 2026-12-15, and pausing "the test" once paused my own command.

- 2026-12-15: step 13 passes on the real console. Tigris ran `venv/bin/python test-camera.py` with `ROTATE = 90` and reports it's working great. Not asked one by one: mirroring, colours, and whether A was tried on both the gamepad and the screen.

- 2026-12-15: `test-depth.py` written: viewfinder, A runs MiDaS on the frame in a background thread while the screen counts up, then shows the depth picture (bright is near) and the seconds it took. B flips between photo and depth, A goes back. Saves the last depth picture as `test-depth.png`. Checked on the laptop only, against stand-ins for the screen, gamepad, camera and model: the button logic, the drawing and the tidy-up work. The Pi was off the network for a while (`game-console.local` didn't resolve), then came back.
- 2026-12-16: `test-depth.py` run on the Pi. Without the screen first: the model's input is named `0`, shape 1x3x256x256, output 1x256x256. Loading and one warm-up run takes 2.9 seconds the first time after a boot and 0.9 seconds after that. Eight runs on a made-up picture: 0.42 to 0.43 seconds each. A real camera frame: 0.44 seconds. Peak memory for the whole test program 203MB. Then the real test with the screen for 12 seconds over SSH: model, camera and gamepad all found, clean exit. Nobody pressed A, so the depth picture itself hasn't been looked at on the console.
- `timeout -s INT` sends the interrupt twice (to the program and to its group), which caught the depth test mid-tidy-up and left a traceback. The test's tidy-up now ignores a second ctrl+c. `test-buttons.py` and `test-camera.py` don't have that line.

- 2026-12-16: step 12 passes on the real console. Tigris ran `venv/bin/python test-depth.py` and confirms the depth picture looks right: the nearest thing comes out brightest and it lines up with the photo. That's all five part tests done (gamepad, screen, buttons, camera, depth). Next is the prompts that build the game.

## Failures and fixes

- 2026-12-15, step 12, `venv/bin/python test-buttons.py`: `Couldn't start the screen: (22, 'Invalid argument')`. The screen was seated properly.
  - The odd wording gives the source away. gpiod turns the kernel's "invalid argument" into a Python ValueError, which prints as `(22, 'Invalid argument')`. spidev and RPi.GPIO errors don't look like that. So the kernel refused a pin that st7789 1.0.1 asked gpiod for: data/command on GPIO 9, or the backlight on 13.
  - Confirmed on the Pi: asking gpiod for GPIO 9 gives `ValueError(22, 'Invalid argument')` and its line info says `used=True`. GPIO 13 is `used=False` and is handed over fine. GPIO 9 is SPI0's MISO pin, claimed since `raspi-config` turned SPI on, and this kernel won't hand a claimed pin to gpiod.
  - Kernel `6.18.65+rpt-rpi-v8`. `pinctrl get 7-13` before the fix: 7 and 8 are outputs held high (the two chip selects), `9: a0 pd | lo // GPIO9 = SPI0_MISO`, 10 is SPI0_MOSI, 11 is SPI0_SCLK, 12 and 13 are inputs. config.txt had `dtparam=i2c_arm=on` and `dtparam=spi=on`.
  - Fix chosen: `dtoverlay=spi0-2cs,no_miso` under `[all]` in `/boot/firmware/config.txt`, then a reboot, so SPI0 never claims GPIO 9. `dtoverlay -h spi0-2cs` on the Pi lists `no_miso`. setup.sh now adds the line in its SPI step. Confirmed 2026-12-15: after the reboot `pinctrl get 9` reads `GPIO9 = input`, `/dev/spidev0.0` and `/dev/spidev0.1` are both still there, and the test starts the screen with no error. The old config is saved on the Pi as `/boot/firmware/config.txt.before-spi-fix`.
  - Fallback if it doesn't: `st7789==0.0.4` in the venv, the version displayhatmini 0.0.2 was written for, which sets the pins through RPi.GPIO.
  - In the venv on the Pi: displayhatmini 0.0.2, st7789 1.0.1, gpiodevice 0.1.0, gpiod 2.2.0, spidev 3.6, RPi.GPIO 0.7.1 (so it did compile on Python 3.13), rpi-lgpio 0.6, lgpio 0.2.2.0, gpiozero 2.0.1. gpiochip0 is `pinctrl-bcm2711` with 58 lines.
  - The Pi's config.txt also has `dtoverlay=nospi10` on line 52. It's under `[pi5]` in the stock file, so it does nothing on a Pi 4.
  - The test's first error message blamed the screen's seating. That was wrong: a loose screen never raises an error, it just stays dark. The test now prints the full error.
- 2026-12-15, the gamepad isn't answering. `i2cdetect -y 1` shows an empty grid and the test says `Gamepad: not found`. The bus itself is healthy: SDA and SCL both read high and the scan takes 0.05 seconds, so the PiSugar's switch isn't holding the clock low. Nothing is connected at 0x21, so it's the cable or the socket. Not fixed yet.
  - Tigris's photo (IMG_6677) shows the cable in the gamepad's right-hand Qw/ST socket, with the other plug under the bottom edge of the screen board. Both look plugged in. A second full scan, a read-mode scan and direct reads at 0x21, 0x23, 0x25 and 0x27 all find nothing. `vcgencmd get_throttled` is 0x0. So it's the plug seating, the cable or the gamepad itself.
  - Still nothing after Tigris reseated it. More checks from the laptop, all pointing away from the Pi: with GPIO 2 and 3 switched to plain outputs the Pi can pull each wire low and it springs back high when released, so neither wire is shorted or stuck. Every bus was scanned (0, 1, 10, 20, 21, 22) and the gamepad isn't on any of them. Buses 10 and 22 show the camera. Software can't go further. What's left is physical: the plug under the screen board (hard to push home with the Pi, cradle and camera ribbon in the way), the cable, or the gamepad.
  - No ID chip from the screen board shows up either (`/proc/device-tree/hat` doesn't exist, bus 0 is empty). Not known whether the Display HAT Mini has one.
  - FOUND, and the notes above blamed the wrong thing. The gamepad, its cable and both sockets are fine. The I2C clock wire (SCL, GPIO 3) is slow to rise. Measured by pulling each wire low, letting go and timing how long it takes to read high again: SDA about 3 microseconds (as fast as the test can see), SCL about 44 microseconds, six runs each, very consistent. At the default 100,000Hz the clock only gets 5 microseconds to rise, so no device can follow it.
  - The clue was the error number. The library failed with `OSError(5, 'Input/output error')` at every address. A device that simply isn't there gives error 121 (no acknowledgement). Error 5 means the bus itself misbehaved.
  - Proof: with the bus slowed down (`sudo dtparam i2c_arm_baudrate=N`, then unbind and bind `fe804000.i2c` under `/sys/bus/platform/drivers/i2c-bcm2835/`), `i2cdetect -y 1` finds nothing at 100,000 or 50,000Hz and finds `21` at 20,000, 10,000 and 5,000Hz.
  - Something on SCL is adding roughly 30 nanofarads. The only other thing touching GPIO 3 is the PiSugar S Plus, which uses that pin for its button and auto startup. Not yet proven to be the PiSugar: the test is to take it off, or flip its auto startup switch, and time the wire again.
  - The built-in I2C controller is too fussy to rely on with this wire. Clean sweep, 20 tries each (write / the library's combined read / a read split into two transfers): 100,000Hz 0, 0, 0. 30,000Hz 19, 0, 20. 20,000Hz 20, 0, 20. 17,000, 15,000 and 13,000Hz all 20. 10,000 and 5,000Hz 20, 0, 20. So the read the qwstpad library uses only works between about 13,000 and 17,000Hz. Too narrow to put in a guide.
  - Software I2C on the same two pins works every time, because it waits for the clock wire to actually rise. Runtime test: unbind `fe804000.i2c`, then `sudo dtoverlay i2c-gpio bus=1 i2c_gpio_sda=2 i2c_gpio_scl=3 i2c_gpio_delay_us=50`. With delay 2 (the default) nothing answers. With 20, 50, 100 and 200 every write and read passes, 100 of 100. At 50 the unmodified library gets 1000 of 1000 reads at 6.8ms each, and the bus is still `/dev/i2c-1`, so `QwSTPad()` and `i2cdetect -y 1` work unchanged. Read times: 3.8ms at delay 20, 6.8ms at 50, 11.6ms at 100.
  - Why the default delay fails: the Pi counts the wire as high at a lower voltage than the gamepad's chip does, so the Pi moves on before the gamepad has seen the clock go high. The extra delay gives it time.
  - Tigris checked: the PiSugar's auto startup switch is off, and power goes into the Pi's own USB-C port, not the PiSugar. SCL timed again with that confirmed: still 44 to 45 microseconds. So the switch doesn't remove the load.
  - Permanent fix, on the Pi and in setup.sh: under `[all]` in config.txt, `dtparam=i2c_arm=off` and `dtoverlay=i2c-gpio,bus=1,i2c_gpio_sda=2,i2c_gpio_scl=3,i2c_gpio_delay_us=50`. The earlier `dtparam=i2c_arm=on` line stays, and the later `off` wins. Confirmed after a reboot: `/dev/i2c-1` exists, `i2cdetect -y 1` shows `21`, the unmodified library gets 1000 of 1000 reads at 6.8ms each, `test-buttons.py` prints `Gamepad: found`, and the screen and camera still work. The config from before this change is saved on the Pi as `/boot/firmware/config.txt.before-i2c-fix`.
  - Still not proven that the PiSugar is what loads the wire. The test is to time SCL with the PiSugar off, and with the gamepad unplugged.
  - What I got wrong earlier: "both wires read high and can be pulled low" only shows the wires aren't stuck. It says nothing about how fast they move.
- 2026-12-15: `sudo` asked for a password in one SSH session and not in an earlier one. On this OS release sudo may only skip the password for a while after you've typed it once. Worth knowing for anything the game or its service runs with sudo.
- 2026-12-15, from the same photo, the test on the real console: picture the right way up, A and B on the left next to the real A and B, X and Y on the right, all four turn green, 22 pictures a second. The real gamepad has minus and plus at the bottom centre under its four lights, and the two Qw/ST sockets at the top, so the drawing was changed to match (it had minus and plus at the top).
- 2026-12-15: pinout.xyz also lists GPIO 25 as "LCD TE" (tear effect) on the Display HAT Mini. displayhatmini 0.0.2 doesn't use it.

## Measured

| What | Value | How |
|---|---|---|
| Screen full updates per second | 23 | `test-buttons.py`, 8 seconds, includes drawing the picture with Pillow |
| Seconds per depth photo | 0.42 | `test-depth.py`, MiDaS v2.1 small at 256x256, onnxruntime 1.32.0 on all four cores |
| Depth model ready after starting | 2.9s cold, 0.9s warm | `test-depth.py`, includes one warm-up run |
| One full photo, 2304x1728 | 0.5s | `test-camera.py`'s take_photo, includes switching the camera's mode and back |
| One read of all the gamepad's buttons | 6.8ms | 1000 reads through qwstpad on software I2C, delay 50 |
| Memory used by the game | | `free -h` while running. Idle after boot: 319MB used of 7.6GB. The depth test alone peaks at 203MB |
