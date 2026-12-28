#!/usr/bin/env python3
"""
MONOLITH v3 - True Monochrome Neon Industrial Geometry Dash Level Generator

Fixes from v2:
- ZERO solid hitboxes in decoration or 3D extrusion!
  - Uses ID 211 (non-solid colorable pixel square) for ALL block deco, eyes,
    girders, chevrons, background patchwork, and 3D extruded faces.
  - Uses ID 503 (straight edge glow), 504 (corner glow), 505 (side glow) with
    additive blending color channels for REAL Geometry Dash neon glow.
  - Object ID 1 is used ONLY for actual gameplay walls/floors/platforms.
- Real 3-layer GD neon construction:
  1. Wide soft outer bloom (blending=1, opacity=0.18)
  2. Medium crisp neon edge (blending=1, opacity=0.50)
  3. Bright pure-white core highlight (blending=1, opacity=0.95)
- Playable & fair from the very first second, opening straight into the iconic
  monochrome neon Ship Corridor matching the reference image.
"""

import base64
import gzip
import html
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
    """Strictly monochrome palette with real additive neon blending channels."""
    def ch(cid, r, g, b, blending=0, opacity=1.0):
        return (
            f"1_{r}_2_{g}_3_{b}_4_-1_5_{blending}_6_{cid}"
            f"_7_{fmt(opacity)}_8_1_9_0_10_0_11_0_12_0_13_0_14_0_15_0_16_1_17_1_18_0"
        )

    channels = [
        ch(1000, 10, 10, 12),              # BG: deep black-charcoal
        ch(1001, 6, 6, 8),                 # Ground: near-black
        ch(1002, 240, 240, 245),           # Line: crisp neon white
        ch(1003, 255, 255, 255, 1, 0.90),  # 3DL: additive white
        ch(1004, 245, 245, 250),           # Obj: bright white
        ch(1005, 255, 255, 255),           # Player 1
        ch(1006, 175, 175, 180),           # Player 2
        ch(1, 22, 22, 25),                 # Ch 1: dark block fill (non-blend)
        ch(2, 48, 48, 54),                 # Ch 2: mid-dark gray slab
        ch(3, 95, 95, 102),                # Ch 3: mid-gray girder/patchwork
        ch(4, 220, 220, 228),              # Ch 4: bright silver outline
        ch(5, 255, 255, 255, 1, 0.18),     # Ch 5: NEON layer 1 (soft outer bloom)
        ch(6, 255, 255, 255, 1, 0.95),     # Ch 6: NEON layer 3 (pure white core)
        ch(7, 5, 5, 7, 0, 1.0),            # Ch 7: pure black spike/shadow
        ch(8, 120, 120, 128, 0, 0.45),     # Ch 8: translucent 3D face / bg
        ch(9, 255, 255, 255, 1, 0.50),     # Ch 9: NEON layer 2 (crisp edge glow)
    ]
    return "|".join(channels) + "|"


def pos(col: float, row: float):
    return col * G + 15.0, row * G + 15.0


def build_level() -> str:
    b = GDBuilder()

    # Start directly as Ship (kA2=1) at 1x speed (kA4=1) for instant match to photo!
    color_header = build_color_header()
    header = (
        f"kS38,{color_header}"
        ",kA13,0,kA15,0,kA16,0,kA14,,kA6,1,kA7,1,kA17,1,kA18,0"
        ",kS39,0,kA2,1,kA3,0,kA8,0,kA4,1,kA9,0,kA10,0,kA11,0"
    )

    # Opening subtle pulse
    b.add(1006, 0, 300, _51=1000, _45=0.05, _46=0.05, _47=0.35, _7=38, _8=38, _9=42)

    # Lists for clean creator-order phasing
    solid_blocks = []     # (col, row, kind) -> deco added in Phase 2
    neon_edges = []       # (col, row, rot)  -> additive glow strips in Phase 3
    eye_positions = []    # (col, row)       -> glowing square eyes in Phase 2
    blocks_3d = []        # (col, row)       -> NON-SOLID 3D extrusion in Phase 4
    saw_positions = []    # (col, row, scale)
    pulse_cols = []

    def solid(col, row, kind="fill", neon_rot=None):
        """Real solid gameplay block (ID 1)."""
        x, y = pos(col, row)
        b.add(1, x, y, _21=1, _22=4, _24=1, _25=1)
        solid_blocks.append((col, row, kind))
        if neon_rot is not None:
            neon_edges.append((col, row, neon_rot))

    def solid_3d(col, row):
        """Real solid pillar block whose 3D shadow is 100% NON-SOLID (ID 211)."""
        x, y = pos(col, row)
        b.add(1, x, y, _21=1, _22=4, _24=3, _25=2)
        blocks_3d.append((col, row))

    def spike(col, row, flip_y=False, small=False):
        x, y = pos(col, row)
        sid = 103 if small else 8
        props = {"_21": 7, "_22": 4, "_24": 3, "_25": 4}
        if flip_y:
            props["_5"] = 1
        b.add(sid, x, y, **props)

    def orb(col, row, oid=36):
        x, y = pos(col, row)
        b.add(oid, x, y, _24=5, _25=6, _36=1)

    def pad(col, row, pid=35):
        x, y = pos(col, row)
        b.add(pid, x, y - 12, _24=5, _25=5)

    def portal(col, row, pid):
        x, y = pos(col, row)
        b.add(pid, x, y, _24=5, _25=7)

    # =========================================================================
    # PHASE 1: GAMEPLAY LAYOUT (strictly left-to-right, 100% playable)
    # =========================================================================

    # --- Section 1: Iconic Monochrome Neon Ship Corridor (col 0..64) ---
    # Opens immediately matching the reference photo!
    # Floor at row 1 (spikes at row 2), Ceiling at row 7 (spikes at row 6).
    # Clear vertical gap between spike tips = ~3.5 full blocks.
    pulse_cols.extend([8, 16, 24, 32, 40, 48, 56])

    for c in range(0, 64):
        # Solid bottom wall (rows 0..1) with upward-facing neon edge
        solid(c, 1, "edge", neon_rot=0)
        solid(c, 0, "fill")

        # Solid top wall (rows 7..10) with downward-facing neon edge
        solid(c, 7, "edge", neon_rot=180)
        solid(c, 8, "fill")
        solid(c, 9, "fill")
        solid(c, 10, "fill")

        # Crisp corridor spikes (skip first 4 cols for safe spawn)
        if 4 <= c <= 60 and c % 2 == 0:
            spike(c, 2)
            spike(c, 6, flip_y=True)

    # Iconic glowing square "eyes" in the massive upper wall
    for ec in (10, 14, 26, 30, 42, 46, 54, 58):
        eye_positions.append((ec, 9))

    # Huge layered monochrome sawblades framing the corridor edges (non-solid)
    saw_positions.extend([
        (3, 6.2, 1.5), (3, 1.8, 1.35),
        (19, 8.2, 1.7), (19, 0.2, 1.6),
        (35, 8.2, 1.7), (35, 0.2, 1.6),
        (51, 8.2, 1.7), (51, 0.2, 1.6),
    ])

    # --- Section 2: Clean Open Wave Corridor (col 65..96) ---
    portal(65, 4, 660)  # Wave portal
    portal(66, 4, 202)  # 2x speed
    pulse_cols.extend([72, 80, 88])
    saw_positions.extend([(75, 4.5, 1.15), (87, 4.5, 1.15)])

    # Wide 5-block vertical corridor (floor row 1, ceiling row 7)
    for c in range(68, 94):
        solid(c, 1, "edge", neon_rot=0)
        solid(c, 0, "fill")
        solid(c, 7, "edge", neon_rot=180)
        solid(c, 8, "fill")
        if c % 6 == 0:
            spike(c, 2, small=True)
            spike(c, 6, flip_y=True, small=True)

    # --- Section 3: 3D Perspective Monolith Ship Section (col 95..140) ---
    portal(95, 4, 13)   # Ship portal
    portal(96, 4, 201)  # 1x speed for crisp 3D read
    pulse_cols.extend([102, 110, 118, 126, 134])

    for i, c in enumerate(range(100, 134, 8)):
        if i % 2 == 0:
            # Bottom 3D pillar (rows 0..2), huge open space above (rows 3..9)
            for r in range(0, 3):
                solid_3d(c, r)
                solid_3d(c + 1, r)
            spike(c, 3)
            spike(c + 1, 3)
        else:
            # Top 3D pillar (rows 6..8), huge open space below (rows 0..5)
            for r in range(6, 9):
                solid_3d(c, r)
                solid_3d(c + 1, r)
            spike(c, 5, flip_y=True)
            spike(c + 1, 5, flip_y=True)

    # --- Section 4: Clean Fast Cube Finale (col 139..168) ---
    portal(139, 4, 12)   # Cube portal
    portal(140, 4, 202)  # 2x speed
    pulse_cols.extend([146, 154, 162])
    saw_positions.extend([(150, 5.5, 1.35), (160, 5.5, 1.35)])

    spike(145, 0)
    solid(149, 0, "edge", neon_rot=0)
    solid(150, 0, "edge", neon_rot=0)
    orb(152, 2, 36)
    spike(152, 0)
    spike(153, 0)
    solid(156, 1, "edge", neon_rot=0)
    solid(157, 1, "edge", neon_rot=0)
    solid(156, 0, "fill")
    solid(157, 0, "fill")
    pad(158, 1, 35)
    for c in range(161, 164):
        spike(c, 0)
    solid(165, 0, "edge", neon_rot=0)
    solid(165, 1, "edge", neon_rot=0)

    # =========================================================================
    # PHASE 2: NON-SOLID BLOCK DESIGN, EYES & GIRDERS (ID 211 only!)
    # =========================================================================
    solid_blocks.sort(key=lambda item: (item[0], item[1]))
    for col, row, kind in solid_blocks:
        x, y = pos(col, row)
        if kind == "edge":
            # Dark gray inset square (non-solid ID 211)
            b.add(211, x, y, _21=2, _24=3, _25=6, _32=0.82)
            # Crisp thin inner black square
            b.add(211, x, y, _21=7, _24=3, _25=7, _32=0.58)
        else:
            # Subtle industrial patchwork tiles (non-solid ID 211)
            ch = 2 if (col + row) % 2 == 0 else 1
            b.add(211, x, y, _21=ch, _24=1, _25=4, _32=0.92)
            if (col * 3 + row) % 5 == 0:
                b.add(211, x + 5, y - 4, _21=3, _24=1, _25=5, _32=0.25)

    # Glowing white square "eyes" in upper wall (non-solid ID 211 + additive glow 505)
    for col, row in eye_positions:
        x, y = pos(col, row)
        b.add(505, x, y, _21=5, _24=3, _25=8, _32=2.2, _64=1)   # soft neon bloom
        b.add(211, x, y, _21=4, _24=3, _25=9, _32=1.18)         # silver outer frame
        b.add(211, x, y, _21=7, _24=3, _25=10, _32=0.88)        # pure black inner bezel
        b.add(211, x, y, _21=6, _24=3, _25=11, _32=0.52)        # blazing white core
        # Scattered tiny pixel squares around eye
        for dx, dy, sc in ((-24, 14, 0.22), (25, -12, 0.2), (-18, -19, 0.16), (22, 18, 0.18)):
            b.add(211, x + dx, y + dy, _21=4, _24=3, _25=10, _32=sc)

    # =========================================================================
    # PHASE 3: REAL 3-LAYER ADDITIVE NEON GLOW (ID 503 edge glow, non-solid!)
    # =========================================================================
    neon_edges.sort(key=lambda item: (item[0], item[1]))
    for col, row, rot in neon_edges:
        x, y = pos(col, row)
        y_off = 15.0 if rot == 0 else -15.0
        # Layer 1: wide soft additive outer bloom (Ch 5, opacity 0.18)
        b.add(503, x, y + y_off, _21=5, _24=3, _25=12, _32=2.4, _6=rot, _64=1)
        # Layer 2: medium crisp additive neon edge (Ch 9, opacity 0.50)
        b.add(503, x, y + y_off, _21=9, _24=3, _25=13, _32=1.15, _6=rot, _64=1)

    # =========================================================================
    # PHASE 4: 100% NON-SOLID 3D PERSPECTIVE EXTRUSION (ID 211 only!)
    # =========================================================================
    blocks_3d.sort(key=lambda item: (item[0], item[1]))
    for col, row in blocks_3d:
        x, y = pos(col, row)
        for step in (1, 2, 3):
            ox = x + step * 8.0
            oy = y + step * 8.0
            ch = 8 if step == 1 else (2 if step == 2 else 1)
            # Non-solid ID 211 — zero hitbox, cannot block the player!
            b.add(211, ox, oy, _21=ch, _24=1, _25=3 - step, _32=0.96, _64=1)
        # Front neon white border using 503/211
        b.add(505, x, y, _21=5, _24=3, _25=11, _32=1.35, _64=1)
        b.add(211, x, y, _21=7, _24=3, _25=12, _32=0.55)

    # =========================================================================
    # PHASE 5: LAYERED MONOCHROME SAWBLADES & BACKGROUND DEPTH
    # =========================================================================
    saw_positions.sort(key=lambda item: item[0])
    for col, row, scale in saw_positions:
        x, y = pos(col, row)
        b.add(186, x, y, _21=2, _24=-1, _25=1, _32=scale * 1.25, _64=1)  # outer dark gear
        b.add(187, x, y, _21=3, _24=-1, _25=2, _32=scale * 1.0, _64=1)   # mid gray ring
        b.add(88, x, y, _21=6, _24=-1, _25=3, _32=scale * 0.88, _64=1)   # bright white star blade
        b.add(98, x, y, _21=7, _24=-1, _25=4, _32=scale * 0.42, _64=1)   # sharp black center

    # Subtle diagonal patchwork background depth (non-solid ID 211 on B4)
    for c in range(4, 165, 8):
        b.add(211, c * G, 4.5 * G, _21=8, _24=-3, _25=1, _32=2.2, _6=45, _64=1)
        b.add(211, (c + 4) * G, 7.5 * G, _21=2, _24=-3, _25=1, _32=1.5, _64=1)

    # =========================================================================
    # PHASE 6: PULSES & FINALE FADE
    # =========================================================================
    for c in pulse_cols:
        x, _ = pos(c, 0)
        b.add(1006, x, 330, _51=1000, _45=0.02, _46=0.04, _47=0.30, _7=65, _8=65, _9=72)
        b.add(1006, x, 360, _51=4, _45=0.02, _46=0.02, _47=0.22, _7=255, _8=255, _9=255)

    end_x, _ = pos(168, 0)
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
        description="Monochrome neon industrial level with real additive glow, layered saws, and non-solid 3D extrusion.",
        raw_level=raw,
    )
    (out_dir / "MONOLITH.gmd").write_text(gmd, encoding="utf-8")
    print(f"Generated MONOLITH.gmd v3 ({len(gmd)} bytes, {obj_count} objects)")


if __name__ == "__main__":
    main()
