#!/usr/bin/env python3
"""Entrypoint for the news-image-20261206 make.fun entry.

The entry image ships in this repository as entry.png. This script checks
that the file really is a PNG inside the competition limits (no larger
than 1024x1024 pixels and 1 MiB) and then copies it, byte for byte, into
the grader output directory named by MAKEFUN_OUTPUT_DIR (falling back to
/output when the variable is unset).
"""

import hashlib
import os
import struct
import sys
import zlib
from pathlib import Path

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
LIMIT_BYTES = 1024 * 1024
LIMIT_PIXELS = 1024


def stop(reason):
    sys.stderr.write("entry.png rejected: " + reason + "\n")
    raise SystemExit(1)


def inspect_png(blob):
    """Return (width, height) after walking every chunk and its CRC."""
    if len(blob) > LIMIT_BYTES:
        stop("file is %d bytes, limit is %d" % (len(blob), LIMIT_BYTES))
    if blob[:8] != PNG_MAGIC:
        stop("first eight bytes are not the PNG signature")
    width = height = None
    finished = False
    chunks_seen = 0
    offset = 8
    while offset + 12 <= len(blob):
        size = struct.unpack(">I", blob[offset:offset + 4])[0]
        kind = blob[offset + 4:offset + 8]
        end = offset + 12 + size
        if end > len(blob):
            stop("chunk %s runs past end of file" % kind.decode("latin1"))
        payload = blob[offset + 8:offset + 8 + size]
        stored_crc = struct.unpack(">I", blob[offset + 8 + size:end])[0]
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != stored_crc:
            stop("chunk %s fails its CRC" % kind.decode("latin1"))
        chunks_seen += 1
        if kind == b"IHDR":
            width, height = struct.unpack(">II", payload[:8])
            bit_depth, colour_type = payload[8], payload[9]
            if bit_depth not in (1, 2, 4, 8, 16) or colour_type not in (0, 2, 3, 4, 6):
                stop("implausible IHDR depth/colour %d/%d" % (bit_depth, colour_type))
        if kind == b"IEND":
            finished = True
            break
        offset = end
    if width is None:
        stop("no IHDR chunk")
    if not finished:
        stop("no IEND chunk")
    if width > LIMIT_PIXELS or height > LIMIT_PIXELS:
        stop("image is %dx%d, limit is %dx%d" % (width, height, LIMIT_PIXELS, LIMIT_PIXELS))
    return width, height, chunks_seen


def main():
    repo_dir = Path(__file__).resolve().parent
    image_path = repo_dir / "entry.png"
    if not image_path.exists():
        stop("entry.png not found next to main.py")
    blob = image_path.read_bytes()
    width, height, chunks_seen = inspect_png(blob)
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    out_dir.mkdir(parents=True, exist_ok=True)
    destination = out_dir / "entry.png"
    destination.write_bytes(blob)
    digest = hashlib.sha256(blob).hexdigest()[:16]
    print("entry.png ok: %dx%d, %d bytes, %d chunks, sha256[:16]=%s -> %s"
          % (width, height, len(blob), chunks_seen, digest, destination))


if __name__ == "__main__":
    main()
