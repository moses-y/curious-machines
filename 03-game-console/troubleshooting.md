# If something goes wrong

Real problems from building this, and what fixed them.

---

## The screen

**`Couldn't start the screen`, and the lines above it end with `(22, 'Invalid argument')`**

The screen uses GPIO 9 as its data/command pin. SPI normally keeps that pin for itself, so the screen library is refused it. `setup.sh` adds a line that tells SPI to leave it alone. Check it's there:

```bash
grep spi0-2cs /boot/firmware/config.txt
```

You want `dtoverlay=spi0-2cs,no_miso`. If nothing prints, download `setup.sh` again (step 9), run it, and reboot. If the line is there, you probably haven't rebooted since running `setup.sh`:

```bash
sudo reboot
```

**The test says `Screen:  on` but the screen stays dark**

A loose screen never causes an error. It just stays dark. Shut the Pi down with `sudo shutdown now`, unplug it, and check the screen is pressed all the way onto the pins and not one row out.

---

## The gamepad

**`Gamepad: not found`, and `i2cdetect -y 1` shows an empty grid**

Check the easy things first: both ends of the little cable pushed fully in, and the PiSugar's auto startup switch off (step 4).

If those are fine, the gamepad is probably there and the Pi just can't hear it. With the battery board fitted, one of the two I2C wires gets slow, too slow for the Pi's built-in I2C. `setup.sh` switches the gamepad to a slower, more patient kind of I2C. Check it did:

```bash
grep i2c-gpio /boot/firmware/config.txt
```

You want a line starting `dtoverlay=i2c-gpio,bus=1`. If nothing prints, download `setup.sh` again (step 9), run it, and reboot.

This one took a long time to find, because everything looked right: the cable was in, the wires tested fine, and the gamepad simply never answered.

**One gamepad button never turns green**

Press it a few more times, firmly. If the rest of the gamepad works, the cable is fine and it's that button.

---

## The setup script

**It stops at "Installing the screen, gamepad and depth model libraries"**

Read the lines above the red one. They name the library that failed. Check the Pi is online, then run `bash setup.sh` again. It's safe to run as many times as you need.

**`sudo` asks for your password**

That's normal on newer versions of Raspberry Pi OS. Type the password you chose in step 1 and press enter. Nothing shows while you type it.
