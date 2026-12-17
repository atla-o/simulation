#!/usr/bin/env python3
"""Bake the island jump-flood shore field at about 4 m per texel.

Same mapping as godot/scripts/shore.gd. The red channel is metres / 64.
"""

import struct
import zlib
from pathlib import Path

N = 1024
SCALE = 64.0
WATER = 348.59


def load_u16(path, hmin, hmax):
    raw = path.read_bytes()
    count = len(raw) // 2
    span = max(hmax - hmin, 0.001)
    out = [0.0] * count
    for i in range(count):
        u = struct.unpack_from("<H", raw, i * 2)[0]
        out[i] = hmin + (u / 65535.0) * span
    return out


def build(heights, cols, rows, water_y, world_span):
    land = bytearray(N * N)
    for j in range(N):
        field_r = rows - 1 - int(round(j / (N - 1) * (rows - 1)))
        field_r = max(0, min(rows - 1, field_r))
        row = field_r * cols
        for i in range(N):
            field_c = int(round(i / (N - 1) * (cols - 1)))
            field_c = max(0, min(cols - 1, field_c))
            land[j * N + i] = 1 if heights[row + field_c] > water_y + 0.05 else 0
    ax = [-1] * (N * N)
    ay = [-1] * (N * N)
    for i, flag in enumerate(land):
        if flag:
            ax[i] = i % N
            ay[i] = i // N
    bx = ax[:]
    by = ay[:]
    step = N >> 1
    src_x, src_y = ax, ay
    dst_x, dst_y = bx, by
    metres = world_span / float(N)
    while step >= 1:
        for y in range(N):
            y_base = y * N
            for x in range(N):
                best = 1.0e12
                sx = -1
                sy = -1
                for oy in (-step, 0, step):
                    yy = y + oy
                    if yy < 0 or yy >= N:
                        continue
                    row = yy * N
                    for ox in (-step, 0, step):
                        xx = x + ox
                        if xx < 0 or xx >= N:
                            continue
                        seed_x = src_x[row + xx]
                        if seed_x < 0:
                            continue
                        seed_y = src_y[row + xx]
                        dx = seed_x - x
                        dy = seed_y - y
                        d = dx * dx + dy * dy
                        if d < best:
                            best = d
                            sx = seed_x
                            sy = seed_y
                dst_x[y_base + x] = sx
                dst_y[y_base + x] = sy
        src_x, dst_x = dst_x, src_x
        src_y, dst_y = dst_y, src_y
        step >>= 1
    rgb = bytearray(N * N * 3)
    for y in range(N):
        row = y * N
        for x in range(N):
            sx2 = src_x[row + x]
            dist = 0.0
            if sx2 >= 0:
                dx2 = sx2 - x
                dy2 = src_y[row + x] - y
                dist = (dx2 * dx2 + dy2 * dy2) ** 0.5 * metres
            u = max(0.0, min(1.0, dist / SCALE))
            byte = int(round(u * 255.0))
            o = (y * N + x) * 3
            rgb[o] = byte
            rgb[o + 1] = byte
            rgb[o + 2] = byte
    return rgb


def write_png(path, rgb):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = bytearray()
    stride = N * 3
    # PNG row 0 is the top, matching Godot Image.set_pixel y = 0.
    for row in range(N):
        raw.append(0)
        raw.extend(rgb[row * stride:(row + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", N, N, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")
    path.write_bytes(png)


def main():
    root = Path(__file__).resolve().parents[2] / "godot" / "data"
    heights = load_u16(root / "ile.u16", 348.2874755859375, 616.302490234375)
    span = (2000 - 1) * 2.0
    rgb = build(heights, 2000, 2000, WATER, span)
    out = root / "ile_shore.png"
    write_png(out, rgb)
    print(out, out.stat().st_size, "texel_m", round(span / N, 2))


if __name__ == "__main__":
    main()
