# Build a handheld console that turns real places into game worlds

<!-- photo: game-console-hero.jpg, the finished console held in two hands, a captured room on the screen -->

**A camera that makes places.**

For this third project, we're building a small handheld games console with a camera on the back. Point it at a room and press a button, and that room becomes a level you can walk around in. Point it at your friends, and they become little characters who live there.

It's a bit like a Game Boy, but it's also a diary: a way to keep the places and people in your life, and walk back into them later.

Everything happens on the console itself. Photos of your home and your friends never leave it, and it doesn't need the internet to play.

<!-- check: final parts total once the list below is confirmed -->
**Parts cost:** around £150  
**Build time:** about 90 minutes to get to Claude, most of it waiting while the Pi installs things.

### Claude Code runs on the Pi again

In Project 02, the Pi Zero only had 512MB of memory, so Claude Code ran on your laptop. This project goes back to a Raspberry Pi 4, like Project 01, so Claude Code runs on the Pi itself. Your laptop is just the keyboard and screen you type into it with.

Thanks to Anthropic, the team behind [Claude](http://clau.de/tigrisli), for sponsoring this series and supporting these open-source projects! <3

## What you need

<!-- photo: parts.jpg, every part on the cutting mat, each one labelled -->

### Parts

<!-- check: every link and price below. They're a first draft, not what was actually bought. -->

- [Raspberry Pi 4 Model B](https://thepihut.com/products/raspberry-pi-4-model-b?variant=20064052674622) (4GB or more recommended): £55+
- [Pimoroni Display HAT Mini](https://shop.pimoroni.com/products/display-hat-mini) (a 2.0" 320×240 screen with four buttons and an RGB light): £20
- [Pimoroni Qw/ST Pad](https://shop.pimoroni.com/products/qwst-pad) (a little gamepad: d-pad, A, B, X, Y, plus and minus): £8
- [Qw/ST cable](https://shop.pimoroni.com/products/jst-sh-cable-qwiic-stemma-qt-compatible) (a short four-wire cable, to plug the gamepad into the screen): £1
- [Raspberry Pi Camera Module 3](https://thepihut.com/products/raspberry-pi-camera-module-3?variant=42305752039619): £25
- [PiSugar S Plus](https://www.pisugar.com/) (a battery board that sits under the Pi, so the console runs without a cable): £35
- A 3D printed cradle that holds the gamepad below the screen: [gamepad-cradle.stl](gamepad-cradle.stl)
- microSD card, 32GB or bigger: £15
- [USB-C power supply](https://thepihut.com/products/raspberry-pi-psu-uk?variant=20064070303806) (5V/3A): £8

**Nothing is soldered.** Every part plugs in, so you can take it apart and use the pieces for something else.

### On your laptop

- [Raspberry Pi Imager](https://www.raspberrypi.com/software/)
- An SD card reader
- A terminal. On macOS, press ⌘+Space and search for `Terminal`. On Windows, open the Start menu and search for `PowerShell`.

### Account

- A paid Claude plan (Pro or above)

## How the parts fit together

<!-- photo: whole-device.jpg, the finished console from the front, screen above the gamepad -->

The Display HAT Mini sits on the Pi's GPIO header. The gamepad plugs into the HAT with the Qw/ST cable, the camera plugs into the Pi's camera connector, and the battery board sits underneath.

Here's what each part uses. GPIO numbers in this guide use **BCM numbering**, rather than physical header positions:

<!-- check: the light's three pins. Everything else in this table is confirmed by the test in step 10 passing on the real console. -->

| Part | How it connects | Pins | Address |
|---|---|---|---|
| Display HAT Mini screen | onto the GPIO header | SPI (data 10, clock 11, chip select 7), data/command on 9, backlight on 13 | – |
| Display HAT Mini buttons | on the HAT | A 5, B 6, X 16, Y 24 | – |
| Display HAT Mini light | on the HAT | red 17, green 27, blue 22 | – |
| Qw/ST Pad | Qw/ST cable into the HAT's Qw/ST socket | I2C (2, 3) | 0x21 |
| Camera Module 3 | ribbon cable into the camera connector | – | – |
| PiSugar S Plus | under the Pi | 5V and GND | – |

The battery can't tell the Pi how full it is, so the console won't show a battery level.

---

## 1. Flash the SD card

Download [Raspberry Pi Imager](https://www.raspberrypi.com/software/).

**Device:** choose Raspberry Pi 4.

**OS:** choose **Raspberry Pi OS (64-bit)**, the first one in the list.

It comes with a desktop, but the console never shows it. It draws straight to its own little screen, so the setup script in step 9 switches the desktop off to leave more memory for the depth model.

**Storage:** choose your SD card.

**Hostname:** type `game-console`.

**Localisation:** choose your capital city. Imager fills in the time zone and keyboard layout for you.

**User:** type the username `pi` and a password you'll remember.

**Wi-Fi:** type your network name and password. This guide uses Wi-Fi to connect your laptop to the Pi.

**Remote access:** turn on **Enable SSH**, then choose **Use password authentication**.

**Raspberry Pi Connect:** leave this switched off. You'll connect over SSH instead.

**Write:** check the summary, click **WRITE**, then **I UNDERSTAND, ERASE AND WRITE**. When you see **Write complete!**, click **FINISH** and take out the SD card. Allow about 10 minutes.

![Pi Imager device screen with Raspberry Pi 4 selected](images/pi-imager-setup-1.png)

![Pi Imager operating system screen with Raspberry Pi OS (64-bit) selected](images/pi-imager-setup-2.png)

![Pi Imager storage screen with the SD card selected](images/pi-imager-setup-3.png)

![Pi Imager hostname screen with game-console typed in](images/pi-imager-setup-4.png)

![Pi Imager localisation screen with London selected](images/pi-imager-setup-5.png)

![Pi Imager user screen with the username pi and the password hidden](images/pi-imager-setup-6.png)

![Pi Imager Wi-Fi screen with the network name typed in and the password still empty](images/pi-imager-setup-7.png)

![Pi Imager Wi-Fi screen with the network name and both password fields filled in](images/pi-imager-setup-8.png)

![Pi Imager SSH screen with SSH on and password authentication selected](images/pi-imager-setup-9.png)

![Pi Imager Raspberry Pi Connect screen with the switch off](images/pi-imager-setup-10.png)

![Pi Imager summary screen listing Raspberry Pi 4 and Raspberry Pi OS (64-bit)](images/pi-imager-setup-11.png)

![Pi Imager warning that all data on the SD card will be erased](images/pi-imager-setup-12.png)

![Pi Imager writing to the SD card with a progress bar](images/pi-imager-setup-13.png)

![Pi Imager write complete screen with the FINISH button](images/pi-imager-setup-14.png)

## 2. Print the cradle

<!-- photo: cradle.jpg, the printed cradle on its own, and with the gamepad in it -->

The cradle holds the gamepad just below the screen, so the console feels like one thing in your hands. Download [gamepad-cradle.stl](gamepad-cradle.stl) and print it.

<!-- check: the print settings you used (material, layer height, infill, supports) -->

No 3D printer? Many libraries and makerspaces have one, or you can skip the cradle and hold the gamepad on its cable for now. Everything still works.

## 3. Connect the camera

<!-- photo: connect-camera.jpg, the ribbon going into the Pi's camera connector -->

Do this first. Once the screen is on, the connector is harder to reach.

1. Lift the black clip on the Pi's camera connector. It's the one marked **CAMERA**, between the HDMI ports and the headphone jack.
2. Slide the ribbon in with the blue tab facing the headphone jack.
3. Press the clip down.

Give the ribbon a gentle tug. If it slides out, lift the clip and try again.

## 4. Fit the battery

<!-- photo: pisugar-under-pi.jpg, the PiSugar S Plus screwed under the Pi -->

Keep the battery switched **off** while you build.

1. Line the PiSugar up under the Pi, so its pins press against the underside of the Pi's GPIO header.
2. Screw them together with the standoffs that came with it.

**Slide the PiSugar's auto startup switch to off.** It's a small slide switch on the board. With it on, the PiSugar takes over one of the gamepad's two I2C pins whenever its charger is plugged in, and the gamepad stops working.

<!-- check: where the auto startup switch is on your board and how it's labelled, and add a close-up photo of it. PiSugar's docs confirm it's a slide switch, but not where it sits. -->

## 5. Fit the screen

<!-- photo: screen-on-pi.jpg, the Display HAT Mini pressed onto the GPIO header -->

Press the Display HAT Mini onto the Pi's GPIO header until it sits flat, with the screen facing up.

Check the alignment from the side as well as from above. It's easy to fit a board one row out, and every pin should be in a hole.

## 6. Plug in the gamepad

<!-- photo: qwst-cable.jpg, the Qw/ST cable going from the HAT's socket to the gamepad -->

1. Plug one end of the Qw/ST cable into the small socket on the Display HAT Mini.
2. Plug the other end into either socket on the gamepad.
3. Sit the gamepad in its cradle, below the screen.

The plugs only go in one way round. If one won't go in, turn it over rather than pushing harder.

## 7. Power on

<!-- photo: sd-card.jpg, the SD card going into the Pi -->

1. Insert the SD card into the Pi.
2. Plug in the USB-C power supply, or switch the battery on.
3. Wait about 3 minutes for the first boot.

The screen stays dark for now, because nothing has been drawn on it yet. Check that the red light on the Pi is on and the green one flickers.

<!-- photo: power-on.jpg, the console with power in and the Pi's lights on -->

## 8. Connect from your laptop

Put your laptop on the same Wi-Fi as the Pi, then open a terminal and run:

```bash
ssh pi@game-console.local
```

The first time, it asks if you want to continue connecting. Type `yes` and press enter.

Type your password and press enter. Nothing shows while you type it.

![Terminal showing the first SSH connection, the host key question answered yes, and the password prompt](images/ssh-first-login.png)

When it works, your prompt says `pi@game-console`. Anything you type now runs on the Pi.

## 9. Run the setup script

Download the setup script:

```bash
curl -fsSL https://raw.githubusercontent.com/tigrisli/curious-machines/main/03-game-console/setup.sh -o setup.sh
```

You can read it first with `less setup.sh`. Press `q` to leave. Then run it:

```bash
bash setup.sh
```

<!-- screenshot setup-start.png: bash setup.sh typed in, and the first lines it prints -->

Allow about 15 minutes. Every step prints one line saying what it's doing, so you can follow along. Here's what it does:

1. **Checks your Pi** is a 64-bit Pi and prints how much memory it has.
2. **Updates the system.** This is the slow part, and it can sit quietly for a few minutes. That's normal, so don't close the terminal.
3. **Installs the basics** for making a Python environment and scanning for the gamepad.
4. **Turns on SPI and I2C.** The screen talks over SPI and the gamepad over I2C. Both are off on a fresh Pi. It also adds two settings these parts need, so the screen and the gamepad work with the battery board fitted.
5. **Starts the Pi in the terminal** instead of the desktop, so the desktop doesn't use up memory.
6. **Lets your user reach the hardware.**
7. **Installs the camera, maths, image and drawing libraries** that come with Raspberry Pi OS.
8. **Makes the project folder**, `~/game-console`, with its own Python environment inside.
9. **Installs the screen, gamepad and depth model libraries** into that environment.
10. **Downloads the depth model**, about 66MB. This is what guesses how far away everything in a photo is. It's downloaded once, so the console never needs the internet after this.
11. **Checks everything loads**, and lists each library with its version.
12. **Writes `CLAUDE.md`**, the notes Claude reads when it starts in the project folder.
13. **Turns on auto-start**, so the game starts by itself every time the console is switched on. It does nothing until the game exists.
14. **Saves the versions** of everything to `~/game-console/setup-versions.txt`.

<!-- screenshot setup-checks.png: the "Checking everything loads" step, listing each library and the depth model -->

If it stops with a red line, read what it says, fix that, and run `bash setup.sh` again. It's safe to run as many times as you need. Anything already done is checked and skipped.

**When it says Done**, it tells you whether the Pi needs a reboot. On a fresh Pi it will, because SPI, I2C and the switch to the terminal only take effect after a restart:

<!-- screenshot setup-done.png: the Done box, with the reboot reasons listed -->

```bash
sudo reboot
```

Your terminal disconnects and may say `Connection closed` or `Broken pipe`. That's normal. The Pi is restarting, and your terminal is back on your laptop. Give it about 30 seconds.

## 10. Test the screen and buttons

<!-- photo: test-buttons.jpg, the console with the test on its screen, a thumb on the d-pad and some of the buttons green -->

Before bringing Claude in, check that every part you plugged in is working. This test lights up the screen and draws every button on the console.

Connect to the Pi again:

```bash
ssh pi@game-console.local
```

Type your password and press enter. It won't ask you to type `yes` this time.

Go into the project folder the setup script made:

```bash
cd ~/game-console
```

Download the test:

```bash
curl -fsSL https://raw.githubusercontent.com/tigrisli/curious-machines/main/03-game-console/test-buttons.py -o test-buttons.py
```

Run it with the project's Python:

```bash
venv/bin/python test-buttons.py
```

<!-- screenshot test-buttons-1.png: the download and run commands typed in, then Screen: on, Gamepad: found, and the first few presses listed -->

The screen lights up and shows a drawing of the console: the four buttons beside the screen, **A**, **B**, **X** and **Y**, and the ten on the gamepad.

**Press every button, one at a time.** Each one turns yellow while you hold it, then stays green. Your terminal lists each press too.

A few extra things happen as you go:

- The little light next to the screen glows while you hold one of the screen's buttons.
- The four lights on the gamepad fill up as more of its buttons turn green.
- The bottom of the screen counts how many you've tested, and how many pictures a second the screen is drawing.

When the screen says **Every button works!**, press `Ctrl+C` to stop. The screen goes dark again, and the terminal tells you how many buttons passed.

<!-- screenshot test-buttons-2.png: after Ctrl+C, showing All 14 buttons work and the pictures a second line -->

**If the screen stays dark**, shut the Pi down with `sudo shutdown now`, unplug it, and check the screen is pressed all the way onto the pins and not one row out.

**If it says the gamepad wasn't found**, check both ends of its cable, then scan for it:

```bash
i2cdetect -y 1
```

You're looking for `21`. If the grid is empty, check the PiSugar's auto startup switch is off (step 4), then see [troubleshooting.md](troubleshooting.md).

**If one button never turns green**, press it a few more times, firmly. If the rest of the gamepad works, the cable is fine and it's that button.

## 11. Test the camera

<!-- photo: test-camera.jpg, the console held up with the viewfinder showing the room behind it -->

The camera is on the back of the console, so this test turns the screen into a viewfinder.

Download the test:

```bash
curl -fsSL https://raw.githubusercontent.com/tigrisli/curious-machines/main/03-game-console/test-camera.py -o test-camera.py
```

Run it:

```bash
venv/bin/python test-camera.py
```

<!-- screenshot test-camera-1.png: the two commands typed in, then Camera: and Gamepad: found, and one photo listed -->

Pick the console up and point its back at something. The screen shows what the camera sees, a little jerkily. That's normal, and it's smoother in a bright room.

**Press A to take a photo.** Either A works, the one on the gamepad or the one beside the screen. The screen says **Taking a photo...**, then shows the photo for a couple of seconds. It's saved in the project folder as `test-photo.jpg`, and each new photo replaces the last one.

Press `Ctrl+C` to stop. The screen goes dark and the camera is switched off.

**If the picture is black**, the camera is probably facing the desk. Pick the console up. If it's still black, check for a clear protective film over the lens.

**If the picture is on its side or upside down**, your camera is fitted a different way round. Open the test, find `ROTATE = 90` near the top, and try `0`, `180` or `270` until the picture is the right way up:

```bash
nano test-camera.py
```

Press `Ctrl+O`, then Enter to save, and `Ctrl+X` to exit.

**If it says it couldn't start the camera**, shut the Pi down, check both ends of the ribbon cable (step 3), then look for the camera:

```bash
rpicam-hello --list-cameras
```

It should list one camera. If it says **No cameras available**, the ribbon isn't making contact.

## 12. Test the depth model

<!-- photo: test-depth.jpg, the console held up with a depth picture of the room on its screen -->

This is the part that turns a photo into a place. The depth model looks at a picture and works out how far away everything in it is. It runs on the Pi itself, with no internet.

Download the test:

```bash
curl -fsSL https://raw.githubusercontent.com/tigrisli/curious-machines/main/03-game-console/test-depth.py -o test-depth.py
```

Run it:

```bash
venv/bin/python test-depth.py
```

<!-- screenshot test-depth-1.png: the two commands typed in, then Depth model: ready, Camera: and Gamepad: found, and two or three depth times listed -->

It takes a few seconds to get the model ready, then the screen is a viewfinder again.

**Point it at something with near and far in it**, like a chair in front of a wall or your hand held out in front of the room, and **press A**.

The screen counts while the model thinks, which takes about half a second. Then it shows the depth picture: **bright is near, dark is far**.

<!-- photo: depth-example.jpg, a photo and its depth picture side by side -->

- **Press B** to flip between the photo and its depth picture, so you can see what the model made of it.
- **Press A** to go back to the viewfinder and try something else.

It only knows nearer and further, not real distances. The nearest thing in the picture is always the brightest, whether it's ten centimetres away or two metres. Flat, plain things like a blank wall or a window can confuse it, and that's normal.

The last depth picture is saved in the project folder as `test-depth.png`. Press `Ctrl+C` to stop.

**If it says it can't find the depth model**, the download in step 9 didn't finish. Run `bash ~/setup.sh` again.

**If the depth picture looks like noise**, try a brighter room. The model can only work with what the camera can see.

That's every part working: the screen, the buttons, the camera and the depth model. Now for Claude.

## 13. Install Claude Code

You're still connected to the Pi from the tests. Install Claude Code:

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

<!-- screenshot claude-install-1.png: the install command typed in -->

Wait for **Installation complete!** Under **Setup notes**, it gives you one more line to run.

<!-- screenshot claude-install-2.png: Installation complete, with the setup note about PATH -->

Run that line:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc && source ~/.bashrc
```

Check it worked:

```bash
claude --version
```

If that prints a version number, you're set.

## 14. Start Claude

Claude reads the `CLAUDE.md` that the setup script wrote, so start it from inside the project folder:

```bash
cd ~/game-console
claude
```

<!-- screenshot activate-claude-1.png: cd ~/game-console and claude typed in -->

**Choose a text style.** Use the up and down arrows, then press enter.

**Choose how to log in.** Choose **Claude account with subscription** and press enter.

<!-- screenshot activate-claude-2.png: login options with Claude account with subscription selected -->

**Open the link.** Press `c` to copy the link, then paste it into your laptop's browser. If that doesn't work, select the link with your mouse and copy it.

<!-- screenshot activate-claude-3.png: the sign-in link -->

**Authorize.** Log in if it asks you to, then click **Authorize**.

**Copy the code.** Click **Copy code**.

<!-- screenshot activate-claude-4.png: browser page with the code and the Copy code button -->

**Paste the code.** Go back to your terminal, paste it in and press enter. It shows as stars, and that's normal.

**Press enter twice** to move past the next two screens.

**Trust the folder.** Choose **Yes, I trust this folder** and press enter.

<!-- screenshot activate-claude-5.png: Claude Code asking whether you trust the ~/game-console folder -->

Claude Code is ready, and it already knows what hardware it's running on.

<!-- screenshot activate-claude-6.png: Claude Code open in ~/game-console, waiting for a prompt -->

<!-- next: the prompts that build the game -->
