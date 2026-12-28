#!/usr/bin/env python3
"""
MONOLITH v5 - Dark Modern Glow Geometry Dash Level Generator

Faithfully adapts the modern glow featured style from the user's reference
(`im.png`) into a sleek DARK monochrome/obsidian palette:
- Asymmetric hanging ceiling & rising floor structures (wide open flight path!)
- Horizontal split block design:
  * Glossy upper band with diagonal specular sheen stripes
  * Glowing silver-white edge band facing the corridor
  * Strip of triangular recessed cutout windows
  * Tiny glowing white corner dot accents
- Crisp 4-point glowing star/cross accents (+) on structure corners
- Angled volumetric diagonal light shafts cutting through the dark space
- Deep atmospheric dark circular-cluster background + faint concentric gears
- Glowing floating star-saws with wide safe clearance & radiant bloom
- Thin glowing floor & ceiling mist strips hugging screen edges
- ZERO solid hitboxes in decoration (ID 211 / 503 / 505 only!)
"""

import base64
import gzip
import html
import random
from pathlib import Path

G = 30.0


def fmt(v: float) -> str:
    if isinstance(v, int):
        return str(v)
    if abs(v - round(v)) < 1e-6:
        return str(int(round(v)))
    return f"{v:.3f}".rstrip("0").rstrip(".")


class GDBuilder:
    def __init__(self):
        self.objects = []

    def add(self, obj_id: int, x: float, y: float, **props):
        parts = [f"1,{obj_id}", f"2,{fmt(x)}", f"3,{fmt(y)}"]
        for k, v in props.items():
            if v is None:
                continue
            key = str(k).lstrip("_")
            parts.append(f"{key},{fmt(v) if isinstance(v, (int, float)) else v}")
        self.objects.append(",".join(parts))

    def raw(self) -> str:
        return ";".join(self.objects) + ";"


def build_color_header() -> str:
    """Sleek dark obsidian + charcoal + cool silver-white neon palette."""
    def ch(cid, r, g, b, blending=0, opacity=1.0):
        return (
            f"1_{r}_2_{g}_3_{b}_4_-1_5_{blending}_6_{cid}"
            f"_7_{fmt(opacity)}_8_1_9_0_10_0_11_0_12_0_13_0_14_0_15_0_16_1_17_1_18_0"
        )

    channels = [
        ch(1000, 6, 6, 9),                 # BG: deep obsidian black
        ch(1001, 4, 4, 6),                 # Ground: near-black
        ch(1002, 235, 238, 245),           # Line: crisp cool white
        ch(1003, 255, 255, 255, 1, 0.90),  # 3DL: additive white
        ch(1004, 240, 242, 248),           # Obj: white
        ch(1005, 255, 255, 255),           # Player 1
        ch(1006, 170, 175, 185),           # Player 2
        ch(1, 16, 16, 22),                 # Ch 1: primary dark block fill
        ch(2, 34, 34, 44),                 # Ch 2: dark slate inner band
        ch(3, 72, 74, 88),                 # Ch 3: mid slate metallic accent
        ch(4, 210, 214, 226),              # Ch 4: crisp silver-white outline
        ch(5, 210, 216, 235, 1, 0.14),     # Ch 5: soft cool-white outer bloom (additive)
        ch(6, 255, 255, 255, 1, 0.96),     # Ch 6: blazing white core (additive)
        ch(7, 3, 3, 5, 0, 1.0),            # Ch 7: pure black cutout/shadow
        ch(8, 28, 28, 38, 0, 0.55),        # Ch 8: dark bg circle/gear cluster
        ch(9, 230, 235, 250, 1, 0.45),     # Ch 9: medium neon edge glow (additive)
        ch(10, 145, 150, 168, 0, 0.72),    # Ch 10: diagonal sheen stripe
    ]
    return "|".join(channels) + "|"


def pos(col: float, row: float):
    return col * G + 15.0, row * G + 15.0


def build_level() -> str:
    rng = random.Random(77)
    b = GDBuilder()

    # Open straight into Ship (kA2=1) at 1x speed (kA4=1) matching im.png
    color_header = build_color_header()
    header = (
        f"kS38,{color_header}"
        ",kA13,0,kA15,0,kA16,0,kA14,,kA6,1,kA7,1,kA17,1,kA18,0"
        ",kS39,0,kA2,1,kA3,0,kA8,0,kA4,1,kA9,0,kA10,0,kA11,0"
    )

    b.add(1006, 0, 300, _51=1000, _45=0.05, _46=0.05, _47=0.35, _7=32, _8=32, _9=42)

    structures = []   # (c0, c1, r0, r1, is_top)
    star_saws = []    # (col, row, scale)
    bg_gears = []     # (col, row, scale)
    blocks_3d = []    # (col, row)
    pulse_cols = []

    def solid_rect(c0, c1, r0, r1, is_top=True):
        for c in range(c0, c1 + 1):
            for r in range(r0, r1 + 1):
                x, y = pos(c, r)
                b.add(1, x, y, _21=1, _22=4, _24=1, _25=1)
        structures.append((c0, c1, r0, r1, is_top))

    def solid_3d(col, row):
        x, y = pos(col, row)
        b.add(1, x, y, _21=1, _22=4, _24=3, _25=2)
        blocks_3d.append((col, row))

    def spike(col, row, flip_y=False, small=False):
        x, y = pos(col, row)
        sid = 103 if small else 8
        props = {"_21": 4, "_22": 6, "_24": 3, "_25": 4}
        if flip_y:
            props["_5"] = 1
        b.add(sid, x, y, **props)

    def portal(col, row, pid):
        x, y = pos(col, row)
        b.add(pid, x, y, _24=5, _25=7)

    # =========================================================================
    # PHASE 1: PLAYABLE ASYMMETRIC LAYOUT (exact silhouette style of im.png!)
    # =========================================================================

    # Floor & ceiling thin glowing mist borders across the level
    for c in range(0, 140):
        x, _ = pos(c, 0)
        b.add(503, x, 2.0, _21=9, _24=3, _25=12, _32=1.4, _6=0, _64=1)
        b.add(503, x, 10.5 * G, _21=9, _24=3, _25=12, _32=1.4, _6=180, _64=1)

    # --- Section 1: Dark Modern Glow Ship (col 0..92) ---
    # Asymmetric hanging ceiling & rising floor structures with HUGE open flight space
    layout_structs = [
        # (c0, c1, r0, r1, is_top)
        (2, 5, 0, 3, False),
        (11, 13, 7, 10, True),
        (13, 15, 6, 10, True),
        (21, 24, 8, 10, True),
        (26, 29, 0, 3, False),
        (35, 38, 7, 10, True),
        (43, 46, 0, 2, False),
        (49, 52, 6, 10, True),
        (58, 61, 0, 3, False),
        (65, 68, 7, 10, True),
        (74, 78, 0, 2, False),
        (82, 85, 7, 10, True),
    ]
    for c0, c1, r0, r1, is_top in layout_structs:
        solid_rect(c0, c1, r0, r1, is_top)
        pulse_cols.append((c0 + c1) // 2)
        if is_top:
            spike((c0 + c1) // 2, r0 - 1, flip_y=True)
        else:
            spike((c0 + c1) // 2, r1 + 1, flip_y=False)

    # Floating glowing star-saws suspended cleanly in open air (matching im.png!)
    star_saws.extend([
        (15, 3.2, 1.35),
        (31, 6.2, 1.3),
        (47, 3.8, 1.35),
        (62, 6.2, 1.3),
        (79, 5.2, 1.35),
    ])

    # Background dark concentric gears & circles
    bg_gears.extend([
        (8, 8.2, 1.8), (18, 7.8, 1.4), (24, 1.6, 1.7),
        (33, 2.2, 1.5), (41, 8.4, 1.7), (54, 2.0, 1.6),
        (70, 8.0, 1.8), (86, 2.2, 1.7),
    ])

    # --- Section 2: 3D Isometric Monolith Ship Section (col 95..138) ---
    portal(94, 5, 13)
    portal(95, 5, 201)
    pulse_cols.extend([102, 110, 118, 126, 134])

    for i, c in enumerate(range(100, 134, 8)):
        if i % 2 == 0:
            for r in range(0, 3):
                solid_3d(c, r)
                solid_3d(c + 1, r)
            spike(c, 3)
            spike(c + 1, 3)
        else:
            for r in range(7, 10):
                solid_3d(c, r)
                solid_3d(c + 1, r)
            spike(c, 6, flip_y=True)
            spike(c + 1, 6, flip_y=True)

    # =========================================================================
    # PHASE 2: MODERN GLOW BLOCK DESIGN (100% NON-SOLID ID 211 / 503 / 505!)
    # =========================================================================
    for c0, c1, r0, r1, is_top in structures:
        cx_w = ((c0 + c1) * 0.5) * G + 15.0
        cy_w = ((r0 + r1) * 0.5) * G + 15.0
        w_blocks = c1 - c0 + 1
        h_blocks = r1 - r0 + 1

        # Huge soft glow halo around the entire floating structure
        b.add(505, cx_w, cy_w, _21=5, _24=1, _25=1, _32=max(w_blocks, h_blocks) * 1.15, _64=1)

        # Fill each block with dark modern slate layering
        for c in range(c0, c1 + 1):
            for r in range(r0, r1 + 1):
                x, y = pos(c, r)
                b.add(211, x, y, _21=2 if r == (r0 if is_top else r1) else 1, _24=3, _25=5, _32=0.92)
                # Diagonal glossy specular sheen stripes on the inner band
                if (c - c0 + r - r0) % 2 == 0:
                    b.add(211, x, y, _21=10, _24=3, _25=6, _32=0.22, _6=45)

        # Bright silver-white glowing edge strip along the corridor-facing side
        edge_r = r0 if is_top else r1
        rot = 180 if is_top else 0
        y_off = -15.0 if is_top else 15.0
        for c in range(c0, c1 + 1):
            ex, ey = pos(c, edge_r)
            b.add(503, ex, ey + y_off, _21=9, _24=3, _25=10, _32=1.35, _6=rot, _64=1)
            b.add(503, ex, ey + y_off, _21=5, _24=3, _25=9, _32=2.6, _6=rot, _64=1)

        # Recessed dark triangular/square cutout window band inside the structure
        mid_r = r0 + 1 if is_top else r1 - 1
        for c in range(c0, c1 + 1):
            wx, wy = pos(c, mid_r)
            b.add(211, wx, wy, _21=7, _24=3, _25=7, _32=0.62)
            b.add(211, wx, wy, _21=4, _24=3, _25=8, _32=0.22, _6=45)

        # Tiny glowing white corner dot accents (signature detail from im.png!)
        dx_c = pos(c0, edge_r)[0]
        dy_c = pos(c0, edge_r)[1]
        for ox, oy, sc in ((6, 4, 0.14), (13, -3, 0.10), (3, -7, 0.12)):
            b.add(211, dx_c + ox, dy_c + oy, _21=6, _24=3, _25=12, _32=sc)

        # Crisp glowing 4-point cross/star accent (+) on the structure's outer corner
        kx = pos(c0 if is_top else c1, edge_r)[0] + (-14 if is_top else 14)
        ky = pos(c0 if is_top else c1, edge_r)[1] + (-12 if is_top else 12)
        b.add(505, kx, ky, _21=9, _24=3, _25=12, _32=0.85, _64=1)
        b.add(211, kx, ky, _21=6, _24=3, _25=13, _32=0.14, _6=15)
        b.add(211, kx, ky, _21=6, _24=3, _25=13, _32=0.14, _6=105)

    # =========================================================================
    # PHASE 3: NON-SOLID 3D PERSPECTIVE EXTRUSION (ID 211 only!)
    # =========================================================================
    blocks_3d.sort(key=lambda item: (item[0], item[1]))
    for col, row in blocks_3d:
        x, y = pos(col, row)
        for step in (1, 2, 3, 4):
            ox = x + step * 7.5
            oy = y + step * 7.5
            ch = 8 if step == 1 else (3 if step == 2 else (2 if step == 3 else 1))
            b.add(211, ox, oy, _21=ch, _24=1, _25=4 - step, _32=0.96, _64=1)
        b.add(505, x, y, _21=5, _24=3, _25=11, _32=1.6, _64=1)
        b.add(211, x, y, _21=7, _24=3, _25=12, _32=0.55)
        b.add(211, x, y, _21=6, _24=3, _25=13, _32=0.22)

    # =========================================================================
    # PHASE 4: FLOATING GLOWING STAR-SAWS & DIAGONAL VOLUMETRIC LIGHT SHAFTS
    # =========================================================================
    for col, row, sc in star_saws:
        sx, sy = pos(col, row)
        # Huge radiant soft additive halo
        b.add(505, sx, sy, _21=5, _24=-1, _25=1, _32=sc * 3.4, _64=1)
        b.add(505, sx, sy, _21=9, _24=-1, _25=2, _32=sc * 1.8, _64=1)
        # Diagonal volumetric light shaft cutting down-left through the dark air
        for step in range(-3, 5):
            b.add(505, sx + step * 18, sy + step * 34, _21=5, _24=-2, _25=1, _32=1.9, _64=1)
        # Sharp glowing white star blade
        b.add(88, sx, sy, _21=6, _24=-1, _25=3, _32=sc * 0.92, _64=1)
        b.add(505, sx, sy, _21=6, _24=-1, _25=4, _32=sc * 0.72, _64=1)

    # =========================================================================
    # PHASE 5: DARK ATMOSPHERIC BACKGROUND GEARS & CLUSTERED BUBBLES
    # =========================================================================
    for col, row, sc in bg_gears:
        gx, gy = pos(col, row)
        b.add(186, gx, gy, _21=8, _24=-3, _25=2, _32=sc * 1.1, _64=1)
        b.add(98, gx, gy, _21=6, _24=-3, _25=3, _32=sc * 0.28, _64=1)
        b.add(98, gx, gy, _21=7, _24=-3, _25=4, _32=sc * 0.16, _64=1)

    # Organic dark circular/bubble background texture across the corridor
    for c in range(0, 138, 3):
        for r in range(1, 10, 2):
            if rng.random() < 0.72:
                bx, by = pos(c + rng.uniform(-0.8, 0.8), r + rng.uniform(-0.6, 0.6))
                b.add(505, bx, by, _21=8, _24=-3, _25=1, _32=rng.uniform(1.1, 2.2), _64=1)
            if rng.random() < 0.22:
                px, py = pos(c + rng.uniform(-1.0, 1.0), r + rng.uniform(-0.8, 0.8))
                b.add(211, px, py, _21=4, _24=-2, _25=2, _32=rng.uniform(0.10, 0.18), _64=1)

    # =========================================================================
    # PHASE 6: PULSES & FINALE FADE
    # =========================================================================
    for c in pulse_cols:
        x, _ = pos(c, 0)
        b.add(1006, x, 330, _51=1000, _45=0.02, _46=0.04, _47=0.30, _7=42, _8=44, _9=56)
        b.add(1006, x, 360, _51=4, _45=0.02, _46=0.02, _47=0.22, _7=255, _8=255, _9=255)

    end_x, _ = pos(140, 0)
    b.add(899, end_x, 300, _23=1000, _7=0, _8=0, _9=0, _10=0.8)

    return f"{header};{b.raw()}"


def encode_level_string(raw: str) -> str:
    compressed = gzip.compress(raw.encode("utf-8"))
    return base64.urlsafe_b64encode(compressed).decode("ascii")


def build_gmd(name: str, author: str, description: str, raw_level: str) -> str:
    k4 = encode_level_string(raw_level)
    desc_b64 = base64.urlsafe_b64encode(description.encode("utf-8")).decode("ascii")
    return f"""<?xml version="1.0"?>
<plist version="1.0" gjver="2.0">
  <dict>
    <k>kCEK</k><i>4</i>
    <k>k2</k><s>{html.escape(name)}</s>
    <k>k3</k><s>{desc_b64}</s>
    <k>k4</k><s>{k4}</s>
    <k>k5</k><s>{html.escape(author)}</s>
    <k>k13</k><t />
    <k>k21</k><i>2</i>
    <k>k16</k><i>1</i>
    <k>k80</k><i>0</i>
    <k>k81</k><i>0</i>
    <k>k42</k><i>0</i>
    <k>k45</k><i>0</i>
    <k>k50</k><i>45</i>
    <k>k47</k><t />
  </dict>
</plist>
"""


def main():
    out_dir = Path(__file__).resolve().parent
    raw = build_level()
    obj_count = len([o for o in raw.split(";") if o.strip()]) - 1
    (out_dir / "level_string.txt").write_text(raw, encoding="utf-8")
    gmd = build_gmd(
        name="MONOLITH",
        author="Player",
        description="Dark modern glow level inspired by sleek asymmetric glow design with glowing star-saws, diagonal light shafts, and non-solid 3D extrusion.",
        raw_level=raw,
    )
    (out_dir / "MONOLITH.gmd").write_text(gmd, encoding="utf-8")
    print(f"Generated MONOLITH.gmd v5 ({len(gmd)} bytes, {obj_count} objects)")


if __name__ == "__main__":
    main()
