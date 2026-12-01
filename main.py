#!/usr/bin/env python3
# Cutest Dog Picture Showdown, entry for make.fun.
#
# What this program does: it takes the AI-generated dog portrait that
# ships beside it in this repository (dog-1024.jpg) and hands it to the
# grader as /output/entry.png. The portrait is a fluffy golden
# retriever puppy with a small red bow, peeking out of a cream knitted
# blanket with one paw lifted, looking straight into the camera.
#
# The gate only accepts a whole PNG or JPEG of at most 1 MiB and at
# most 1024 by 1024 pixels, so the program measures the picture before
# it writes anything: a bad picture stops the run here with a clear
# message instead of submitting an entry the gate would refuse.
#
# Standard library only, no network. Usage:
#   python3 main.py [--output out]
# With no arguments it writes to MAKEFUN_OUTPUT_DIR, or /output when
# that is unset, which is how the grader runs it: python3 -P -s main.py
import argparse
import os
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_PICTURE = HERE / "dog-1024.jpg"
BYTE_LIMIT = 1_048_576
SIDE_LIMIT = 1024
# JPEG start-of-frame markers that carry width and height.
SOF_MARKERS = {0xC0, 0xC1, 0xC2}


def fail(message):
    """Stop the run with a message the grader log can show."""
    raise SystemExit(f"dog entry: {message}")


def jpeg_dimensions(blob):
    """Return (width, height) of a JPEG byte string, or stop the run."""
    if len(blob) < 4 or blob[0] != 0xFF or blob[1] != 0xD8:
        fail("picture does not start with the JPEG SOI marker")
    cursor = 2
    while cursor + 4 <= len(blob):
        if blob[cursor] != 0xFF:
            fail(f"bad JPEG marker byte at offset {cursor}")
        marker = blob[cursor + 1]
        if marker == 0xD9:  # end of image, no size frame found
            break
        if marker == 0xD8 or 0xD0 <= marker <= 0xD7:
            cursor += 2
            continue
        segment_len = struct.unpack(">H", blob[cursor + 2:cursor + 4])[0]
        if segment_len < 2 or cursor + 2 + segment_len > len(blob):
            fail("truncated JPEG segment")
        if marker in SOF_MARKERS:
            height = struct.unpack(">H", blob[cursor + 5:cursor + 7])[0]
            width = struct.unpack(">H", blob[cursor + 7:cursor + 9])[0]
            return width, height
        cursor += 2 + segment_len
    fail("no JPEG start-of-frame marker found")


def check_picture(blob):
    """Enforce the gate's size and dimension limits on the picture."""
    if len(blob) > BYTE_LIMIT:
        fail(f"picture is {len(blob)} bytes, gate allows at most {BYTE_LIMIT}")
    width, height = jpeg_dimensions(blob)
    if width <= 0 or height <= 0:
        fail(f"picture has impossible dimensions {width}x{height}")
    if width > SIDE_LIMIT or height > SIDE_LIMIT:
        fail(f"picture is {width}x{height}, gate allows at most "
             f"{SIDE_LIMIT}x{SIDE_LIMIT}")
    return width, height


def build_entry(output_dir):
    blob = SOURCE_PICTURE.read_bytes()
    width, height = check_picture(blob)
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "entry.png"
    if target.resolve() == SOURCE_PICTURE.resolve():
        fail("output folder must not be the picture's own folder")
    target.write_bytes(blob)
    # Re-read what was actually written and measure it again: a short or
    # corrupted write should fail this run, not the grader's gate.
    written = target.read_bytes()
    if written != blob:
        fail("bytes on disk differ from the checked picture")
    rw, rh = jpeg_dimensions(written)
    if (rw, rh) != (width, height):
        fail(f"written picture measures {rw}x{rh}, expected {width}x{height}")
    print(f"wrote {target} ({len(blob)} bytes, {width}x{height} JPEG)")
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Write the dog portrait out as entry.png.")
    parser.add_argument("--output", default=None,
                        help="folder to write entry.png into; without it, MAKEFUN_OUTPUT_DIR, else /output")
    args = parser.parse_args(argv)
    if not SOURCE_PICTURE.exists():
        fail(f"missing picture file {SOURCE_PICTURE.name}")
    build_entry(Path(args.output or os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
