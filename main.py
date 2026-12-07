"""Entry builder for news-image-20261207.

Validates the bundled entry.png against the competition rules (PNG format,
1 MiB size cap, 1024x1024 pixel cap) and copies it byte-for-byte into the
output directory. No re-encoding, no network. Running it twice must produce
identical bytes, which a plain copy guarantees.
"""

import hashlib
import json
import os
import sys
from pathlib import Path

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
SIZE_LIMIT = 1024 * 1024
PIXEL_LIMIT = 1024


def fail(message):
    print(json.dumps({"ok": False, "error": message}))
    return 1


def read_header(path):
    """Return (width, height) parsed from the IHDR chunk, or None."""
    with path.open("rb") as fh:
        header = fh.read(26)
    if header[:8] != PNG_MAGIC or header[12:16] != b"IHDR":
        return None
    width = int.from_bytes(header[16:20], "big")
    height = int.from_bytes(header[20:24], "big")
    return width, height


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 16), b""):
            sha.update(block)
    return sha.hexdigest()


def run():
    here = Path(__file__).resolve().parent
    source = here / "entry.png"

    if not source.is_file():
        return fail(f"missing source image: {source}")

    byte_count = source.stat().st_size
    if byte_count > SIZE_LIMIT:
        return fail(f"image is {byte_count} bytes, limit is {SIZE_LIMIT}")

    dims = read_header(source)
    if dims is None:
        return fail("source is not a valid PNG (bad magic or IHDR)")
    width, height = dims
    if width > PIXEL_LIMIT or height > PIXEL_LIMIT:
        return fail(f"image is {width}x{height}, limit is {PIXEL_LIMIT}x{PIXEL_LIMIT}")

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or here / "out")
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"

    with source.open("rb") as src, target.open("wb") as dst:
        for block in iter(lambda: src.read(1 << 16), b""):
            dst.write(block)

    if target.stat().st_size != byte_count:
        return fail("copied file size differs from source")
    if digest(target) != digest(source):
        return fail("copied file checksum differs from source")

    print(json.dumps({
        "ok": True,
        "written": str(target),
        "width": width,
        "height": height,
        "bytes": byte_count,
        "sha256": digest(target),
    }))
    return 0


if __name__ == "__main__":
    sys.exit(run())
