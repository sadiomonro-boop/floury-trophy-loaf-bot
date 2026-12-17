#!/usr/bin/env python3
"""Emit the entry picture for the robot-baker image bounty.

The scene ships as a static asset beside this program. At run time the
program validates the asset against the gate (a whole 1024x1024 PNG or
JPEG, at most 1 MiB) and copies it to /output/entry.png. No network,
no third-party packages: only the standard library.
"""

import os
import shutil
import struct
import sys

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1024 * 1024
ASSET_RELATIVE = os.path.join("assets", "loaf-scene.jpg")
OUTPUT_PATH = os.path.join(os.sep, "output", "entry.png")


def repo_root():
    """Directory holding this file, wherever the grader unpacked it."""
    return os.path.dirname(os.path.abspath(__file__))


def jpeg_dimensions(data):
    """Return (width, height) parsed from JPEG start-of-frame markers."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("asset is not a JPEG (missing SOI marker)")
    pos = 2
    sof_markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                   0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG marker stream")
        marker = data[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        segment_length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if segment_length < 2:
            raise ValueError("corrupt JPEG segment length")
        if marker in sof_markers:
            height, width = struct.unpack(
                ">HH", data[pos + 5:pos + 9])
            return width, height
        if marker == 0xDA:
            break
        pos += 2 + segment_length
    raise ValueError("no JPEG start-of-frame marker found")


def png_dimensions(data):
    """Return (width, height) parsed from a PNG IHDR chunk."""
    signature = b"\x89PNG\r\n\x1a\n"
    if len(data) < 24 or not data.startswith(signature):
        raise ValueError("asset is not a PNG (bad signature)")
    if data[12:16] != b"IHDR":
        raise ValueError("PNG is missing its IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def validate_asset(path):
    """Check the shipped picture against every gate condition."""
    size = os.path.getsize(path)
    if size == 0:
        raise ValueError("asset is empty")
    if size > MAX_BYTES:
        raise ValueError(
            "asset is %d bytes, over the %d byte cap" % (size, MAX_BYTES))
    with open(path, "rb") as handle:
        data = handle.read()
    if data[:2] == b"\xff\xd8":
        if data[-2:] != b"\xff\xd9":
            raise ValueError("JPEG is truncated (missing EOI marker)")
        width, height = jpeg_dimensions(data)
        kind = "JPEG"
    elif data[:8] == b"\x89PNG\r\n\x1a\n":
        width, height = png_dimensions(data)
        kind = "PNG"
    else:
        raise ValueError("asset is neither PNG nor JPEG")
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            "asset is %dx%d, gate wants %dx%d"
            % (width, height, EXPECTED_WIDTH, EXPECTED_HEIGHT))
    return kind, width, height, size


def emit(asset_path, output_path):
    """Copy the validated asset to the output path, creating dirs."""
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    shutil.copyfile(asset_path, output_path)
    written = os.path.getsize(output_path)
    if written != os.path.getsize(asset_path):
        raise IOError("output copy size does not match the asset")
    # Re-validate what actually landed on disk, not just the source,
    # so a short or corrupted copy can never pass silently.
    validate_asset(output_path)
    return written


def main(argv):
    if len(argv) > 2:
        print("usage: main.py [output-path]", file=sys.stderr)
        return 2
    asset_path = os.path.join(repo_root(), ASSET_RELATIVE)
    output_path = argv[1] if len(argv) > 1 else OUTPUT_PATH
    if not os.path.isfile(asset_path):
        print("missing asset: %s" % asset_path, file=sys.stderr)
        return 1
    try:
        kind, width, height, size = validate_asset(asset_path)
        written = emit(asset_path, output_path)
    except (OSError, ValueError) as error:
        print("entry failed: %s" % error, file=sys.stderr)
        return 1
    print("wrote %s (%s %dx%d, %d bytes)"
          % (output_path, kind, width, height, written))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
