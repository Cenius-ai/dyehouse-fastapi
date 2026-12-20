"""A tiny stdlib PNG encoder used to generate the seeded swatch photos.

Keeps the repository free of binary assets and needs no image library: each seed
photo is a plant colour rendered as woven cloth with a soft top-to-bottom light
fall, which reads as a real dyed swatch at thumbnail size.
"""

from __future__ import annotations

import struct
import zlib

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _hex_to_rgb(colour: str) -> tuple[int, int, int]:
    value = colour.strip().lstrip("#")
    if len(value) != 6:
        raise ValueError(f"expected a 6-digit hex colour, got {colour!r}")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _chunk(tag: bytes, payload: bytes) -> bytes:
    return (
        struct.pack(">I", len(payload))
        + tag
        + payload
        + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
    )


def weave_png(colour: str, width: int = 480, height: int = 360) -> bytes:
    """Encode a woven-cloth image in the given colour as PNG bytes."""
    red, green, blue = _hex_to_rgb(colour)
    rows = bytearray()
    last_row = max(height - 1, 1)
    for y in range(height):
        rows.append(0)  # filter type: none
        light = 1.0 - 0.16 * (y / last_row)
        band = (y // 6) % 2
        for x in range(width):
            shade = light if ((x // 6) + band) % 2 == 0 else light * 0.9
            rows.append(min(255, int(red * shade + 0.5)))
            rows.append(min(255, int(green * shade + 0.5)))
            rows.append(min(255, int(blue * shade + 0.5)))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit truecolour RGB
    return (
        PNG_SIGNATURE
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(bytes(rows), 9))
        + _chunk(b"IEND", b"")
    )


def is_png(data: bytes) -> bool:
    return data.startswith(PNG_SIGNATURE)
