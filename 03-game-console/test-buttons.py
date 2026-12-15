#!/usr/bin/env python3
#
# Curious Machines, Game Console: test the screen and every button
#
# Run it on the Pi with the project's Python:
#
#   cd ~/game-console
#   venv/bin/python test-buttons.py
#
# The screen lights up and draws every button on the console. Press one
# and it turns yellow while you hold it, then stays green. When all of
# them are green, everything works. ctrl+c to stop.
#
import sys
import time
import traceback

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 320, 240

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREY = (70, 70, 80)
DIM = (150, 150, 160)
YELLOW = (255, 210, 0)
GREEN = (40, 200, 90)
RED = (255, 80, 80)

# The four buttons beside the screen, and where to draw each one so it
# sits next to the real button. The colour is what the little light on
# the screen board shows while that button is held.
SCREEN_BUTTONS = {
    "A": {"box": (4, 56, 40, 92), "light": (1, 0, 0)},
    "B": {"box": (4, 148, 40, 184), "light": (0, 1, 0)},
    "X": {"box": (280, 56, 316, 92), "light": (0, 0, 1)},
    "Y": {"box": (280, 148, 316, 184), "light": (1, 1, 1)},
}

# The gamepad's ten buttons, by the names the qwstpad library gives them,
# with the centre of each one in the drawing. It's laid out like the real
# gamepad: minus and plus at the bottom, under its four little lights.
PAD_BUTTONS = {
    "U": (95, 100), "D": (95, 144), "L": (73, 122), "R": (117, 122),
    "-": (146, 158), "+": (174, 158),
    "X": (225, 100), "B": (225, 144), "Y": (203, 122), "A": (247, 122),
}
PAD_NAMES = {"U": "up", "D": "down", "L": "left", "R": "right",
             "-": "minus", "+": "plus"}
ARROWS = {
    "U": ((0, -6), (-6, 5), (6, 5)),
    "D": ((0, 6), (-6, -5), (6, -5)),
    "L": ((-6, 0), (5, -6), (5, 6)),
    "R": ((6, 0), (-5, -6), (-5, 6)),
}


def load_font(size):
    try:
        return ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except OSError:
        return ImageFont.load_default(size)


FONT = load_font(15)
SMALL = load_font(11)


def colours(name, held, tested):
    """Fill and text colour for a button: held, tested, or not pressed yet."""
    if name in held:
        return YELLOW, BLACK
    if name in tested:
        return GREEN, BLACK
    return GREY, WHITE


def draw_screen(draw, held, tested, pad_found, fps, pad_lights=0):
    """Draw the whole test picture. held and tested are sets of names like
    "screen A" and "gamepad U"."""
    draw.rectangle((0, 0, WIDTH, HEIGHT), fill=BLACK)
    draw.text((WIDTH // 2, 18), "Press every button", font=FONT,
              fill=WHITE, anchor="mm")

    for label, button in SCREEN_BUTTONS.items():
        fill, ink = colours("screen " + label, held, tested)
        x0, y0, x1, y1 = button["box"]
        draw.rounded_rectangle(button["box"], radius=6, fill=fill)
        draw.text(((x0 + x1) // 2, (y0 + y1) // 2), label, font=FONT,
                  fill=ink, anchor="mm")

    draw.rounded_rectangle((50, 68, 270, 176), radius=16,
                           outline=DIM if pad_found else GREY, width=2)
    for label, (x, y) in PAD_BUTTONS.items():
        if pad_found:
            fill, ink = colours("gamepad " + label, held, tested)
        else:
            fill, ink = (30, 30, 36), GREY
        if label in ARROWS:
            draw.rounded_rectangle((x - 11, y - 11, x + 11, y + 11),
                                   radius=4, fill=fill)
            draw.polygon([(x + dx, y + dy) for dx, dy in ARROWS[label]],
                         fill=ink)
        else:
            r = 8 if label in "+-" else 11
            draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)
            draw.text((x, y), label, font=SMALL if r == 8 else FONT,
                      fill=ink, anchor="mm")

    for i in range(4):
        lit = pad_found and i < pad_lights
        x = 139 + i * 14
        draw.rectangle((x, 132, x + 7, 138), fill=WHITE if lit else (30, 30, 36))

    total = len(SCREEN_BUTTONS) + (len(PAD_BUTTONS) if pad_found else 0)
    if not pad_found:
        status, colour = "Gamepad not found. Check its cable.", RED
    elif len(tested) >= total:
        status, colour = "Every button works!", GREEN
    else:
        status, colour = f"{len(tested)} of {total} tested", WHITE
    draw.text((WIDTH // 2, 198), status, font=FONT, fill=colour, anchor="mm")
    speed = f"{fps:.0f} pictures a second    " if fps else ""
    draw.text((WIDTH // 2, 224), speed + "ctrl+c to stop",
              font=SMALL, fill=DIM, anchor="mm")


def open_gamepad():
    """The gamepad, or None if it isn't answering."""
    try:
        from qwstpad import QwSTPad
        pad = QwSTPad()
        pad.clear_leds()
        return pad
    except OSError:
        return None


def main():
    try:
        from displayhatmini import DisplayHATMini
    except Exception as e:
        sys.exit(f"Couldn't load the screen library: {e}\n"
                 "Run this with the project's Python:\n"
                 "  cd ~/game-console\n"
                 "  venv/bin/python test-buttons.py")

    image = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image)
    try:
        hat = DisplayHATMini(image)
    except Exception:
        # A loose screen never causes an error, it just stays dark. An error
        # here means the Pi itself refused something, so show all of it.
        traceback.print_exc()
        sys.exit("\nCouldn't start the screen. The lines above say where it stopped.\n"
                 "If you haven't rebooted since running setup.sh, do that first.")
    hat.set_backlight(1)
    hat.set_led(0, 0, 0)
    print("Screen:  on")

    pad = open_gamepad()
    print("Gamepad: found" if pad else
          "Gamepad: not found. Check its cable, then look for 21 in: i2cdetect -y 1")
    print("Press every button. ctrl+c to stop.\n")

    pins = {"A": hat.BUTTON_A, "B": hat.BUTTON_B,
            "X": hat.BUTTON_X, "Y": hat.BUTTON_Y}
    tested, was_held = set(), set()
    pad_lights = 0
    frames, fps = 0, 0.0
    started = last_retry = time.monotonic()

    try:
        while True:
            now = time.monotonic()
            held = set()
            light = (0, 0, 0)
            for label, pin in pins.items():
                if hat.read_button(pin):
                    held.add("screen " + label)
                    light = SCREEN_BUTTONS[label]["light"]
            hat.set_led(*(0.2 * c for c in light))

            if pad is None and now - last_retry > 1:
                last_retry = now
                pad = open_gamepad()
                if pad:
                    print("Gamepad: found")
            if pad is not None:
                try:
                    for label, down in pad.read_buttons().items():
                        if down:
                            held.add("gamepad " + label)
                except OSError:
                    print("Gamepad: stopped answering. Check its cable.")
                    pad = None

            for name in sorted(held - was_held):
                part, label = name.split(" ")
                print(f"  {part} {PAD_NAMES.get(label, label)}")
            was_held = held
            before = len(tested)
            tested |= held
            if pad is not None and len(tested) != before:
                # The gamepad's four lights fill up as its buttons pass.
                done = sum(1 for n in tested if n.startswith("gamepad "))
                pad_lights = done * 4 // len(PAD_BUTTONS)
                try:
                    pad.set_leds((1 << pad_lights) - 1)
                except OSError:
                    pass

            draw_screen(draw, held, tested, pad is not None, fps, pad_lights)
            hat.display()
            frames += 1
            elapsed = time.monotonic() - started
            if elapsed > 1:
                fps = frames / elapsed
    except KeyboardInterrupt:
        pass
    finally:
        # Leave the screen, its light and the gamepad's lights dark.
        draw.rectangle((0, 0, WIDTH, HEIGHT), fill=BLACK)
        for tidy in (hat.display, lambda: hat.set_backlight(0),
                     lambda: hat.set_led(0, 0, 0),
                     lambda: pad and pad.clear_leds()):
            try:
                tidy()
            except Exception:
                pass

    total = len(SCREEN_BUTTONS) + len(PAD_BUTTONS)
    every = ["screen " + b for b in SCREEN_BUTTONS] + \
            ["gamepad " + b for b in PAD_BUTTONS]
    missing = [n for n in every if n not in tested]
    print()
    if missing:
        print(f"{len(tested)} of {total} buttons pressed. Not pressed:")
        for name in missing:
            part, label = name.split(" ")
            print(f"  {part} {PAD_NAMES.get(label, label)}")
    else:
        print(f"All {total} buttons work.")
    print(f"The screen drew {fps:.0f} full pictures a second.")


if __name__ == "__main__":
    main()
