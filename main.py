#!/usr/bin/env python3
"""news-image-20261206 v2 entry runner.

Validates the bundled entry.png (PNG signature, chunk walk with CRC,
IHDR must be 1024x1024, size <= 1 MiB, terminating IEND) and copies it
byte-identically to the output directory. Deterministic, no network.
"""
import os
import struct
import sys
import zlib

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1024 * 1024
EXPECTED_W = 1024
EXPECTED_H = 1024


def fail(message):
    print("ERROR: " + message, file=sys.stderr)
    return 1


def validate_png(data):
    """Return an error string, or None when the PNG is acceptable."""
    if len(data) == 0:
        return "entry.png is empty"
    if len(data) > MAX_BYTES:
        return "entry.png exceeds 1 MiB (%d bytes)" % len(data)
    if data[:8] != PNG_SIGNATURE:
        return "entry.png does not start with the PNG signature"
    pos = 8
    saw_ihdr = False
    saw_iend = False
    first = True
    while pos < len(data):
        if pos + 8 > len(data):
            return "truncated chunk header at offset %d" % pos
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        end = pos + 8 + length
        if end + 4 > len(data):
            return "truncated chunk %r at offset %d" % (ctype, pos)
        payload = data[pos + 8:end]
        (stored_crc,) = struct.unpack(">I", data[end:end + 4])
        actual_crc = zlib.crc32(ctype + payload) & 0xFFFFFFFF
        if actual_crc != stored_crc:
            return "CRC mismatch in chunk %r" % ctype
        if first and ctype != b"IHDR":
            return "first chunk is not IHDR"
        if ctype == b"IHDR":
            if length != 13:
                return "IHDR length is not 13"
            width, height = struct.unpack(">II", payload[:8])
            if width != EXPECTED_W or height != EXPECTED_H:
                return "IHDR is %dx%d, expected %dx%d" % (
                    width, height, EXPECTED_W, EXPECTED_H)
            saw_ihdr = True
        if ctype == b"IEND":
            saw_iend = True
            pos = end + 4
            break
        first = False
        pos = end + 4
    if not saw_ihdr:
        return "missing IHDR chunk"
    if not saw_iend:
        return "missing IEND chunk"
    if pos != len(data):
        return "trailing bytes after IEND (%d)" % (len(data) - pos)
    return None


def find_source():
    """Locate entry.png next to this script (fallback: cwd)."""
    here = os.path.dirname(os.path.abspath(__file__))
    candidate = os.path.join(here, "entry.png")
    if os.path.isfile(candidate):
        return candidate
    if os.path.isfile("entry.png"):
        return "entry.png"
    return candidate


def output_path():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    return os.path.join(out_dir, "entry.png")


def main():
    src = find_source()
    try:
        with open(src, "rb") as fh:
            data = fh.read()
    except OSError as exc:
        return fail("cannot read %s: %s" % (src, exc))
    problem = validate_png(data)
    if problem is not None:
        return fail(problem)
    dst = output_path()
    try:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as fh:
            fh.write(data)
    except OSError as exc:
        return fail("cannot write %s: %s" % (dst, exc))
    print("OK: wrote %d bytes to %s" % (len(data), dst))
    return 0


if __name__ == "__main__":
    sys.exit(main())
