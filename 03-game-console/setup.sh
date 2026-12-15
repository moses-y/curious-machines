#!/usr/bin/env bash
#
# Curious Machines, Game Console setup
# Prepares a Pi 4 (64-bit Raspberry Pi OS) with everything you need
# to build a handheld console that turns real places into game worlds.
#
#   curl -fsSL https://raw.githubusercontent.com/tigrisli/curious-machines/main/03-game-console/setup.sh -o setup.sh
#   less setup.sh        # read it first, always
#   bash setup.sh
#
# Safe to run more than once. Anything already done is checked and skipped.
#
# Claude Code isn't installed here. You do that yourself, in one command,
# once this script has finished. See the README.
#
set -euo pipefail

PROJECT="$HOME/game-console"
VENV="$PROJECT/venv"
MODELS="$PROJECT/models"
CONFIG=/boot/firmware/config.txt

# MiDaS v2.1 small, the depth model. Downloaded once, so the console never
# needs the internet to play.
MODEL_URL="https://github.com/isl-org/MiDaS/releases/download/v2_1/model-small.onnx"
MODEL_FILE="$MODELS/model-small.onnx"
MODEL_SHA256="2d8c6cb8f415229daf1eb041024208e2608c9f98e17c81cc7c6ecb449c56fd58"

GREEN='\033[0;32m'; YELLOW='\033[0;33m'; RED='\033[0;31m'; NC='\033[0m'
say()  { echo -e "\n${GREEN}==>${NC} $1"; }
info() { echo "    $1"; }
warn() { echo -e "${YELLOW}  ! ${NC}$1"; }
die()  { echo -e "\n${RED}==> $1${NC}\n"; exit 1; }

REBOOT_REASONS=()

# --------------------------------------------------------------------------
say "Checking your Pi"
info "Making sure this is the right kind of Pi and OS before changing anything."

[ "$(id -u)" -ne 0 ] || die "Run this as yourself, without sudo: bash setup.sh"
[ "$(uname -m)" = "aarch64" ] || die "This needs 64-bit Raspberry Pi OS. Reflash with Raspberry Pi OS (64-bit) and run this again."
[ -f "$CONFIG" ] || die "Can't find $CONFIG. Is this Raspberry Pi OS Bookworm or newer?"

MODEL_NAME=$(tr -d '\0' < /proc/device-tree/model 2>/dev/null || echo "unknown")
TOTAL_RAM=$(awk '/MemTotal/ {printf "%.0f", $2/1024}' /proc/meminfo)
OS_NAME=$(. /etc/os-release && echo "$PRETTY_NAME")
info "Board:  $MODEL_NAME"
info "OS:     $OS_NAME"
info "RAM:    ${TOTAL_RAM}MB"
case "$MODEL_NAME" in
  *"Raspberry Pi 4"*) ;;
  *) warn "This guide was written for a Raspberry Pi 4. Carrying on, but expect differences." ;;
esac

# --------------------------------------------------------------------------
say "Updating the system (the slow bit, about 10 minutes)"
info "Gets the latest fixes for the OS. It can sit quietly for a while, that's normal."
sudo apt-get update -qq
sudo apt-get full-upgrade -y -qq

# --------------------------------------------------------------------------
say "Installing the basics"
info "Tools to make a Python environment, build small libraries and scan for I2C devices."
sudo apt-get install -y -qq \
  python3-venv \
  python3-pip \
  python3-dev \
  build-essential \
  i2c-tools \
  curl

# --------------------------------------------------------------------------
say "Turning on SPI (the screen) and I2C (the gamepad)"
info "Both are switched off on a fresh Pi. raspi-config turns them on for every boot."
for iface in spi i2c; do
  if [ "$(sudo raspi-config nonint get_$iface)" = "0" ]; then
    info "${iface^^} was already on"
  else
    sudo raspi-config nonint do_$iface 0
    info "${iface^^} turned on"
  fi
done
# The screen's data/command wire is on GPIO 9, which SPI normally keeps for
# itself as its input pin. Without this line the screen library is refused
# that pin and stops with (22, 'Invalid argument').
if grep -q '^dtoverlay=spi0-2cs,no_miso' "$CONFIG"; then
  info "SPI already leaves GPIO 9 free for the screen"
else
  printf '\n[all]\n# Game Console: the screen uses GPIO 9, so SPI leaves it alone\ndtoverlay=spi0-2cs,no_miso\n' \
    | sudo tee -a "$CONFIG" >/dev/null
  info "SPI told to leave GPIO 9 free for the screen"
  REBOOT_REASONS+=("SPI now leaves GPIO 9 free for the screen")
fi
# With the battery board fitted, the I2C clock wire (GPIO 3) rises too slowly
# for the Pi's built-in I2C controller, and the gamepad never answers.
# Software I2C on the same two pins waits for the wire, so it works every
# time. It's still bus 1, so i2cdetect -y 1 and the gamepad library work as
# normal.
if grep -q '^dtoverlay=i2c-gpio,bus=1' "$CONFIG"; then
  info "I2C is already set up to suit the gamepad"
else
  printf '\n[all]\n# Game Console: the gamepad uses software I2C, because the clock wire is slow with the battery board fitted\ndtparam=i2c_arm=off\ndtoverlay=i2c-gpio,bus=1,i2c_gpio_sda=2,i2c_gpio_scl=3,i2c_gpio_delay_us=50\n' \
    | sudo tee -a "$CONFIG" >/dev/null
  info "I2C set up to suit the gamepad"
  REBOOT_REASONS+=("I2C was set up to suit the gamepad")
fi
[ -e /dev/spidev0.0 ] || REBOOT_REASONS+=("SPI was just turned on")
[ -e /dev/i2c-1 ]     || REBOOT_REASONS+=("I2C was just turned on")

# --------------------------------------------------------------------------
say "Starting the Pi in the terminal instead of the desktop"
info "The console draws on its own little screen, so the desktop would only use up memory."
if [ "$(systemctl get-default)" = "multi-user.target" ]; then
  info "already starts in the terminal"
else
  sudo raspi-config nonint do_boot_behaviour B1
  info "done, from the next boot"
  REBOOT_REASONS+=("the Pi now starts in the terminal")
fi

# --------------------------------------------------------------------------
say "Letting your user reach the hardware"
info "Adds you to the groups that can use the screen, gamepad, pins and camera."
for g in spi i2c gpio video; do
  if [[ " $(id -nG "$USER") " == *" $g "* ]]; then
    info "already in $g"
  elif getent group "$g" >/dev/null; then
    sudo usermod -aG "$g" "$USER"
    info "added to $g"
    REBOOT_REASONS+=("you were added to the $g group")
  fi
done

# --------------------------------------------------------------------------
say "Installing the camera, maths, image and drawing libraries"
info "These come from Raspberry Pi OS itself, built for this Pi, so nothing compiles."
# Package names move between Raspberry Pi OS releases, so install one at a
# time and carry on if any single one isn't available.
for p in python3-picamera2 python3-numpy python3-pil python3-pygame \
         python3-spidev python3-smbus2; do
  if sudo apt-get install -y -qq --no-install-recommends "$p" >/dev/null 2>&1; then
    info "$p"
  else
    warn "$p not available on this release, skipping"
  fi
done

# --------------------------------------------------------------------------
say "Making the project folder and its Python environment"
info "A venv in ~/game-console keeps the console's libraries apart from the system's."
mkdir -p "$PROJECT" "$MODELS"
if [ -x "$VENV/bin/python" ]; then
  info "venv already there"
else
  # --system-site-packages lets the venv use picamera2 and the rest from apt.
  python3 -m venv --system-site-packages "$VENV"
  info "venv made at $VENV"
fi

# --------------------------------------------------------------------------
say "Installing the screen, gamepad and depth model libraries"
info "displayhatmini and qwstpad from Pimoroni, and onnxruntime to run the depth model."
# picamera2 is built against the system's numpy. Pin pip to that same
# version so onnxruntime can't pull in a second, mismatched copy.
SYS_NUMPY=$(/usr/bin/python3 -c 'import numpy; print(numpy.__version__)' 2>/dev/null || true)
CONSTRAINTS="$PROJECT/.pip-constraints.txt"
if [ -n "$SYS_NUMPY" ]; then
  echo "numpy==$SYS_NUMPY" > "$CONSTRAINTS"
  info "keeping numpy at the system's $SYS_NUMPY"
else
  : > "$CONSTRAINTS"
  warn "System numpy not found, so pip will choose one"
fi
"$VENV/bin/pip" install -q --disable-pip-version-check -c "$CONSTRAINTS" \
  displayhatmini qwstpad onnxruntime \
  || die "pip couldn't install one of the libraries. The lines above say which. See troubleshooting.md"

# --------------------------------------------------------------------------
say "Downloading the depth model (about 66MB)"
info "MiDaS v2.1 small guesses how far away every pixel in a photo is."
model_ok() { [ -f "$MODEL_FILE" ] && [ "$(sha256sum "$MODEL_FILE" | cut -d' ' -f1)" = "$MODEL_SHA256" ]; }
if model_ok; then
  info "already downloaded and checked"
else
  # Download to a temporary name and only rename once it's complete and
  # matches, so a dropped connection never leaves a broken model behind.
  rm -f "$MODEL_FILE.part"
  curl -fL --retry 3 --progress-bar -o "$MODEL_FILE.part" "$MODEL_URL" \
    || die "The download failed. Check the Pi is online and run bash setup.sh again."
  if [ "$(sha256sum "$MODEL_FILE.part" | cut -d' ' -f1)" != "$MODEL_SHA256" ]; then
    rm -f "$MODEL_FILE.part"
    die "The model downloaded but doesn't match the expected file. Run bash setup.sh again."
  fi
  mv "$MODEL_FILE.part" "$MODEL_FILE"
  info "saved to $MODEL_FILE"
fi

# --------------------------------------------------------------------------
say "Checking everything loads"
info "Imports each library in the venv and opens the depth model once."
PYGAME_HIDE_SUPPORT_PROMPT=1 "$VENV/bin/python" - "$MODEL_FILE" <<'PY' || warn "Something didn't load. The lines above say what. See troubleshooting.md"
import importlib, importlib.metadata as md, sys

ok = True
for module, dist in [("numpy", "numpy"), ("PIL", "pillow"), ("pygame", "pygame"),
                     ("picamera2", "picamera2"), ("onnxruntime", "onnxruntime"),
                     ("displayhatmini", "displayhatmini"), ("qwstpad", "qwstpad")]:
    try:
        importlib.import_module(module)
        try:
            version = md.version(dist)
        except md.PackageNotFoundError:
            version = "installed"
        print(f"    {module:15} {version}")
    except Exception as e:
        ok = False
        print(f"  ! {module:15} didn't load: {e}")

try:
    import onnxruntime as ort
    s = ort.InferenceSession(sys.argv[1], providers=["CPUExecutionProvider"])
    i = s.get_inputs()[0]
    print(f"    depth model     opens, input {i.name} {i.shape}")
except Exception as e:
    ok = False
    print(f"  ! depth model     didn't open: {e}")

sys.exit(0 if ok else 1)
PY

# --------------------------------------------------------------------------
if [ "$TOTAL_RAM" -lt 3000 ]; then
  say "Setting up zram (compressed swap, for Pis with less than 4GB)"
  info "Gives the depth model room to work without running out of memory."
  sudo apt-get install -y -qq zram-tools
  if ! grep -q "^PERCENT=200" /etc/default/zramswap 2>/dev/null; then
    sudo sed -i '/^ALGO=/d; /^PERCENT=/d' /etc/default/zramswap
    printf 'ALGO=zstd\nPERCENT=200\n' | sudo tee -a /etc/default/zramswap >/dev/null
    sudo systemctl restart zramswap || true
  fi
  info "Swap now: $(free -h | awk '/Swap/ {print $2}')"
fi

# --------------------------------------------------------------------------
say "Writing CLAUDE.md, the notes Claude reads when it starts"
info "Tells Claude what hardware this is. Kept as it is if you run this again."
if [ -f "$PROJECT/CLAUDE.md" ]; then
  info "CLAUDE.md already there, leaving it alone"
else
  cat > "$PROJECT/CLAUDE.md" <<'EOF'
# Game Console

A handheld console on a Raspberry Pi 4 that captures real places with its
camera and turns them into game worlds you can walk around in.
Claude Code runs on the Pi itself, in this folder.

There is no desktop. The Pi boots to a terminal, so anything drawn goes
to the Display HAT Mini over SPI, never X11.

## Hardware: NOT CONFIRMED YET

These come from the product pages and the libraries' published source,
not from this Pi. Check each one against the library's source in the
venv before using it, and replace this section with what the tests
actually show.

- Pimoroni Display HAT Mini on the GPIO header. 320x240 IPS, ST7789
  over SPI. Buttons A, B, X, Y on GPIO 5, 6, 16, 24. RGB LED on 17, 27, 22.
  Backlight on 13. SPI port 0, chip select 1 (GPIO 7), data on 10,
  clock on 11, data/command on GPIO 9. Library: displayhatmini.
- GPIO 9 is normally SPI's own input pin. setup.sh adds
  dtoverlay=spi0-2cs,no_miso to /boot/firmware/config.txt so SPI leaves
  it free. Without that line the screen stops with
  (22, 'Invalid argument'). Never remove it.
- displayhatmini imports RPi.GPIO, and pip builds the old RPi.GPIO into
  the venv for it. Its edge detection (on_button_pressed) may not work
  on this kernel. Test it, and poll read_button() if it doesn't.
- Pimoroni Qw/ST Pad on the HAT's Qw/ST socket. I2C bus 1, address 0x21.
  D-pad, A, B, X, Y, plus, minus, and 4 LEDs. Library: qwstpad.
  The HAT and the gamepad both have buttons called A, B, X and Y.
- The gamepad's I2C is software I2C on purpose. With the battery board
  fitted, the clock wire (GPIO 3) takes about 44 microseconds to rise,
  too slow for the Pi's built-in I2C controller. setup.sh adds
  dtparam=i2c_arm=off and dtoverlay=i2c-gpio,bus=1,...,i2c_gpio_delay_us=50
  to /boot/firmware/config.txt. Never remove them or turn the built-in
  I2C back on. Reading the gamepad takes about 7 milliseconds, so read it
  once per frame, not more.
- Raspberry Pi Camera Module 3 on the CSI port, through picamera2.
- PiSugar S Plus battery under the Pi. It can't report its level, so
  don't try to read it. Its auto startup switch stays off, because with
  it on the PiSugar holds the I2C clock pin (GPIO 3) low while charging
  and the gamepad stops answering. Its button pulls the same pin low
  while it's pressed.

## How to run things

- Python is the venv: ~/game-console/venv/bin/python
  It sees the apt packages (picamera2, numpy, pillow, pygame) too.
- Depth model: ~/game-console/models/model-small.onnx (MiDaS v2.1 small).
- game-console.service starts ~/game-console/game.py at every boot, once
  that file exists. Stop it before running anything that uses the screen,
  camera or gamepad by hand: sudo systemctl stop game-console
- Check the RAM with free -h before making memory decisions.

## Rules

- Everything happens on the console. No cloud processing, no uploads,
  no analytics, and no internet needed to play. Photos of people and
  homes never leave the device.
- Keep it light: numpy, Pillow, pygame, onnxruntime. No PyTorch, and
  no OpenCV unless it's shown to be needed.
- Run the depth model in the background. The controls never freeze.
- Save to a temporary filename and rename when finished. A broken file
  gets skipped and never stops the game starting.
- ctrl+c quits cleanly, releases the camera and blanks the screen.
- Never use em dashes, in code, comments or docs.
EOF
  info "CLAUDE.md written"
fi

# --------------------------------------------------------------------------
say "Turning on auto-start"
info "Starts the game at every boot once game.py exists. Until then it does nothing."
sudo tee /etc/systemd/system/game-console.service >/dev/null <<EOF
[Unit]
Description=Game Console
After=multi-user.target
# Does nothing until the game has been written.
ConditionPathExists=$PROJECT/game.py

[Service]
ExecStart=$VENV/bin/python $PROJECT/game.py
WorkingDirectory=$PROJECT
User=$USER
Environment=PYTHONUNBUFFERED=1
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable game-console.service >/dev/null 2>&1
info "On. Stop it for a while with: sudo systemctl stop game-console"

# --------------------------------------------------------------------------
say "Saving the versions for your notes"
info "Writes every version to ~/game-console/setup-versions.txt."
{
  echo "Date:      $(date '+%Y-%m-%d %H:%M')"
  echo "Board:     $MODEL_NAME"
  echo "OS:        $OS_NAME"
  echo "Kernel:    $(uname -r)"
  echo "RAM:       ${TOTAL_RAM}MB"
  echo "Python:    $("$VENV/bin/python" --version 2>&1)"
  for d in numpy pillow pygame picamera2 onnxruntime displayhatmini qwstpad; do
    printf "%-10s %s\n" "$d:" "$("$VENV/bin/python" -c "import importlib.metadata as m; print(m.version('$d'))" 2>/dev/null || echo 'not found')"
  done
} | tee "$PROJECT/setup-versions.txt" | sed 's/^/    /'

# --------------------------------------------------------------------------
[ -f /var/run/reboot-required ] && REBOOT_REASONS+=("the system update asked for one")

echo -e "\n${GREEN}=====================================================${NC}"
if [ ${#REBOOT_REASONS[@]} -gt 0 ]; then
  echo " Done. A reboot is needed, because:"
  for r in "${REBOOT_REASONS[@]}"; do echo "   - $r"; done
  cat <<'EOF'

 Reboot now:

   sudo reboot

 Then ssh back in and install Claude Code:
EOF
else
  cat <<'EOF'
 Done. No reboot needed.

 Install Claude Code:
EOF
fi
cat <<'EOF'

   curl -fsSL https://claude.ai/install.sh | bash

 It ends with one more line to run. Run that, then start
 Claude in the project folder:

   cd ~/game-console
   claude

 The guide takes it from there.
EOF
echo -e "${GREEN}=====================================================${NC}\n"
