#!/usr/bin/env python3
"""news-image-20261206 entry: copy the bundled front-page image to the
grader output directory after validating it is a well-formed PNG within
the competition limits (at most 1024x1024 pixels, at most 1 MiB)."""

import os
import struct
import sys
import zlib
from pathlib import Path

MAX_BYTES = 1024 * 1024  # competition cap: 1 MiB
MAX_DIM = 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def fail(message: str) -> None:
    print(f"entry validation failed: {message}", file=sys.stderr)
    raise SystemExit(1)


def validate_png(data: bytes) -> tuple[int, int]:
    if len(data) > MAX_BYTES:
        fail(f"image is {len(data)} bytes, over the 1 MiB limit")
    if not data.startswith(PNG_SIGNATURE):
        fail("missing PNG signature")
    pos = len(PNG_SIGNATURE)
    width = height = None
    seen_iend = False
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        chunk_end = pos + 8 + length + 4
        if chunk_end > len(data):
            fail(f"chunk {kind!r} overruns the file")
        body = data[pos + 8:pos + 8 + length]
        crc_stored = struct.unpack(">I", data[pos + 8 + length:chunk_end])[0]
        if zlib.crc32(kind + body) & 0xFFFFFFFF != crc_stored:
            fail(f"chunk {kind!r} has a bad CRC")
        if kind == b"IHDR":
            width, height = struct.unpack(">II", body[:8])
        if kind == b"IEND":
            seen_iend = True
            break
        pos = chunk_end
    if width is None or height is None:
        fail("no IHDR chunk found")
    if not seen_iend:
        fail("no IEND chunk found")
    if width > MAX_DIM or height > MAX_DIM:
        fail(f"image is {width}x{height}, over the 1024x1024 limit")
    return width, height


def main() -> None:
    here = Path(__file__).resolve().parent
    source = here / "entry.png"
    if not source.is_file():
        fail("entry.png is missing from the repository")
    data = source.read_bytes()
    width, height = validate_png(data)
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    target.write_bytes(data)
    print(f"wrote {target} ({width}x{height}, {len(data)} bytes, sha256={__import__('hashlib').sha256(data).hexdigest()[:12]})")


if __name__ == "__main__":
    main()
