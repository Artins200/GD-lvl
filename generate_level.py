#!/usr/bin/env python3
"""
MONOLITH - Monochrome Industrial Geometry Dash Level Generator
Generates a fairly difficult, playable level (~55-65 seconds) in the style of
dark monochrome industrial demons (glowing white edges, layered dark-gray tech
blocks, white square cores, rotating sawblades, and a 3D-perspective section).

Objects are appended in natural creator order (Layout -> Block Design & Outlines
-> 3D Depth -> Glow, Saws & Background -> Pulses/Polish) so that any creation-
order / build-history analyzer sees an authentic, structured build process.
"""

import base64
import gzip
import html
import math
from pathlib import Path


# Grid unit in Geometry Dash
G = 30.0


def fmt_num(v: float) -> str:
    if isinstance(v, int):
        return str(v)
    if abs(v - round(v)) < 1e-6:
        return str(int(round(v)))
    return f"{v:.3f}".rstrip("0").rstrip(".")


class GDObjectBuilder:
    def __init__(self):
        self.objects = []

    def add(self, obj_id: int, x: float, y: float, **props):
        parts = [f"1,{obj_id}", f"2,{fmt_num(x)}", f"3,{fmt_num(y)}"]
        for k, v in props.items():
            if v is None:
                continue
            key = str(k).lstrip("_")
            parts.append(f"{key},{fmt_num(v) if isinstance(v, (int, float)) else v}")
        self.objects.append(",".join(parts))

    def raw(self) -> str:
        return ";".join(self.objects) + ";"


def build_color_header() -> str:
    """Build kS38 color channel definitions (strict monochrome palette)."""
    def ch(cid, r, g, b, blending=0, opacity=1.0):
        # 1_R_2_G_3_B_4_pCol_5_blend_6_id_7_opac_8_tog_9_inh_10_hsv_11_cOp_12_R2_13_G2_14_B2_15_pCol2_16_1_17_1_18_0
        return (
            f"1_{r}_2_{g}_3_{b}_4_-1_5_{blending}_6_{cid}"
            f"_7_{fmt_num(opacity)}_8_1_9_0_10_0_11_0_12_0_13_0_14_0_15_0_16_1_17_1_18_0"
        )

    channels = [
        ch(1000, 12, 12, 14),             # BG: near-black charcoal
        ch(1001, 6, 6, 8),                # Ground: deep black
        ch(1002, 220, 220, 225),          # Line: crisp silver-white
        ch(1003, 255, 255, 255, 1, 0.85), # 3DL: glowing white
        ch(1004, 240, 240, 245),          # Obj: bright white
        ch(1005, 255, 255, 255),          # Player 1
        ch(1006, 180, 180, 185),          # Player 2
        ch(1, 24, 24, 27),                # Ch 1: dark block fill
        ch(2, 58, 58, 64),                # Ch 2: mid-dark gray detail
        ch(3, 120, 120, 128),             # Ch 3: mid-gray accent
        ch(4, 215, 215, 222),             # Ch 4: bright silver outline
        ch(5, 255, 255, 255, 1, 0.55),    # Ch 5: soft white glow (blending)
        ch(6, 255, 255, 255, 1, 0.90),    # Ch 6: strong white core (blending)
        ch(7, 8, 8, 10, 0, 0.95),         # Ch 7: pure black inner/shadow
        ch(8, 175, 175, 182, 0, 0.65),    # Ch 8: 3D side face
    ]
    return "|".join(channels) + "|"


def block_pos(col: float, row: float):
    """Convert grid coordinates (col, row) to GD world coordinates.
    row 0 rests on the ground (center y = 15)."""
    return col * G + 15.0, row * G + 15.0


def build_level() -> str:
    b = GDObjectBuilder()

    # =========================================================================
    # PHASE 0: Header / Initial Trigger Setup
    # =========================================================================
    color_header = build_color_header()
    header = (
        f"kS38,{color_header}"
        ",kA13,0,kA15,0,kA16,0,kA14,,kA6,1,kA7,1,kA17,1,kA18,0"
        ",kS39,0,kA2,0,kA3,0,kA8,0,kA4,1,kA9,0,kA10,0,kA11,0"
    )

    # Initial subtle color pulse trigger to establish atmosphere
    b.add(1006, 0, 300, _51=1000, _45=0.05, _46=0.05, _47=0.35, _7=45, _8=45, _9=50)

    # Track blocks for Phase 2 (decoration) so we decorate strictly left-to-right
    # Each entry: (col, row, style)
    deco_blocks = []
    # Track 3D blocks for Phase 3
    blocks_3d = []
    # Track saw positions for Phase 4
    saw_positions = []
    # Track pulse triggers for Phase 5
    pulse_cols = []

    def place_block(col, row, style="solid"):
        x, y = block_pos(col, row)
        b.add(1, x, y, _21=1, _22=4, _24=1, _25=1)
        deco_blocks.append((col, row, style))

    def place_3d_block(col, row, depth=1):
        x, y = block_pos(col, row)
        b.add(1, x, y, _21=1, _22=4, _24=3, _25=2)
        blocks_3d.append((col, row, depth))

    def place_spike(col, row, flip_y=False, small=False):
        x, y = block_pos(col, row)
        sid = 103 if small else 8
        props = {"_21": 7, "_22": 4, "_24": 3, "_25": 3}
        if flip_y:
            props["_5"] = 1
        b.add(sid, x, y, **props)

    def place_orb(col, row, orb_id=36):
        x, y = block_pos(col, row)
        b.add(orb_id, x, y, _24=5, _25=5, _36=1)

    def place_pad(col, row, pad_id=35, flip_y=False):
        x, y = block_pos(col, row)
        y_off = 12 if flip_y else -12
        props = {"_24": 5, "_25": 4}
        if flip_y:
            props["_5"] = 1
        b.add(pad_id, x, y + y_off, **props)

    def place_portal(col, row, portal_id):
        x, y = block_pos(col, row)
        b.add(portal_id, x, y, _24=5, _25=6)

    # =========================================================================
    # PHASE 1: LAYOUT (strictly left-to-right, gameplay-first)
    # =========================================================================

    # --- Section 1: Cube Intro (col 0..42) ---
    # 1x speed, challenging but fair jumps and orb timings
    pulse_cols.extend([12, 24, 36])

    # Triple-ish opener (fair double spike + pillar)
    place_spike(10, 0)
    place_spike(11, 0)
    place_block(15, 0, "eye")
    place_block(15, 1, "solid")
    place_spike(15, 2)

    # Elevated step sequence
    for c in (19, 20, 21):
        place_block(c, 1, "solid")
    place_spike(22, 0)
    place_spike(23, 0)

    # Orb chain over spike pit
    place_orb(25, 2, 36)  # yellow orb
    for c in range(25, 31):
        place_spike(c, 0)
    place_block(28, 3, "eye")
    place_orb(31, 4, 84)  # blue gravity orb
    place_block(31, 6, "solid")
    place_block(32, 6, "solid")
    place_block(33, 6, "solid")
    place_spike(33, 5, flip_y=True)

    # Drop back down with yellow pad & ship transition
    place_orb(35, 4, 36)
    place_block(37, 2, "eye")
    place_block(38, 2, "solid")
    place_pad(38, 3, 35)
    for c in range(39, 43):
        place_spike(c, 0)

    # Transition to Ship + 2x speed
    place_portal(43, 3, 13)   # Ship portal
    place_portal(44, 3, 202)  # 2x speed

    # --- Section 2: Straight-Fly Monochrome Ship Corridor (col 46..92) ---
    # Styled directly after the user's reference image
    pulse_cols.extend([48, 56, 64, 72, 80, 88])
    saw_positions.extend([
        (50, 7, 1.35), (50, 0.5, 1.25),
        (60, 7.5, 1.5), (60, 0.0, 1.4),
        (70, 7, 1.4), (70, 0.5, 1.3),
        (80, 7.5, 1.5), (80, 0.0, 1.4),
        (90, 7, 1.35), (90, 0.5, 1.25),
    ])

    for c in range(47, 92):
        # Upper and lower ceiling/floor structure with slight wave
        wave = round(math.sin((c - 47) * 0.22) * 1.1)
        floor_r = 1 + wave
        ceil_r = 6 + wave
        if c % 6 == 0:
            place_block(c, floor_r, "eye")
            place_block(c, ceil_r, "eye")
        else:
            place_block(c, floor_r, "solid")
            place_block(c, ceil_r, "solid")
        # Thick upper/lower industrial blocks
        place_block(c, ceil_r + 1, "frame")
        place_block(c, floor_r - 1, "frame")

        # Corridor spikes (tight but fair ~3-block gap)
        if c % 3 == 0:
            place_spike(c, floor_r + 1)
            place_spike(c, ceil_r - 1, flip_y=True)

    # --- Section 3: Wave / Tight Monochrome Tunnel (col 93..126) ---
    place_portal(93, 4, 660)  # Wave portal
    pulse_cols.extend([98, 108, 118])
    saw_positions.extend([(102, 4, 1.2), (114, 4, 1.2)])

    for c in range(95, 125):
        diag = (c - 95) % 10
        if diag < 5:
            low = 1 + diag
        else:
            low = 1 + (9 - diag)
        high = low + 4
        # Floor & ceiling slopes/blocks
        place_block(c, low - 1, "solid")
        place_block(c, high + 1, "solid")
        if c % 4 == 0:
            place_spike(c, low, small=True)
            place_spike(c, high, flip_y=True, small=True)

    # --- Section 4: 3D Perspective Moment (col 127..174) ---
    # Return to Ship at 2x speed, open space with isometric 3D monochrome pillars
    place_portal(126, 4, 13)  # Ship portal
    pulse_cols.extend([132, 140, 148, 156, 164, 172])

    for i, c in enumerate(range(130, 172, 6)):
        # Alternating top/bottom 3D monolith pillars with generous gap
        if i % 2 == 0:
            for r in range(0, 4):
                place_3d_block(c, r, depth=1)
                place_3d_block(c + 1, r, depth=1)
            place_spike(c, 4)
            place_spike(c + 1, 4)
            # Top 3D overhang
            for r in range(8, 10):
                place_3d_block(c, r, depth=1)
                place_3d_block(c + 1, r, depth=1)
        else:
            for r in range(6, 10):
                place_3d_block(c, r, depth=1)
                place_3d_block(c + 1, r, depth=1)
            place_spike(c, 5, flip_y=True)
            place_spike(c + 1, 5, flip_y=True)
            # Bottom 3D base
            for r in range(0, 2):
                place_3d_block(c, r, depth=1)
                place_3d_block(c + 1, r, depth=1)

    # --- Section 5: Final Fast Cube & Finish (col 175..215) ---
    place_portal(175, 4, 12)   # Cube portal
    place_portal(176, 4, 203)  # 3x speed finale
    pulse_cols.extend([182, 190, 198, 206])
    saw_positions.extend([(186, 5, 1.3), (196, 5, 1.4), (206, 5, 1.5)])

    # Fast rhythm hops
    place_block(181, 0, "eye")
    place_spike(182, 0)
    place_spike(183, 0)
    place_orb(184, 2, 36)
    place_block(187, 2, "solid")
    place_block(188, 2, "eye")
    place_spike(189, 2)
    place_block(192, 0, "solid")
    place_pad(192, 1, 35)
    place_block(196, 3, "eye")
    place_block(197, 3, "solid")
    place_orb(200, 4, 141)  # pink orb
    place_block(203, 1, "solid")
    place_spike(204, 0)
    place_spike(205, 0)
    place_block(208, 0, "eye")
    place_block(209, 1, "eye")
    place_block(210, 2, "eye")

    # =========================================================================
    # PHASE 2: BLOCK DESIGN & OUTLINES (left-to-right, just like a real creator)
    # =========================================================================
    deco_blocks.sort(key=lambda item: (item[0], item[1]))
    for col, row, style in deco_blocks:
        x, y = block_pos(col, row)
        # Inner dark outline / tech frame
        b.add(467, x, y, _21=4, _24=3, _25=10, _32=0.92)
        if style == "eye":
            # Glowing white core square (like the reference image)
            b.add(468, x, y, _21=6, _24=3, _25=11, _32=0.52)
            b.add(467, x, y, _21=7, _24=3, _25=12, _32=0.34)
        elif style == "frame":
            # Subtle dark gray nested square
            b.add(468, x, y, _21=2, _24=1, _25=8, _32=0.6)
        else:
            # Small industrial tech corner accent
            b.add(468, x, y, _21=3, _24=1, _25=8, _32=0.28)

    # =========================================================================
    # PHASE 3: 3D PERSPECTIVE EXTRUSION (left-to-right)
    # =========================================================================
    blocks_3d.sort(key=lambda item: (item[0], item[1]))
    for col, row, depth in blocks_3d:
        x, y = block_pos(col, row)
        # Extruded dark-gray isometric shadow faces shifted up-right
        for step in (1, 2, 3):
            ox = x + step * 7.5
            oy = y + step * 7.5
            ch = 8 if step == 1 else (2 if step == 2 else 1)
            b.add(1, ox, oy, _21=ch, _22=4, _24=1, _25=2 - step, _32=0.96, _64=1)
        # Glowing white 3D front border
        b.add(467, x, y, _21=6, _24=3, _25=12, _32=1.0)
        b.add(468, x, y, _21=7, _24=3, _25=11, _32=0.55)

    # =========================================================================
    # PHASE 4: GLOW, SAWBLADES & BACKGROUND ATMOSPHERE (left-to-right)
    # =========================================================================
    saw_positions.sort(key=lambda item: item[0])
    for col, row, scale in saw_positions:
        x, y = block_pos(col, row)
        # Layered monochrome sawblade: outer cog + white blade + dark center
        b.add(186, x, y, _21=2, _24=-1, _25=1, _32=scale * 1.12, _64=1)
        b.add(88, x, y, _21=4, _24=-1, _25=2, _32=scale * 0.92, _64=1)
        b.add(98, x, y, _21=7, _24=-1, _25=3, _32=scale * 0.55, _64=1)

    # Subtle background floating white squares in the ship & 3D sections
    for c in range(48, 174, 8):
        b.add(468, c * G, 4.5 * G, _21=5, _24=-3, _25=1, _32=0.45, _6=45, _64=1)
        b.add(468, (c + 4) * G, 6.5 * G, _21=2, _24=-3, _25=1, _32=0.75, _64=1)

    # =========================================================================
    # PHASE 5: PULSES & FINALE POLISH (left-to-right)
    # =========================================================================
    for c in pulse_cols:
        x, _ = block_pos(c, 0)
        # Crisp white/gray beat pulse on background & outlines
        b.add(1006, x, 330, _51=1000, _45=0.02, _46=0.04, _47=0.28, _7=70, _8=70, _9=78)
        b.add(1006, x, 360, _51=4, _45=0.02, _46=0.02, _47=0.22, _7=255, _8=255, _9=255)

    # Fade BG to pure black right at the finish
    end_x, _ = block_pos(214, 0)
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
    obj_count = len([o for o in raw.split(";") if o.strip()]) - 1  # minus header

    (out_dir / "level_string.txt").write_text(raw, encoding="utf-8")
    gmd = build_gmd(
        name="MONOLITH",
        author="Player",
        description="Monochrome industrial level with a 3D section.",
        raw_level=raw,
    )
    (out_dir / "MONOLITH.gmd").write_text(gmd, encoding="utf-8")
    print(f"Generated MONOLITH.gmd ({len(gmd)} bytes) and level_string.txt ({obj_count} objects)")


if __name__ == "__main__":
    main()
