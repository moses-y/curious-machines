#!/usr/bin/env python3
#
# Curious Machines, Game Console: test the camera
#
# Run it on the Pi with the project's Python:
#
#   cd ~/game-console
#   venv/bin/python test-camera.py
#
# The screen becomes a viewfinder, showing what the camera sees. Press A,
# on the gamepad or beside the screen, to take a photo. It's saved as
# test-photo.jpg in this folder. ctrl+c to stop.
#
import os
import sys
import time
import traceback

# The camera software is chatty when it starts. This keeps it to real errors.
os.environ.setdefault("LIBCAMERA_LOG_LEVELS", "*:ERROR")

import numpy
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 320, 240

# How far to turn the camera's picture clockwise so it's the right way up
# on the screen: 0, 90, 180 or 270. It's 90 here because the camera sits
# on its side on the back of this console. If your picture is on its side
# or upside down, try the other values.
ROTATE = 90
SIDEWAYS = ROTATE in (90, 270)

# The saved photo is the same shape as the screen, so it shows exactly what
# the viewfinder showed, just with far more detail.
PHOTO_SIZE = (2304, 1728)
PHOTO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test-photo.jpg")

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
YELLOW = (255, 210, 0)
GREEN = (40, 200, 90)


def load_font(size):
    try:
        return ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except OSError:
        return ImageFont.load_default(size)


FONT = load_font(15)
SMALL = load_font(11)


def label(draw, y, text, colour=WHITE, font=SMALL):
    """A line of text on a dark strip, so it reads over any picture."""
    draw.rectangle((0, y - 11, WIDTH, y + 11), fill=BLACK)
    draw.text((WIDTH // 2, y), text, font=font, fill=colour, anchor="mm")


def open_camera():
    """Start the camera with a small picture for the viewfinder. Returns the
    camera and the settings to switch to for a full photo."""
    from libcamera import Transform, controls
    from picamera2 import Picamera2

    # The camera can flip its own picture, which covers half a turn. It
    # can't do a quarter turn, so for 90 and 270 we ask it for a tall
    # picture and turn that ourselves, in upright() and take_photo().
    flip = Transform(hflip=True, vflip=True) if ROTATE in (180, 270) else Transform()
    turned = (lambda size: (size[1], size[0])) if SIDEWAYS else (lambda size: size)
    camera = Picamera2()
    # "BGR888" is picamera2's name for red, green, blue in that order,
    # which is the order Pillow and the screen expect.
    viewfinder = camera.create_preview_configuration(
        main={"size": turned((WIDTH, HEIGHT)), "format": "BGR888"}, transform=flip)
    photo = camera.create_still_configuration(
        main={"size": turned(PHOTO_SIZE)}, transform=flip)
    camera.configure(viewfinder)
    camera.start()
    try:
        # Camera Module 3 can focus by itself. Older cameras can't, and
        # that's fine.
        camera.set_controls({"AfMode": controls.AfModeEnum.Continuous})
    except Exception:
        pass
    return camera, photo


def upright(frame):
    """Turn one viewfinder frame the right way up for the screen."""
    if SIDEWAYS:
        frame = numpy.rot90(frame, -1)      # a quarter turn clockwise
    return numpy.ascontiguousarray(frame[:, :, :3])


def take_photo(camera, photo_settings, path=PHOTO):
    """Take a full photo and save it. Saves under a temporary name first, so
    a photo that's interrupted never leaves a broken file behind."""
    folder, name = os.path.split(path)
    part = os.path.join(folder, ".part-" + name)
    picture = camera.switch_mode_and_capture_image(photo_settings)
    if SIDEWAYS:
        picture = picture.transpose(Image.Transpose.ROTATE_270)   # clockwise
    picture.convert("RGB").save(part, quality=92)
    os.replace(part, path)
    return path


def open_gamepad():
    """The gamepad, or None if it isn't answering. The test works without it."""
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
                 "  venv/bin/python test-camera.py")

    image = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image)
    try:
        hat = DisplayHATMini(image)
    except Exception:
        traceback.print_exc()
        sys.exit("\nCouldn't start the screen. The lines above say where it stopped.\n"
                 "If the button test is still running in another window, stop it first.")
    hat.set_backlight(1)
    hat.set_led(0, 0, 0)

    try:
        camera, photo_settings = open_camera()
    except Exception:
        traceback.print_exc()
        hat.set_backlight(0)
        sys.exit("\nCouldn't start the camera. The lines above say where it stopped.\n"
                 "Check both ends of the camera's ribbon cable, then look for it with:\n"
                 "  rpicam-hello --list-cameras")
    print(f"Camera:  {camera.camera_properties.get('Model', 'found')}")

    pad = open_gamepad()
    print("Gamepad: found" if pad else "Gamepad: not found, so use the A beside the screen")
    print("Press A to take a photo. ctrl+c to stop.\n")

    frames, fps = 0, 0.0
    photos = 0
    was_down = True     # ignore a button that's already held as we start
    started = time.monotonic()

    try:
        while True:
            image.paste(Image.fromarray(upright(camera.capture_array())))

            down = hat.read_button(hat.BUTTON_A)
            if pad is not None:
                try:
                    down = down or pad.read_buttons()["A"]
                except OSError:
                    pad = None

            if down and not was_down:
                label(draw, HEIGHT // 2, "Taking a photo...", YELLOW, FONT)
                hat.display()
                hat.set_led(0.2, 0.2, 0.2)
                took = time.monotonic()
                path = take_photo(camera, photo_settings)
                seconds = time.monotonic() - took
                hat.set_led(0, 0, 0)
                photos += 1
                with Image.open(path) as saved:
                    size = saved.size
                    image.paste(saved.resize((WIDTH, HEIGHT)))
                label(draw, HEIGHT - 12, "Saved as " + os.path.basename(path), GREEN)
                hat.display()
                print(f"  photo {photos}: {path}  {size[0]}x{size[1]}, took {seconds:.1f} seconds")
                time.sleep(2)
                # Taking the photo paused the viewfinder, so start timing again.
                frames, started = 0, time.monotonic()
            else:
                speed = f"{fps:.0f} pictures a second    " if fps else ""
                label(draw, HEIGHT - 12, speed + "A takes a photo")
                hat.display()
                frames += 1
                elapsed = time.monotonic() - started
                if elapsed > 1:
                    fps = frames / elapsed
            was_down = down
    except KeyboardInterrupt:
        pass
    finally:
        # Let go of the camera and leave the screen and its light dark.
        draw.rectangle((0, 0, WIDTH, HEIGHT), fill=BLACK)
        for tidy in (camera.stop, camera.close, hat.display,
                     lambda: hat.set_backlight(0), lambda: hat.set_led(0, 0, 0)):
            try:
                tidy()
            except Exception:
                pass

    print()
    print(f"Photos taken: {photos}" + (f", the last one is {PHOTO}" if photos else ""))
    if fps:
        print(f"The viewfinder drew {fps:.0f} pictures a second.")


if __name__ == "__main__":
    main()
