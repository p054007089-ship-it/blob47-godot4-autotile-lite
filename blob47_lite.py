#!/usr/bin/env python3
"""
Blob47 Lite (MIT code, CC0 art) - 47-tile minimal blob autotile: one free theme + bitmask tools.
Python 3.9+ standard library only.

  masks                     print the 47 canonical masks (256 -> 47)
  table                     print all 256 raw neighbourhoods and the tile each one maps to
  gen [--size 16|32|both] [--out DIR]
                            write the free 'Stone Dungeon' 47-tile sheet(s) as PNG (binary alpha)
  verify PNG [--size 16|32] check a sheet: dimensions, binary alpha, 47 unique tiles, empty 48th slot

Exit codes: 0 ok, 1 verification problems, 2 usage / input error.
All pixels are procedural integer geometry. No generative AI art.
"""

from __future__ import annotations

import argparse
import os
import struct
import sys
import zlib

N, NE, E, SE, S_, SW, W, NW = 1, 2, 4, 8, 16, 32, 64, 128
COLS, ROWS = 8, 6


def canonical(mask: int) -> int:
    """Clear a diagonal bit unless BOTH adjacent side bits are set."""
    m = mask & 255
    if not (m & N and m & E):
        m &= ~NE
    if not (m & E and m & S_):
        m &= ~SE
    if not (m & S_ and m & W):
        m &= ~SW
    if not (m & W and m & N):
        m &= ~NW
    return m & 255


MASKS = sorted({canonical(m) for m in range(256)})
assert len(MASKS) == 47

THEME = {"name": "Stone Dungeon", "seed": 11, "base": (88, 92, 110), "alt1": (104, 109, 130), "alt2": (70, 74, 92),
         "outline": (24, 26, 38), "edge": (112, 118, 142)}


def hash32(x: int, y: int, seed: int) -> int:
    h = (x * 374761393 + y * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return h ^ (h >> 16)


def fill_color(gx: int, gy: int):
    v = hash32(gx & 15, gy & 15, THEME["seed"]) & 255
    return THEME["alt2"] if v < 20 else (THEME["alt1"] if v < 64 else THEME["base"])


def _solid_in_tile(x: int, y: int, size: int, mask: int) -> bool:
    u = size // 16
    r = n = 3 * u
    top, left = y < size // 2, x < size // 2
    mx, my = (x if left else size - 1 - x), (y if top else size - 1 - y)
    vert = bool(mask & (N if top else S_))
    horiz = bool(mask & (W if left else E))
    diag = bool(mask & ((NW if left else NE) if top else (SW if left else SE)))
    if not vert and not horiz:
        if mx < r and my < r and (2 * r - (2 * mx + 1)) ** 2 + (2 * r - (2 * my + 1)) ** 2 > 4 * r * r:
            return False
    elif vert and horiz and not diag:
        if mx < n and my < n and (2 * mx + 1) ** 2 + (2 * my + 1) ** 2 < 4 * n * n:
            return False
    return True


def _solid_ext(x: int, y: int, size: int, mask: int) -> bool:
    if 0 <= x < size and 0 <= y < size:
        return _solid_in_tile(x, y, size, mask)
    xl, xr, yt, yb = x < 0, x >= size, y < 0, y >= size
    if (xl or xr) and (yt or yb):
        bit = (NW if xl else NE) if yt else (SW if xl else SE)
    elif xl:
        bit = W
    elif xr:
        bit = E
    elif yt:
        bit = N
    else:
        bit = S_
    return bool(mask & bit)


def render_tile(size: int, mask: int) -> bytearray:
    assert size in (16, 32)
    u = size // 16
    mask = canonical(mask)
    pad = 3 * u
    side = size + 2 * pad
    solid = [[_solid_ext(gx - pad, gy - pad, size, mask) for gx in range(side)] for gy in range(side)]
    pre = [[0] * (side + 1) for _ in range(side + 1)]
    for gy in range(side):
        run = 0
        for gx in range(side):
            run += 0 if solid[gy][gx] else 1
            pre[gy + 1][gx + 1] = pre[gy][gx + 1] + run

    def empties(x0, y0, x1, y1):
        return pre[y1 + 1][x1 + 1] - pre[y0][x1 + 1] - pre[y1 + 1][x0] + pre[y0][x0]

    out = bytearray(size * size * 4)
    for y in range(size):
        for x in range(size):
            gx, gy = x + pad, y + pad
            if not solid[gy][gx]:
                continue
            c = None
            for d in range(1, 2 * u + 1):
                if empties(gx - d, gy - d, gx + d, gy + d) > 0:
                    c = d
                    break
            if c is not None and c <= u:
                col = THEME["outline"]
            elif c is not None:
                col = THEME["edge"]
            else:
                col = fill_color(x // u, y // u)
            i = (y * size + x) * 4
            out[i], out[i + 1], out[i + 2], out[i + 3] = col[0], col[1], col[2], 255
    return out


def render_sheet(size: int):
    w, h = COLS * size, ROWS * size
    sheet = bytearray(w * h * 4)
    for idx, m in enumerate(MASKS):
        tile = render_tile(size, m)
        cx, cy = idx % COLS, idx // COLS
        for y in range(size):
            dst = ((cy * size + y) * w + cx * size) * 4
            sheet[dst:dst + size * 4] = tile[y * size * 4:(y + 1) * size * 4]
    return w, h, sheet


def png_encode(w: int, h: int, rgba: bytes) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += rgba[y * w * 4:(y + 1) * w * 4]
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def png_decode(data: bytes):
    """8-bit RGBA or RGB, non-interlaced PNG -> (w, h, RGBA bytes)."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, w, h, ct, idat = 8, 0, 0, 0, b""
    while pos < len(data):
        ln, = struct.unpack(">I", data[pos:pos + 4])
        tag, body = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if tag == b"IHDR":
            w, h, bd, ct, _c, _f, il = struct.unpack(">IIBBBBB", body)
            if bd != 8 or ct not in (2, 6) or il != 0:
                raise ValueError("only 8-bit RGB/RGBA non-interlaced PNG is supported")
        elif tag == b"IDAT":
            idat += body
        elif tag == b"IEND":
            break
    bpp = 4 if ct == 6 else 3
    raw, stride = zlib.decompress(idat), w * bpp
    prev, p, out = bytearray(stride), 0, bytearray()
    for _ in range(h):
        f, line = raw[p], bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + ((a + b) >> 1)) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if (pa <= pb and pa <= pc) else (b if pb <= pc else c))) & 255
        prev = line
        if bpp == 4:
            out += line
        else:
            for i in range(0, stride, 3):
                out += line[i:i + 3] + b"\xff"
    return w, h, bytes(out)


def verify_png(path: str, size: int) -> list:
    with open(path, "rb") as fh:
        w, h, rgba = png_decode(fh.read())
    if (w, h) != (COLS * size, ROWS * size):
        return [f"unexpected size {w}x{h}, expected {COLS * size}x{ROWS * size}"]
    problems = []
    bad = sorted(set(rgba[3::4]) - {0, 255})
    if bad:
        problems.append(f"non-binary alpha values: {bad[:5]}")
    seen = {}
    for idx in range(COLS * ROWS):
        cx, cy = idx % COLS, idx // COLS
        block = b"".join(rgba[((cy * size + y) * w + cx * size) * 4:((cy * size + y) * w + cx * size + size) * 4] for y in range(size))
        if idx >= 47:
            if any(block[3::4]):
                problems.append("slot 48 should be empty")
            continue
        if not any(block[3::4]):
            problems.append(f"tile {idx} is fully transparent")
        if block in seen:
            problems.append(f"tile {idx} duplicates tile {seen[block]}")
        seen[block] = idx
    if len(seen) != 47:
        problems.append(f"{len(seen)} unique tiles, expected 47")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="blob47-lite")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("masks")
    sub.add_parser("table")
    g = sub.add_parser("gen")
    g.add_argument("--size", default="both", choices=["16", "32", "both"])
    g.add_argument("--out", default="tiles")
    v = sub.add_parser("verify")
    v.add_argument("png")
    v.add_argument("--size", type=int, default=16, choices=[16, 32])
    try:
        a = ap.parse_args(argv)
    except SystemExit as se:
        return int(se.code) if isinstance(se.code, int) else 2
    if a.cmd == "masks":
        for i, m in enumerate(MASKS):
            print(f"{i:>2}  mask={m:>3}  bits={format(m, '08b')}  (col {i % COLS}, row {i // COLS})")
        return 0
    if a.cmd == "table":
        for raw in range(256):
            c = canonical(raw)
            print(f"raw {raw:>3} -> mask {c:>3} -> tile {MASKS.index(c):>2}")
        return 0
    if a.cmd == "gen":
        sizes = [16, 32] if a.size == "both" else [int(a.size)]
        for s in sizes:
            d = os.path.join(a.out, str(s))
            os.makedirs(d, exist_ok=True)
            w, h, rgba = render_sheet(s)
            p = os.path.join(d, f"stone_dungeon_blob47_{s}.png")
            with open(p, "wb") as fh:
                fh.write(png_encode(w, h, bytes(rgba)))
            print("wrote", p)
        return 0
    if not os.path.isfile(a.png):
        print(f"file not found: {a.png}", file=sys.stderr)
        return 2
    try:
        problems = verify_png(a.png, a.size)
    except (ValueError, zlib.error, struct.error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for p in problems:
        print("[PROBLEM] " + p)
    print("OK: 47 unique tiles, binary alpha" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
