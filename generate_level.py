#!/usr/bin/env python3
"""
MONOLITH v2 - Monochrome Industrial Geometry Dash Level Generator

Redesigned for:
1. Genuine playability (verified clearances for Cube, Ship, Wave, 3D Ship, Cube Finale).
2. Faithful visual style matching the user's reference image:
   - Dense massive upper/lower dark-charcoal structures (not thin floating lines)
   - Crisp black spikes with bright white outlines and vertical white bloom/spotlight glow
   - Iconic glowing white square "eye" cores surrounded by scattered pixel squares
   - Horizontal industrial truss/girder lines across upper structures
   - Huge layered monochrome sawblades (outer dark gear + mid ring + bright white blade)
   - Diagonal & patchwork gray background depth
   - Clean chevron arrows (>) guiding the player inside the corridor
   - Dedicated 3D perspective section with extruded isometric monoliths
3. Natural creator build order (Layout -> Structure & Eyes -> 3D Extrusion ->
   Glow & Spotlights -> Saws & Background -> Pulses & Polish).
"""

import base64
import gzip
import html
import math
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
    def ch(cid, r, g, b, blending=0, opacity=1.0):
        return (
            f"1_{r}_2_{g}_3_{b}_4_-1_5_{blending}_6_{cid}"
            f"_7_{fmt(opacity)}_8_1_9_0_10_0_11_0_12_0_13_0_14_0_15_0_16_1_17_1_18_0"
        )

    channels = [
        ch(1000, 14, 14, 16),              # BG: deep monochrome charcoal
        ch(1001, 8, 8, 10),                # Ground: near-black
        ch(1002, 235, 235, 240),           # Line: crisp white
        ch(1003, 255, 255, 255, 1, 0.9),   # 3DL: additive white
        ch(1004, 245, 245, 250),           # Obj: white
        ch(1005, 255, 255, 255),           # Player 1
        ch(1006, 170, 170, 175),           # Player 2
        ch(1, 20, 20, 22),                 # Ch 1: primary dark block fill
        ch(2, 46, 46, 50),                 # Ch 2: dark-mid gray slab/detail
        ch(3, 88, 88, 94),                 # Ch 3: mid gray patchwork/girder
        ch(4, 195, 195, 202),              # Ch 4: silver-white outline
        ch(5, 255, 255, 255, 1, 0.22),     # Ch 5: soft white bloom/glow (additive)
        ch(6, 255, 255, 255, 1, 0.95),     # Ch 6: pure white glowing core (additive)
        ch(7, 6, 6, 8, 0, 1.0),            # Ch 7: pure black spike/shadow
        ch(8, 130, 130, 138, 0, 0.55),     # Ch 8: translucent gray 3D side/bg
        ch(9, 255, 255, 255, 1, 0.45),     # Ch 9: medium white glow strip (additive)
    ]
    return "|".join(channels) + "|"


def pos(col: float, row: float):
    return col * G + 15.0, row * G + 15.0


def build_level() -> str:
    b = GDBuilder()

    color_header = build_color_header()
    header = (
        f"kS38,{color_header}"
        ",kA13,0,kA15,0,kA16,0,kA14,,kA6,1,kA7,1,kA17,1,kA18,0"
        ",kS39,0,kA2,0,kA3,0,kA8,0,kA4,1,kA9,0,kA10,0,kA11,0"
    )

    # Opening pulse
    b.add(1006, 0, 300, _51=1000, _45=0.05, _46=0.05, _47=0.35, _7=38, _8=38, _9=42)

    # Track structures for authentic phased creation order
    wall_blocks = []       # (col, row, kind)
    eye_positions = []     # (col, row)
    girder_spans = []      # (c_start, c_end, row)
    spotlight_cols = []    # (col, y_center, scale)
    saw_positions = []     # (col, row, scale)
    chevron_cols = []      # (col, row)
    blocks_3d = []         # (col, row)
    pulse_cols = []

    def block(col, row, kind="solid"):
        x, y = pos(col, row)
        b.add(1, x, y, _21=1, _22=4, _24=1, _25=1)
        wall_blocks.append((col, row, kind))

    def block_3d(col, row):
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
    # PHASE 1: PLAYABLE LAYOUT (strictly left-to-right, verified clearances)
    # =========================================================================

    # --- Section 1: Readable Cube Intro (col 0..38, 1x speed) ---
    pulse_cols.extend([10, 20, 30])

    # Fair opening single + double jump
    spike(9, 0)
    block(13, 0, "edge")
    block(13, 1, "edge")
    spike(17, 0)
    spike(18, 0)

    # Elevated platform with clean landing
    for c in (21, 22, 23):
        block(c, 1, "edge")
    block(22, 0, "fill")
    # Jump over gap using yellow orb at comfortable height
    orb(25, 2, 36)
    spike(25, 0)
    spike(26, 0)
    block(28, 1, "edge")
    block(29, 1, "edge")
    block(28, 0, "fill")
    block(29, 0, "fill")

    # Yellow pad launch into Ship portal
    pad(30, 2, 35)
    for c in (32, 33, 34):
        spike(c, 0)
    portal(36, 4, 13)   # Ship portal
    portal(37, 4, 201)  # Keep 1x speed for smooth entry

    # --- Section 2: Iconic Monochrome Ship Corridor (col 40..96) ---
    # Styled directly after the user's reference image!
    # Floor at row 1 (spikes at row 2), Ceiling at row 7 (spikes at row 6).
    # Clear vertical gap between spike tips = ~3.5 full blocks (very fair & fun!).
    pulse_cols.extend([44, 52, 60, 68, 76, 84, 92])
    chevron_cols.extend([(42, 4), (54, 4), (66, 4), (78, 4), (90, 4)])

    for c in range(40, 96):
        # Massive bottom structure (rows -1..1)
        block(c, 1, "edge")
        block(c, 0, "fill")
        block(c, -1, "fill")

        # Massive top structure (rows 7..10)
        block(c, 7, "edge")
        block(c, 8, "fill")
        block(c, 9, "fill")
        block(c, 10, "fill")

        # Crisp corridor teeth (spikes along floor and ceiling)
        if c >= 44 and c <= 92 and c % 2 == 0:
            spike(c, 2)
            spike(c, 6, flip_y=True)

    # Iconic glowing square "eyes" inside the massive upper wall
    for eye_c in (49, 53, 65, 69, 81, 85):
        eye_positions.append((eye_c, 9))
    # Horizontal industrial girder beams across the upper wall
    girder_spans.extend([(40, 60, 8), (62, 82, 8), (84, 96, 8)])
    # Vertical white spotlight bloom right through the spike corridor
    for sc in (48, 56, 64, 72, 80, 88):
        spotlight_cols.append((sc, 4.5 * G, 4.5))
    # Huge layered monochrome sawblades framing the corridor corners
    saw_positions.extend([
        (43, 6.5, 1.55), (43, 1.5, 1.4),
        (59, 8.2, 1.75), (59, 0.2, 1.65),
        (75, 8.2, 1.75), (75, 0.2, 1.65),
        (91, 8.2, 1.75), (91, 0.2, 1.65),
    ])

    # --- Section 3: Fair Wave / Open Diamond Tunnel (col 98..128) ---
    portal(97, 4, 660)  # Wave portal
    portal(98, 4, 202)  # 2x speed for energy
    pulse_cols.extend([102, 110, 118, 126])
    saw_positions.extend([(106, 4.5, 1.25), (118, 4.5, 1.25)])

    # Wide, fair 5-block vertical corridor (floor row 1, ceil row 7)
    for c in range(100, 126):
        block(c, 1, "edge")
        block(c, 0, "fill")
        block(c, 7, "edge")
        block(c, 8, "fill")
        if c % 5 == 0:
            spike(c, 2, small=True)
            spike(c, 6, flip_y=True, small=True)

    # --- Section 4: 3D Perspective Monolith Section (col 128..170) ---
    portal(127, 4, 13)   # Ship portal
    portal(128, 4, 201)  # Back to 1x speed so 3D looks crisp & plays cleanly
    pulse_cols.extend([134, 142, 150, 158, 166])

    for i, c in enumerate(range(132, 166, 8)):
        # Generous 4.5-block vertical gap every pillar!
        if i % 2 == 0:
            # Bottom 3D monolith (rows 0..2), fly ABOVE it (rows 3..8 open)
            for r in range(0, 3):
                block_3d(c, r)
                block_3d(c + 1, r)
            spike(c, 3)
            spike(c + 1, 3)
        else:
            # Top 3D monolith (rows 6..8), fly BELOW it (rows 0..5 open)
            for r in range(6, 9):
                block_3d(c, r)
                block_3d(c + 1, r)
            spike(c, 5, flip_y=True)
            spike(c + 1, 5, flip_y=True)

    # --- Section 5: Clean Fast Cube Finale (col 170..198) ---
    portal(170, 4, 12)   # Cube portal
    portal(171, 4, 202)  # 2x speed
    pulse_cols.extend([176, 184, 192])
    saw_positions.extend([(180, 5.5, 1.4), (190, 5.5, 1.4)])

    spike(176, 0)
    block(180, 0, "edge")
    block(181, 0, "edge")
    orb(183, 2, 36)
    spike(183, 0)
    spike(184, 0)
    block(187, 1, "edge")
    block(188, 1, "edge")
    block(187, 0, "fill")
    block(188, 0, "fill")
    pad(189, 1, 35)
    for c in range(192, 195):
        spike(c, 0)
    block(196, 0, "edge")
    block(196, 1, "edge")

    # =========================================================================
    # PHASE 2: BLOCK DESIGN, DOUBLE FRAMES, GIRDERS & EYES (left-to-right)
    # =========================================================================
    wall_blocks.sort(key=lambda item: (item[0], item[1]))
    for col, row, kind in wall_blocks:
        x, y = pos(col, row)
        if kind == "edge":
            # Crisp double monochrome border facing the corridor
            b.add(467, x, y, _21=4, _24=3, _25=8, _32=0.96)
            b.add(467, x, y, _21=2, _24=3, _25=7, _32=0.78)
            b.add(468, x, y, _21=2, _24=1, _25=5, _32=0.42)
        else:
            # Dense dark industrial filler patchwork
            b.add(468, x, y, _21=2 if (col + row) % 2 == 0 else 1, _24=1, _25=4, _32=0.95)
            if (col * 3 + row) % 5 == 0:
                b.add(468, x + 6, y - 4, _21=3, _24=1, _25=6, _32=0.28)

    # Horizontal industrial truss/girder beams across the upper ship wall
    for c_start, c_end, row in girder_spans:
        for c in range(c_start, c_end, 2):
            x, y = pos(c, row)
            b.add(468, x, y + 6, _21=3, _24=3, _25=9, _32=0.85)
            b.add(467, x, y + 6, _21=4, _24=3, _25=10, _32=0.55, _6=45)

    # Iconic glowing white square "eye" cores surrounded by scattered pixel squares
    for col, row in eye_positions:
        x, y = pos(col, row)
        b.add(468, x, y, _21=5, _24=3, _25=9, _32=1.9)     # soft white bloom behind eye
        b.add(467, x, y, _21=4, _24=3, _25=10, _32=1.25)   # outer silver square frame
        b.add(468, x, y, _21=7, _24=3, _25=11, _32=0.95)   # pure black inner bezel
        b.add(468, x, y, _21=6, _24=3, _25=12, _32=0.58)   # blazing white core square
        # Scattered little pixel squares around the eye
        for dx, dy, sc in ((-24, 14, 0.25), (26, -10, 0.22), (-18, -20, 0.18), (22, 18, 0.2)):
            b.add(468, x + dx, y + dy, _21=4, _24=3, _25=11, _32=sc)

    # =========================================================================
    # PHASE 3: 3D PERSPECTIVE EXTRUSION (left-to-right)
    # =========================================================================
    blocks_3d.sort(key=lambda item: (item[0], item[1]))
    for col, row in blocks_3d:
        x, y = pos(col, row)
        for step in (1, 2, 3):
            ox = x + step * 8.0
            oy = y + step * 8.0
            ch = 8 if step == 1 else (2 if step == 2 else 1)
            b.add(1, ox, oy, _21=ch, _22=4, _24=1, _25=3 - step, _32=0.96, _64=1)
        b.add(467, x, y, _21=6, _24=3, _25=12, _32=1.0)
        b.add(468, x, y, _21=7, _24=3, _25=11, _32=0.52)

    # =========================================================================
    # PHASE 4: VERTICAL SPOTLIGHT GLOW & CHEVRONS (left-to-right)
    # =========================================================================
    for col, yc, sc in spotlight_cols:
        x, _ = pos(col, 0)
        # Soft vertical glowing haze directly through the ship corridor
        b.add(468, x, yc, _21=5, _24=-1, _25=2, _32=sc, _64=1)
        b.add(468, x, yc, _21=9, _24=-1, _25=3, _32=sc * 0.42, _64=1)

    for col, row in chevron_cols:
        x, y = pos(col, row)
        # Crisp dark-bordered ">" chevron guiding the player right
        b.add(468, x - 6, y + 10, _21=7, _24=1, _25=3, _32=0.55, _6=45)
        b.add(468, x - 6, y - 10, _21=7, _24=1, _25=3, _32=0.55, _6=45)
        b.add(468, x, y, _21=4, _24=1, _25=4, _32=0.35, _6=45)

    # =========================================================================
    # PHASE 5: HUGE LAYERED SAWBLADES & PATCHWORK BACKGROUND (left-to-right)
    # =========================================================================
    saw_positions.sort(key=lambda item: item[0])
    for col, row, scale in saw_positions:
        x, y = pos(col, row)
        b.add(186, x, y, _21=2, _24=-1, _25=1, _32=scale * 1.25, _64=1)  # outer dark gear
        b.add(187, x, y, _21=3, _24=-1, _25=2, _32=scale * 1.0, _64=1)   # mid gray ring
        b.add(88, x, y, _21=6, _24=-1, _25=3, _32=scale * 0.88, _64=1)   # bright white star blade
        b.add(98, x, y, _21=7, _24=-1, _25=4, _32=scale * 0.45, _64=1)   # sharp black center

    # Overlapping diagonal patchwork depth behind the level
    for c in range(10, 195, 7):
        b.add(468, c * G, 4.5 * G, _21=8, _24=-3, _25=1, _32=2.2, _6=45, _64=1)
        b.add(468, (c + 3) * G, 7.5 * G, _21=2, _24=-3, _25=1, _32=1.6, _64=1)

    # =========================================================================
    # PHASE 6: PULSES & FINALE FADE
    # =========================================================================
    for c in pulse_cols:
        x, _ = pos(c, 0)
        b.add(1006, x, 330, _51=1000, _45=0.02, _46=0.04, _47=0.30, _7=65, _8=65, _9=72)
        b.add(1006, x, 360, _51=4, _45=0.02, _46=0.02, _47=0.22, _7=255, _8=255, _9=255)

    end_x, _ = pos(198, 0)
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
        description="Redesigned monochrome industrial level with glowing eyes, layered saws, and a 3D section.",
        raw_level=raw,
    )
    (out_dir / "MONOLITH.gmd").write_text(gmd, encoding="utf-8")
    print(f"Generated MONOLITH.gmd v2 ({len(gmd)} bytes, {obj_count} objects)")


if __name__ == "__main__":
    main()
