#!/usr/bin/env python3
#
# Curious Machines, Game Console: test the depth model
#
# Run it on the Pi with the project's Python:
#
#   cd ~/game-console
#   venv/bin/python test-depth.py
#
# The screen is a viewfinder. Press A, on the gamepad or beside the screen,
# and the depth model works out how far away everything in the picture is.
# Near things come out bright and far things dark. Press B to flip between
# the photo and its depth picture, and A to go back to the viewfinder.
# ctrl+c to stop.
#
import os
import signal
import sys
import threading
import time
import traceback

# The camera software is chatty when it starts. This keeps it to real errors.
os.environ.setdefault("LIBCAMERA_LOG_LEVELS", "*:ERROR")

import numpy
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 320, 240

# How far to turn the camera's picture clockwise so it's the right way up
# on the screen: 0, 90, 180 or 270. Use the value that worked in
# test-camera.py.
ROTATE = 90
SIDEWAYS = ROTATE in (90, 270)

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models", "model-small.onnx")
SAVED = os.path.join(HERE, "test-depth.png")

# The depth model (MiDaS v2.1 small) looks at a 256 by 256 picture.
MODEL_SIZE = 256

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
YELLOW = (255, 210, 0)
GREEN = (40, 200, 90)

# The colours of the depth picture, from far away (0.0) to right in front
# of the camera (1.0): dark blue, purple, red, orange, pale yellow.
STOPS = [(0.0, (10, 10, 40)), (0.35, (90, 20, 120)), (0.65, (220, 70, 60)),
         (0.85, (255, 170, 40)), (1.0, (255, 250, 200))]
PALETTE = numpy.stack([
    numpy.interp(numpy.linspace(0, 1, 256),
                 [position for position, _ in STOPS],
                 [colour[channel] for _, colour in STOPS])
    for channel in range(3)], axis=1).astype(numpy.uint8)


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
    """Start the camera with a small picture for the viewfinder."""
    from libcamera import Transform, controls
    from picamera2 import Picamera2

    # The camera can flip its own picture, which covers half a turn. For a
    # quarter turn we ask for a tall picture and turn it in upright().
    flip = Transform(hflip=True, vflip=True) if ROTATE in (180, 270) else Transform()
    size = (HEIGHT, WIDTH) if SIDEWAYS else (WIDTH, HEIGHT)
    camera = Picamera2()
    # "BGR888" is picamera2's name for red, green, blue in that order.
    camera.configure(camera.create_preview_configuration(
        main={"size": size, "format": "BGR888"}, transform=flip))
    camera.start()
    try:
        camera.set_controls({"AfMode": controls.AfModeEnum.Continuous})
    except Exception:
        pass
    return camera


def upright(frame):
    """Turn one camera frame the right way up for the screen."""
    if SIDEWAYS:
        frame = numpy.rot90(frame, -1)      # a quarter turn clockwise
    return numpy.ascontiguousarray(frame[:, :, :3])


def load_model():
    """Open the depth model and run it once on a blank picture, because
    the very first run is always slower than the rest."""
    import onnxruntime
    model = onnxruntime.InferenceSession(MODEL, providers=["CPUExecutionProvider"])
    find_depth(model, numpy.zeros((HEIGHT, WIDTH, 3), dtype=numpy.uint8))
    return model


def find_depth(model, picture):
    """Run the depth model on a picture (rows, columns, red green blue).
    Returns a 256 by 256 grid of numbers from 0.0, the furthest thing in
    the picture, to 1.0, the nearest. It only knows nearer and further,
    not real distances."""
    small = Image.fromarray(picture).resize((MODEL_SIZE, MODEL_SIZE), Image.BILINEAR)
    pixels = numpy.asarray(small, dtype=numpy.float32) / 255.0
    # The model was trained on pictures adjusted by these numbers.
    pixels = (pixels - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    pixels = pixels.transpose(2, 0, 1)[None].astype(numpy.float32)
    name = model.get_inputs()[0].name
    depth = model.run(None, {name: pixels})[0][0]
    low, high = float(depth.min()), float(depth.max())
    if high - low < 1e-6:
        return numpy.zeros_like(depth, dtype=numpy.float32)
    return ((depth - low) / (high - low)).astype(numpy.float32)


def depth_picture(depth):
    """Colour a depth grid and stretch it to fill the screen."""
    coloured = PALETTE[(depth * 255).astype(numpy.uint8)]
    return Image.fromarray(coloured).resize((WIDTH, HEIGHT), Image.BILINEAR)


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
    if not os.path.exists(MODEL):
        sys.exit(f"Can't find the depth model at {MODEL}\n"
                 "setup.sh downloads it. Run bash setup.sh again.")
    try:
        from displayhatmini import DisplayHATMini
    except Exception as e:
        sys.exit(f"Couldn't load the screen library: {e}\n"
                 "Run this with the project's Python:\n"
                 "  cd ~/game-console\n"
                 "  venv/bin/python test-depth.py")

    image = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image)
    try:
        hat = DisplayHATMini(image)
    except Exception:
        traceback.print_exc()
        sys.exit("\nCouldn't start the screen. The lines above say where it stopped.\n"
                 "If another test is still running in another window, stop it first.")
    hat.set_backlight(1)
    hat.set_led(0, 0, 0)
    label(draw, HEIGHT // 2, "Getting the depth model ready...", WHITE, FONT)
    hat.display()

    try:
        began = time.monotonic()
        model = load_model()
        print(f"Depth model: ready in {time.monotonic() - began:.1f} seconds")
    except Exception:
        traceback.print_exc()
        hat.set_backlight(0)
        sys.exit("\nCouldn't start the depth model. The lines above say where it stopped.")

    try:
        camera = open_camera()
    except Exception:
        traceback.print_exc()
        hat.set_backlight(0)
        sys.exit("\nCouldn't start the camera. The lines above say where it stopped.\n"
                 "Check test-camera.py works first.")
    print(f"Camera:      {camera.camera_properties.get('Model', 'found')}")

    pad = open_gamepad()
    print("Gamepad:     found" if pad else "Gamepad:     not found, so use the buttons beside the screen")
    print("Press A to work out the depth. ctrl+c to stop.\n")

    showing = "viewfinder"      # then "working", then "depth" or "photo"
    photo = depth = None
    job = {}
    times = []
    was_held = {"A", "B"}       # ignore buttons already held as we start

    try:
        while True:
            held = set()
            if hat.read_button(hat.BUTTON_A):
                held.add("A")
            if hat.read_button(hat.BUTTON_B):
                held.add("B")
            if pad is not None:
                try:
                    buttons = pad.read_buttons()
                    held |= {name for name in "AB" if buttons[name]}
                except OSError:
                    pad = None
            pressed = held - was_held
            was_held = held

            if showing == "viewfinder":
                frame = upright(camera.capture_array())
                image.paste(Image.fromarray(frame))
                label(draw, HEIGHT - 12, "A works out the depth")
                if "A" in pressed:
                    # The model runs in the background, so the screen and
                    # buttons carry on working while it thinks.
                    photo = frame

                    def work(picture=photo, job=job):
                        began = time.monotonic()
                        try:
                            job["depth"] = find_depth(model, picture)
                        except Exception as e:
                            job["error"] = e
                        job["seconds"] = time.monotonic() - began

                    job.clear()
                    job["started"] = time.monotonic()
                    threading.Thread(target=work, daemon=True).start()
                    hat.set_led(0.2, 0.2, 0.2)
                    showing = "working"

            elif showing == "working":
                image.paste(Image.fromarray(photo))
                waited = time.monotonic() - job["started"]
                label(draw, HEIGHT // 2, f"Working out the depth... {waited:.1f}", YELLOW, FONT)
                if "seconds" in job:
                    hat.set_led(0, 0, 0)
                    if "error" in job:
                        raise job["error"]
                    depth = depth_picture(job["depth"])
                    times.append(job["seconds"])
                    part = os.path.join(HERE, ".part-test-depth.png")
                    depth.save(part, "PNG")
                    os.replace(part, SAVED)
                    print(f"  depth {len(times)}: {job['seconds']:.2f} seconds")
                    showing = "depth"
                else:
                    time.sleep(0.03)

            else:
                image.paste(depth if showing == "depth" else Image.fromarray(photo))
                if showing == "depth":
                    label(draw, 12, f"Depth in {times[-1]:.2f} seconds. Bright is near.", GREEN)
                label(draw, HEIGHT - 12, "B flips photo and depth    A goes back")
                if "B" in pressed:
                    showing = "photo" if showing == "depth" else "depth"
                if "A" in pressed:
                    showing = "viewfinder"

            hat.display()
    except KeyboardInterrupt:
        pass
    finally:
        # Let go of the camera and leave the screen and its light dark. A
        # second ctrl+c is ignored from here, so the tidying always finishes.
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        draw.rectangle((0, 0, WIDTH, HEIGHT), fill=BLACK)
        for tidy in (camera.stop, camera.close, hat.display,
                     lambda: hat.set_backlight(0), lambda: hat.set_led(0, 0, 0)):
            try:
                tidy()
            except Exception:
                pass

    print()
    if times:
        print(f"Depth pictures made: {len(times)}, about {sum(times) / len(times):.2f} seconds each.")
        print(f"The last one is saved as {SAVED}")
    else:
        print("No depth pictures made.")


if __name__ == "__main__":
    main()
