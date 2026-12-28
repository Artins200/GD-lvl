#!/usr/bin/env python3
"""
Pure-Python renderer for MONOLITH level_string.txt -> preview.png
Parses actual GD objects and kS38 color channels (with real additive blending)
so both the creator and GitHub PR diffs can visually inspect the level.
"""

import math
import struct
import zlib
from pathlib import Path


def write_png(path: Path, width: int, height: int, rgb: bytearray):
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        start = y * stride
        raw.extend(rgb[start:start + stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")
    path.write_bytes(png)


def parse_colors(header: str):
    colors = {}
    parts = header.split(",")
    for i in range(0, len(parts) - 1, 2):
        if parts[i] == "kS38":
            for entry in parts[i + 1].split("|"):
                if not entry:
                    continue
                kv = entry.split("_")
                d = {kv[j]: kv[j + 1] for j in range(0, len(kv) - 1, 2)}
                cid = int(d.get("6", 0))
                colors[cid] = (
                    int(d.get("1", 255)),
                    int(d.get("2", 255)),
                    int(d.get("3", 255)),
                    int(d.get("5", 0)) == 1,
                    float(d.get("7", 1.0)),
                )
    return colors


def parse_objects(raw: str):
    parts = [p for p in raw.split(";") if p.strip()]
    header = parts[0]
    colors = parse_colors(header)
    objs = []
    for p in parts[1:]:
        kv = p.split(",")
        d = {}
        for i in range(0, len(kv) - 1, 2):
            try:
                d[int(kv[i])] = float(kv[i + 1])
            except ValueError:
                pass
        if 1 in d and 2 in d and 3 in d:
            objs.append(d)
    return colors, objs


class Canvas:
    def __init__(self, w: int, h: int, bg=(10, 10, 12)):
        self.w = w
        self.h = h
        self.buf = bytearray(bg * (w * h))

    def blend_px(self, x: int, y: int, r: int, g: int, b: int, alpha: float, additive: bool):
        if not (0 <= x < self.w and 0 <= y < self.h) or alpha <= 0.0:
            return
        idx = (y * self.w + x) * 3
        br, bg, bb = self.buf[idx], self.buf[idx + 1], self.buf[idx + 2]
        if additive:
            self.buf[idx] = min(255, int(br + r * alpha))
            self.buf[idx + 1] = min(255, int(bg + g * alpha))
            self.buf[idx + 2] = min(255, int(bb + b * alpha))
        else:
            inv = 1.0 - alpha
            self.buf[idx] = int(br * inv + r * alpha)
            self.buf[idx + 1] = int(bg * inv + g * alpha)
            self.buf[idx + 2] = int(bb * inv + b * alpha)

    def rect(self, cx, cy, half_w, half_h, col, angle_deg=0.0):
        r, g, b, add, op = col
        if abs(angle_deg) < 1e-2:
            x0 = max(0, int(cx - half_w))
            x1 = min(self.w - 1, int(cx + half_w))
            y0 = max(0, int(cy - half_h))
            y1 = min(self.h - 1, int(cy + half_h))
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    self.blend_px(x, y, r, g, b, op, add)
        else:
            rad = math.radians(angle_deg)
            ca, sa = math.cos(rad), math.sin(rad)
            rad_bound = int(math.hypot(half_w, half_h)) + 1
            x0 = max(0, int(cx - rad_bound))
            x1 = min(self.w - 1, int(cx + rad_bound))
            y0 = max(0, int(cy - rad_bound))
            y1 = min(self.h - 1, int(cy + rad_bound))
            for y in range(y0, y1 + 1):
                dy = y - cy
                for x in range(x0, x1 + 1):
                    dx = x - cx
                    lx = dx * ca + dy * sa
                    ly = -dx * sa + dy * ca
                    if abs(lx) <= half_w and abs(ly) <= half_h:
                        self.blend_px(x, y, r, g, b, op, add)

    def border_rect(self, cx, cy, half_w, half_h, col, thickness=1):
        r, g, b, add, op = col
        x0, x1 = int(cx - half_w), int(cx + half_w)
        y0, y1 = int(cy - half_h), int(cy + half_h)
        for t in range(thickness):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                self.blend_px(x, y0 + t, r, g, b, op, add)
                self.blend_px(x, y1 - t, r, g, b, op, add)
            for y in range(max(0, y0), min(self.h, y1 + 1)):
                self.blend_px(x0 + t, y, r, g, b, op, add)
                self.blend_px(x1 - t, y, r, g, b, op, add)

    def radial_glow(self, cx, cy, radius, col):
        r, g, b, add, op = col
        r2 = radius * radius
        x0 = max(0, int(cx - radius))
        x1 = min(self.w - 1, int(cx + radius))
        y0 = max(0, int(cy - radius))
        y1 = min(self.h - 1, int(cy + radius))
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                d2 = dx * dx + dy * dy
                if d2 < r2:
                    t = 1.0 - math.sqrt(d2) / radius
                    self.blend_px(x, y, r, g, b, op * t * t, add)

    def edge_glow(self, cx, cy, half_w, height, col, flip_down=False):
        r, g, b, add, op = col
        x0 = max(0, int(cx - half_w))
        x1 = min(self.w - 1, int(cx + half_w))
        for dy in range(int(height)):
            t = 1.0 - (dy / max(1.0, height))
            y = int(cy + dy) if flip_down else int(cy - dy)
            if 0 <= y < self.h:
                for x in range(x0, x1 + 1):
                    self.blend_px(x, y, r, g, b, op * t * t, add)

    def saw(self, cx, cy, radius, col, teeth=8):
        r, g, b, add, op = col
        outer = radius
        inner = radius * 0.62
        x0 = max(0, int(cx - outer))
        x1 = min(self.w - 1, int(cx + outer))
        y0 = max(0, int(cy - outer))
        y1 = min(self.h - 1, int(cy + outer))
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                dist = math.hypot(dx, dy)
                if dist > outer:
                    continue
                ang = math.atan2(dy, dx)
                tooth = 0.5 + 0.5 * math.cos(ang * teeth)
                lim = inner + (outer - inner) * (tooth ** 1.4)
                if dist <= lim:
                    self.blend_px(x, y, r, g, b, op, add)

    def spike(self, cx, cy, size, fill_col, outline_col, flip_y=False):
        half = size / 2.0
        for row in range(int(size)):
            t = row / max(1.0, size - 1)
            hw = half * (1.0 - t)
            y = int(cy - half + row) if flip_y else int(cy + half - row)
            if not (0 <= y < self.h):
                continue
            for x in range(max(0, int(cx - hw)), min(self.w, int(cx + hw) + 1)):
                if abs(x - cx) >= hw - 1.4 or row == 0 or row >= size - 2:
                    self.blend_px(x, y, outline_col[0], outline_col[1], outline_col[2], outline_col[4], outline_col[3])
                else:
                    self.blend_px(x, y, fill_col[0], fill_col[1], fill_col[2], fill_col[4], fill_col[3])


def render_slice(canvas: Canvas, colors, objs, x_min, x_max, y_min, y_max, vp_y0, vp_y1):
    vp_h = vp_y1 - vp_y0
    sx = canvas.w / (x_max - x_min)
    sy = vp_h / (y_max - y_min)
    s = min(sx, sy)
    # Use uniform 1:1 GD scale centered in viewport so blocks stay true squares
    cx_w = (x_min + x_max) * 0.5
    cy_w = (y_min + y_max) * 0.5

    def to_px(wx, wy):
        return canvas.w * 0.5 + (wx - cx_w) * s, (vp_y0 + vp_h * 0.5) - (wy - cy_w) * s

    def get_col(cid, default=(220, 220, 228, False, 1.0)):
        return colors.get(int(cid), default)

    # Sort strictly by z-layer then z-order
    visible = [o for o in objs if x_min - 90 <= o[2] <= x_max + 90 and y_min - 90 <= o[3] <= y_max + 90]
    visible.sort(key=lambda o: (o.get(24, 0), o.get(25, 0)))

    for o in visible:
        oid = int(o[1])
        wx, wy = o[2], o[3]
        px, py = to_px(wx, wy)
        sc = o.get(32, 1.0)
        rot = o.get(6, 0.0)
        c1 = get_col(o.get(21, 1))
        c2 = get_col(o.get(22, 4))
        half = 15.0 * s * sc

        if oid in (1, 2, 83):
            canvas.rect(px, py, half, half, c1)
            canvas.border_rect(px, py, half, half, c2, 1)
        elif oid == 211:
            canvas.rect(px, py, half, half, c1, rot)
        elif oid == 8:
            canvas.spike(px, py, 30.0 * s * sc, c1, c2, flip_y=(o.get(5, 0) == 1))
        elif oid == 103:
            canvas.spike(px, py, 16.0 * s * sc, c1, c2, flip_y=(o.get(5, 0) == 1))
        elif oid == 503:
            canvas.edge_glow(px, py, 16.0 * s, 26.0 * s * sc, c1, flip_down=(abs(rot - 180) < 10))
        elif oid == 505:
            canvas.radial_glow(px, py, 24.0 * s * sc, c1)
        elif oid in (186, 187):
            canvas.saw(px, py, 22.0 * s * sc, c1, teeth=10)
        elif oid == 88:
            canvas.saw(px, py, 20.0 * s * sc, c1, teeth=6)
        elif oid == 98:
            canvas.saw(px, py, 12.0 * s * sc, c1, teeth=8)


def main():
    root = Path(__file__).resolve().parent
    raw = (root / "level_string.txt").read_text(encoding="utf-8")
    colors, objs = parse_objects(raw)

    W, H = 1200, 680
    canvas = Canvas(W, H, bg=(10, 10, 12))

    # Top panel: Opening Ship Corridor (cols 0..24)
    render_slice(canvas, colors, objs, 0, 24 * 30, -15, 11 * 30, 0, 336)

    # Divider line
    for x in range(W):
        for dy in range(8):
            canvas.blend_px(x, 336 + dy, 255, 255, 255, 0.85 if dy in (3, 4) else 0.15, False)

    # Bottom panel: 3D Perspective Section (cols 97..134)
    render_slice(canvas, colors, objs, 97 * 30, 134 * 30, -15, 11 * 30, 344, 680)

    out = root / "preview.png"
    write_png(out, W, H, canvas.buf)
    print(f"Rendered {out} ({W}x{H}, {out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
