"""Parametric single-color FDM Clip-On LiPo Battery Backpack ("Luna-C6 Backpack v1")
for the Waveshare ESP32-C6-LCD-1.47 Cat Enclosure (`Luna-C6 v3`).

Designed to clip onto the existing finished cat enclosure (`out/cat_body_front.step` +
`out/cat_back_cover.step`) without modifying any existing cat STL/STEP parts, and
plug rigidly into the backward-exiting Hama 90-degree USB-C adapter on the left cheek.

Ordered Hardware Bays (with 1.0 mm internal wall protecting soft LiPo from PCB pins):
  1. 803040 3.7V 1000mAh LiPo pouch (40.0 x 30.0 x 8.0 mm, B0GJSH4J3S)
  2. Aideepen USB-C TC4056 Charger w/ Protection (~27.0 x 17.3 x 4.2 mm, B0BZSB3SBN)
  3. Eltichorix 5V Mini Boost Step-Up (22.0 x 11.0 x 4.0 mm, B0H38WW9CZ -> solder bridges to 5V!)
  4. SUCHUANGUANG SS12D00G3 Mini Slide Switch (8.5 x 4.0 x 4.0 mm + 3.0 mm knob, B08SJ2HVQB)
  5. PENGLIN USB-C Male Breakout Board (~12.0 x 13.5 x 3.2 mm PCB + male plug, B0D7V6XTYB)

Exports (`out/`):
  - `cat_backpack_body.stl` / `.step`     (prints upright flat on Z=0, zero supports)
  - `cat_backpack_divider.stl` / `.step`  (flat 1.2 mm drop-in LiPo shield plate, zero supports)
  - `cat_backpack_lid.stl` / `.step`      (prints flat on debossed outer back face, zero supports)
  - `cat_backpack_top_clip.stl` / `.step` (prints flat on side, zero supports, top handle + crown clip)
  - `cat_with_backpack_assembly.step`     (full assembly audit STEP)
"""

from pathlib import Path
import math
from build123d import (
    Align,
    Axis,
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    Circle,
    Color,
    Compound,
    Cylinder,
    Locations,
    Mode,
    Plane,
    Polygon,
    Polyline,
    Pos,
    Rectangle,
    RectangleRounded,
    Rot,
    SlotOverall,
    Spline,
    chamfer,
    export_step,
    export_stl,
    extrude,
    fillet,
    import_step,
    loft,
    make_face,
)

# ==============================================================================
# 1. PARAMETRIC DIMENSIONS & WORLD DATUMS (matching build_cat_enclosure.py)
# ==============================================================================

BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "out"

# Existing cat body/USB-C reference datums
EYE_Y = -9.95
EYE_Z = 31.00
HEAD_BACK_Y = 9.00
HEAD_CROWN_Z = 49.00
TORSO_W_HALF = 23.50
TORSO_BACK_Y = 10.00
EAR_MAX_TRAVEL_MM = 0.75

# Hama 90-deg USB-C adapter rear exit centerline (from build_cat_enclosure.py)
HAMA_INNER_X = -20.80
HAMA_THICK_X = 6.70
HAMA_CX = HAMA_INNER_X - HAMA_THICK_X / 2.0   # -24.15 mm
HAMA_HEIGHT_Z = 12.70
HAMA_CZ = EYE_Z                               # 31.00 mm
HAMA_FRONT_Y = -10.63
HAMA_TOTAL_LEN = 21.20                        # User-measured total adapter length = 21.2 mm
HAMA_BACK_Y = HAMA_FRONT_Y + HAMA_TOTAL_LEN   # +10.57 mm (extends 1.57 mm past HEAD_BACK_Y = +9.00 mm)

# Backpack Main Envelope (world coordinates; clears tail Z <= 8.85 and head crown Z = 49.00)
BP_Z_BOT = 10.20
BP_Z_TOP = 48.00
BP_W = 49.00                                  # X = -24.50 .. +24.50 mm
BP_X_HALF = BP_W / 2.0
BP_Y_FRONT = 9.35                             # 0.35 mm behind flat head back (+9.00 mm)
BP_Y_TORSO_RELIEF = 10.35                     # 0.35 mm behind torso back (+10.00 mm) for Z <= 14.8 mm
BP_Y_BACK = 28.10                             # Main body rear rim (lid closes back from +28.10 to +30.80)
BP_CORNER_R = 4.00

# Internal Z/Y partitions inside backpack body (open rear cavity + drop-in protective divider)
BP_FRONT_BAY_Y0 = 12.00                       # Front wall: 1.65 mm at lower relief, 2.65 mm upper
BP_FRONT_BAY_Y1 = 17.15                       # Locating ribs & seating bosses end flush at +17.15 mm
DIVIDER_Y0 = 17.25                            # Drop-in 1.20 mm shield plate (Y = +17.25 .. +18.45)
DIVIDER_Y1 = 18.45
# LiPo bay spans Y = 18.45 .. 28.10 (+ 1.40 mm lid recess -> up to 29.50 total depth!)

# Left USB-C Docking Pod (rigid self-aligned pocket for Hama + PENGLIN Male Breakout)
POD_X_MIN = -30.20
POD_X_MAX = -19.50
POD_Z_MIN = 21.30
POD_Z_TOP = 43.20                             # Raised slightly so 45-deg self-supporting gable roof clears Hama!
POD_Y_FRONT = 9.35                            # Flush with BP_Y_FRONT; shrouds rear 1.22 mm of 21.2 mm Hama adapter!
POD_TUNNEL_X0 = -28.00                        # 7.50 mm wide tunnel for 6.7 mm Hama + breakout PCB
POD_TUNNEL_X1 = -20.50                        # Leaves 1.30 mm solid wall to LiPo bay (lipo_x0 = -19.20)
POD_TUNNEL_Z0 = 23.80                         # Side height 23.80..37.80 + 45-deg peak to 41.55 mm
POD_TUNNEL_Z1 = 37.80

# Waist Clip Straps ("Clip-/Träger-Halterung", printed flat on Z=10.20..13.80, zero supports)
CLIP_Z_BOT = BP_Z_BOT                         # 10.20 mm
CLIP_Z_TOP = 13.80                            # 3.60 mm tall horizontal straps (clear of head flare >= 14.5!)
CLIP_THICK = 2.20

# Top-Center Crown Clip Tenon Socket (clear above Boost Z <= 43.2 and LiPo Z <= 43.2)
SOCKET_X_HALF = 4.25
SOCKET_Y0 = 12.40
SOCKET_Y1 = 18.20
SOCKET_Z0 = 44.60

# Lid dimensions
LID_OUTER_Y = 30.80                           # 2.70 mm thick main lid (Y = 28.10 .. 30.80), flat back down!
LID_STEP_DEPTH = 1.30                         # Stepped registration recess in body (Y = 26.80 .. 28.10)
LID_LIP_CLEAR = 0.25                          # Radial slip-fit clearance


# ==============================================================================
# 2. BACKPACK BODY BUILDER (`cat_backpack_body`)
# ==============================================================================

def build_waist_clip_straps() -> object:
    """Build symmetric left & right waist clip arms wrapping along torso sides
    (Z = 10.20 .. 13.80 mm) and hooking gently around the torso front R=5.5 corners.
    Behind Y = +10.45 mm, the strap root steps inward to |X| = 20.00 mm (wrapping
    around the body's R=4.0 lower corner fillet) and adds a 45-deg upper gusset
    fusing cleanly into the backpack shell back to Y = +18.00 mm."""
    straps = []
    for sx in (-1.0, 1.0):
        # Inner profile points: |X|=23.82 clears torso side (+-23.50) for Y <= 10.35,
        # then steps inward to |X|=20.00 behind Y=10.50 to fuse into the R=4.0 corner & floor!
        inner_pts = [
            (sx * 20.00, 18.00),
            (sx * 20.00, 10.50),
            (sx * 23.82, 10.35),
            (sx * 23.82, 0.00),
            (sx * 23.82, -8.50),
            (sx * 23.58, -9.80),
            (sx * 23.28, -10.65),
            (sx * 23.06, -11.30),
            (sx * 23.85, -12.10),
        ]
        outer_pts = [
            (sx * 24.50, 18.00),
            (sx * (23.82 + CLIP_THICK), 16.50),
            (sx * (23.82 + CLIP_THICK), 10.35),
            (sx * (23.82 + CLIP_THICK), 0.00),
            (sx * (23.82 + CLIP_THICK), -8.50),
            (sx * (23.58 + CLIP_THICK), -9.90),
            (sx * (23.28 + CLIP_THICK), -10.90),
            (sx * (23.15 + CLIP_THICK), -11.65),
            (sx * 24.95, -12.35),
        ]
        poly_pts = inner_pts + list(reversed(outer_pts))
        if sx < 0:
            poly_pts = list(reversed(poly_pts))
        with BuildPart() as sb:
            with BuildSketch(Plane.XY.offset(CLIP_Z_BOT)):
                Polygon(*poly_pts)
            extrude(amount=CLIP_Z_TOP - CLIP_Z_BOT)

            # 45-deg upper-outer gusset along the root (Y = 10.45 .. 16.50, tapering to 18.00)
            # Connects strap outer face (26.02 at Z=13.80) flush into flank (24.50 at Z=15.32)
            gusset_h = (23.82 + CLIP_THICK) - 24.50  # 1.52 mm -> 45 deg slope!
            with BuildSketch(Plane.XY.offset(CLIP_Z_TOP)):
                g_pts = [
                    (sx * 20.00, 18.00),
                    (sx * 20.00, 10.45),
                    (sx * (23.82 + CLIP_THICK), 10.45),
                    (sx * (23.82 + CLIP_THICK), 16.50),
                    (sx * 24.50, 18.00),
                ]
                if sx < 0:
                    g_pts = list(reversed(g_pts))
                Polygon(*g_pts)
            with BuildSketch(Plane.XY.offset(CLIP_Z_TOP + gusset_h)):
                gt_pts = [
                    (sx * 20.00, 18.00),
                    (sx * 20.00, 10.45),
                    (sx * 24.50, 10.45),
                    (sx * 24.50, 18.00),
                ]
                if sx < 0:
                    gt_pts = list(reversed(gt_pts))
                Polygon(*gt_pts)
            loft(ruled=True)

            # Round outer front tip gently
            tip_edges = [e for e in sb.edges().filter_by(Axis.Z) if e.center().Y < -11.8]
            if tip_edges:
                fillet(tip_edges, radius=0.35)
        straps.append(sb.part)
    return straps[0] + straps[1]


def build_cat_backpack_body() -> object:
    """Build the main upright-printable backpack shell with waist clips, left USB-C pod,
    LiPo compartment, 1.0 mm divider wall, TC4056 / Boost / Slide-Switch bays, and top clip socket."""
    main_h = BP_Z_TOP - BP_Z_BOT
    main_cz = (BP_Z_BOT + BP_Z_TOP) / 2.0

    # 1. Main outer shell block (Y = 9.35 .. 27.50)
    with BuildPart() as shell_bp:
        p_shell = Plane(origin=(0.0, BP_Y_FRONT, main_cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_shell):
            RectangleRounded(BP_W, main_h, BP_CORNER_R)
        extrude(amount=BP_Y_BACK - BP_Y_FRONT)

    # 2. Left USB-C Docking Pod with 45-deg self-supporting underside ramp
    pod_cx = (POD_X_MIN + POD_X_MAX) / 2.0
    pod_cz = (POD_Z_MIN + POD_Z_TOP) / 2.0
    with BuildPart() as pod_bp:
        # Upper pod block
        p_pod = Plane(origin=(pod_cx, POD_Y_FRONT, pod_cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_pod):
            RectangleRounded(POD_X_MAX - POD_X_MIN, POD_Z_TOP - POD_Z_MIN, 1.2)
        extrude(amount=BP_Y_BACK - POD_Y_FRONT)

        # Self-supporting ~47 deg ramp under left pod (X=-24.5, Z=15.85 up to X=-30.2, Z=21.3+)
        ramp_pts = [
            (-24.50, 15.85),
            (POD_X_MIN, POD_Z_MIN + 1.20),
            (-21.00, POD_Z_MIN + 1.20),
            (-21.00, 15.85),
        ]
        with BuildSketch(Plane(origin=(0, POD_Y_FRONT, 0), x_dir=(1, 0, 0), y_dir=(0, 0, 1))):
            Polygon(*ramp_pts)
        extrude(amount=-(BP_Y_BACK - POD_Y_FRONT))

    solid = shell_bp.part + pod_bp.part

    # Lower torso-back relief (Y = 9.00 .. 10.35 for Z <= 14.8, chamfered up to 15.8) cut BEFORE straps
    with BuildPart() as relief_bp:
        with BuildSketch(Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), y_dir=(0, 0, 1)).offset(-BP_X_HALF - 1.0)):
            Polygon(
                (BP_Y_FRONT - 1.0, BP_Z_BOT - 0.5),
                (BP_Y_TORSO_RELIEF, BP_Z_BOT - 0.5),
                (BP_Y_TORSO_RELIEF, 14.80),
                (BP_Y_FRONT, 15.85),
                (BP_Y_FRONT - 1.0, 15.85),
            )
        extrude(amount=BP_W + 2.0)

    straps = build_waist_clip_straps()
    solid = (solid - relief_bp.part) + straps

    # 3. Cut all reliefs, bays, ports, wire channels, socket, and lid step
    with BuildPart() as cutters:
        # 3b. Left USB-C Docking Pod open tunnel with 45-deg self-supporting gable roof (zero overhangs!)
        tun_cx = (POD_TUNNEL_X0 + POD_TUNNEL_X1) / 2.0
        tun_w = POD_TUNNEL_X1 - POD_TUNNEL_X0
        gable_peak_z = POD_TUNNEL_Z1 + tun_w / 2.0
        p_tun = Plane(origin=(0.0, POD_Y_FRONT - 0.5, 0.0), x_dir=(1, 0, 0), y_dir=(0, 0, 1))
        with BuildSketch(p_tun):
            Polygon(
                (POD_TUNNEL_X0, POD_TUNNEL_Z0),
                (POD_TUNNEL_X1, POD_TUNNEL_Z0),
                (POD_TUNNEL_X1, POD_TUNNEL_Z1),
                (tun_cx, gable_peak_z),
                (POD_TUNNEL_X0, POD_TUNNEL_Z1),
            )
        extrude(amount=-((BP_Y_BACK - POD_Y_FRONT) + 1.5))

        # Internal wire pass-through slot from pod to Boost bay (punches -20.50 .. -19.10 wall at Z = 33.2 .. 37.8)
        with Locations(Pos(-19.80, 15.10, 35.50)):
            Box(2.00, 4.20, 4.60)

        # 3c. Unified Wide-Open Main Interior Cavity (Y = 12.00 .. 28.20, X = -19.20 .. +22.30)
        # Open from the back so TC4056, Boost, Switch, drop-in Divider & 803040 LiPo install effortlessly!
        # Stepped/45-deg ramped ceiling keeps overhang < 5% while clearing Boost (Z<=42.9), Divider (<=42.65), LiPo (<=42.6), and Top Socket (Z>=44.6).
        lipo_x0, lipo_x1 = -19.20, 22.30
        lipo_z0, lipo_z1 = 12.20, 42.90
        lipo_top_z = 46.75
        p_cav_yz = Plane(origin=(lipo_x0, 0.0, 0.0), x_dir=(0, 1, 0), y_dir=(0, 0, 1))
        with BuildSketch(p_cav_yz):
            Polygon(
                (BP_FRONT_BAY_Y0, lipo_z0),
                (BP_Y_BACK + 0.5, lipo_z0),
                (BP_Y_BACK + 0.5, lipo_top_z),
                (BP_FRONT_BAY_Y1 + (lipo_top_z - lipo_z1), lipo_top_z),
                (BP_FRONT_BAY_Y1, lipo_z1),
                (BP_FRONT_BAY_Y0, lipo_z1),
            )
        extrude(amount=lipo_x1 - lipo_x0)

        # Extra 45-deg pitched gable above front bay outside Top Socket (|X| > 4.65) to minimize overhang!
        for rx0, rx1 in [(lipo_x0, -4.65), (4.65, lipo_x1)]:
            p_roof_yz = Plane(origin=(rx0, 0.0, 0.0), x_dir=(0, 1, 0), y_dir=(0, 0, 1))
            with BuildSketch(p_roof_yz):
                Polygon(
                    (BP_FRONT_BAY_Y0, lipo_z1 - 0.1),
                    (BP_FRONT_BAY_Y1, lipo_z1 - 0.1),
                    ((BP_FRONT_BAY_Y0 + BP_FRONT_BAY_Y1) / 2.0, lipo_z1 + 2.50),
                )
            extrude(amount=rx1 - rx0)

        # 3f. Right-Wall (+X = 22.50 .. 24.50) Cutouts:
        # TC4056 USB-C charging port (vertical pill 11.6 tall in Z x 4.8 wide in Y centered at Y=14.60, Z=21.10)
        p_rport = Plane(origin=(21.50, 14.60, 21.10), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        with BuildSketch(p_rport):
            with Locations(Rot(0, 0, 90)):
                SlotOverall(11.6, 4.8)
        extrude(amount=5.0)
        # Charge status LED peek hole at (Y=14.60, Z=28.40)
        with Locations(Pos(23.50, 14.60, 28.40) * Rot(0, 90, 0)):
            Cylinder(radius=1.10, height=5.0)

        # SS12D00G3 Slide Switch actuator slot (2.7 x 7.4 mm pill centered at Y=14.60, Z=38.20)
        p_rsw = Plane(origin=(21.50, 14.60, 38.20), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        with BuildSketch(p_rsw):
            with Locations(Rot(0, 0, 90)):
                SlotOverall(7.4, 2.7)
        extrude(amount=5.0)

        # 3g. Top-Center Socket for Crown Clip (X = -4.25 .. +4.25, Y = 12.40 .. 18.20, Z = 44.60 .. 48.20)
        with Locations(Pos(0.0, (SOCKET_Y0 + SOCKET_Y1) / 2.0, (SOCKET_Z0 + BP_Z_TOP) / 2.0 + 0.1)):
            Box(2 * SOCKET_X_HALF, SOCKET_Y1 - SOCKET_Y0, (BP_Z_TOP - SOCKET_Z0) + 0.4)

        # 3h. Rear Lid Stepped Registration Recess (Y = 25.90 .. 27.60)
        # Main body inner perimeter step: 44.8 x 33.8 mm (wall rim >= 2.0 mm all around!)
        p_step = Plane(origin=(0.0, BP_Y_BACK - LID_STEP_DEPTH, main_cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_step):
            RectangleRounded(BP_W - 3.60, main_h - 3.60, 2.2)
        extrude(amount=LID_STEP_DEPTH + 0.2)

    solid = solid - cutters.part

    # 4. Open-Backed Internal Locating Ribs & Divider Seating Bosses (protrude forward Y = 12.00 .. 17.15)
    rib_y0 = BP_FRONT_BAY_Y0 - 0.20                # Embed 0.20 mm into solid front wall for clean Boolean fuse
    rib_y1 = BP_FRONT_BAY_Y1                      # Flush seating plane at +17.15 mm (0.10 mm clear of divider)
    with BuildPart() as ribs_bp:
        # 4a. TC4056 Left Vertical Stop (X = -7.00 .. -5.50, Z = 12.00 .. 29.80)
        with Locations(Pos(-6.25, (rib_y0 + rib_y1) / 2.0, (12.00 + 29.80) / 2.0)):
            Box(1.50, rib_y1 - rib_y0, 17.80)

        # 4b. Boost Support Shelves (2 short ledges leaving X = -5.5..+2.5 open for wires; >= 1.3 mm vertical tip + 45-deg bevel)
        # Left Boost shelf (X = -11.50 .. -5.50, Z = 30.20 .. 31.60)
        p_bl_yz = Plane(origin=(-11.50, 0.0, 0.0), x_dir=(0, 1, 0), y_dir=(0, 0, 1))
        with BuildSketch(p_bl_yz):
            Polygon(
                (rib_y0, 27.60),
                (15.20, 30.30),
                (15.20, 31.60),
                (rib_y0, 31.60),
            )
        extrude(amount=6.00)
        # Right Boost shelf (X = +2.50 .. +11.10, stays >= 29.90 above TC4056!)
        p_br_yz = Plane(origin=(2.50, 0.0, 0.0), x_dir=(0, 1, 0), y_dir=(0, 0, 1))
        with BuildSketch(p_br_yz):
            Polygon(
                (rib_y0, 29.90),
                (15.20, 29.90),
                (15.20, 31.60),
                (rib_y0, 31.60),
            )
        extrude(amount=8.60)

        # 4c. Boost Left & Right Vertical Stops (reaching Y = 17.15 to seat Divider!)
        with Locations(Pos(-12.35, (rib_y0 + rib_y1) / 2.0, (31.60 + 42.80) / 2.0)):
            Box(1.50, rib_y1 - rib_y0, 11.20)
        with Locations(Pos(11.90, (rib_y0 + rib_y1) / 2.0, (31.60 + 42.80) / 2.0)):
            Box(1.40, rib_y1 - rib_y0, 11.20)

        # 4d. SS12D00G3 Switch Bottom Cradle Ledge (Z = 32.40 .. 33.65, clears switch 33.95 & pins Z>=34.5!)
        p_swl_yz = Plane(origin=(17.80, 0.0, 0.0), x_dir=(0, 1, 0), y_dir=(0, 0, 1))
        with BuildSketch(p_swl_yz):
            Polygon(
                (rib_y0, 31.20),
                (13.25, 32.45),
                (16.60, 32.45),
                (16.60, 33.65),
                (rib_y0, 33.65),
            )
        extrude(amount=4.60)
        # Tiny bottom-left switch stop (leaves Z >= 35.2 wide open for 3 solder pins!)
        with Locations(Pos(17.10, (rib_y0 + 16.60) / 2.0, 33.80)):
            Box(1.40, 16.60 - rib_y0, 2.60)

        # 4e. Corner Divider Seating Bosses on Left Wall (Y = 12.00 .. 17.15)
        with Locations(Pos(-18.00, (rib_y0 + rib_y1) / 2.0, 13.70)):
            Box(2.60, rib_y1 - rib_y0, 3.20)
        with Locations(Pos(-18.00, (rib_y0 + rib_y1) / 2.0, 41.00)):
            Box(2.60, rib_y1 - rib_y0, 3.60)

    solid = solid + ribs_bp.part
    return solid


# ==============================================================================
# 2b. DROP-IN PROTECTIVE DIVIDER SHIELD (`cat_backpack_divider`)
# ==============================================================================

def build_cat_backpack_divider() -> object:
    """Build the flat 1.20 mm drop-in protective plate (Y = 17.25 .. 18.45) that
    shields the soft 803040 LiPo pouch from sharp PCB pins once electronics are wired.
    Prints dead-flat on Z = 0 with zero supports."""
    div_w = 41.10                                 # X = -19.00 .. +22.10 (cx = +1.55)
    div_h = 30.25                                 # Z = 12.40 .. 42.65 (cz = 27.525)
    div_thick = DIVIDER_Y1 - DIVIDER_Y0           # 1.20 mm
    div_cx = 1.55
    div_cz = 27.525

    with BuildPart() as div_bp:
        p_div = Plane(origin=(div_cx, DIVIDER_Y0, div_cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_div):
            RectangleRounded(div_w, div_h, 1.5)
        extrude(amount=div_thick)

        with BuildPart(mode=Mode.SUBTRACT):
            # Left LiPo B+/B- wire routing notch (X = -19.2 .. -13.2, Z = 15.6 .. 26.5)
            with Locations(Pos(-16.20, (DIVIDER_Y0 + DIVIDER_Y1) / 2.0, 21.05)):
                Box(6.20, 2.00, 10.90)
            # Top finger-pull / wire relief notch (X = -10.0 .. +10.0, Z = 40.5 .. 42.8)
            with Locations(Pos(0.0, (DIVIDER_Y0 + DIVIDER_Y1) / 2.0, 41.65)):
                Box(20.00, 2.00, 2.40)

    return div_bp.part


# ==============================================================================
# 3. BACKPACK LID BUILDER (`cat_backpack_lid`)
# ==============================================================================

def build_cat_backpack_lid() -> object:
    """Build the snap/glue rear backpack lid + left USB-C pod cap.
    Prints dead-flat on its outer rear face (Y = +30.20) with crisp debossed 0.8 mm
    cute backpack details (top flap, center buckle, lower front pocket & zipper) and
    a 1.40 mm hollow pod cavity inside so any Hama + PENGLIN length fits comfortably."""
    main_h = BP_Z_TOP - BP_Z_BOT
    main_cz = (BP_Z_BOT + BP_Z_TOP) / 2.0
    lid_thick = LID_OUTER_Y - BP_Y_BACK  # 2.70 mm

    with BuildPart() as lid_bp:
        # Main outer plate (Y = 27.50 .. 30.20)
        p_main = Plane(origin=(0.0, BP_Y_BACK, main_cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_main):
            RectangleRounded(BP_W, main_h, BP_CORNER_R)
        extrude(amount=lid_thick)

        # Left pod rear cap (matches POD_X_MIN..POD_X_MAX, POD_Z_MIN..POD_Z_TOP)
        pod_cx = (POD_X_MIN + POD_X_MAX) / 2.0
        pod_cz = (POD_Z_MIN + POD_Z_TOP) / 2.0
        p_pod_cap = Plane(origin=(pod_cx, BP_Y_BACK, pod_cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_pod_cap):
            RectangleRounded(POD_X_MAX - POD_X_MIN, POD_Z_TOP - POD_Z_MIN, 1.2)
        extrude(amount=lid_thick)

        # Gentle 45-deg pillow bevel on rear perimeter (Y = 29.20 .. 30.20 -> self-supporting flat-down!)
        back_face = lid_bp.faces().sort_by(Axis.Y)[-1]
        chamfer(back_face.edges(), length=0.90)

        # Inner stepped registration lip pressing into backpack body (Y = 26.95 .. 28.10, clears 803040 LiPo <= 26.40!)
        lip_h = 1.15
        p_lip_o = Plane(origin=(0.0, BP_Y_BACK - lip_h, main_cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_lip_o):
            RectangleRounded((BP_W - 3.60) - 2 * LID_LIP_CLEAR, (main_h - 3.60) - 2 * LID_LIP_CLEAR, 1.95)
        extrude(amount=lip_h + 0.1)

    with BuildPart() as lid_cutters:
        # Hollow out inside of registration lip (leave 1.6 mm lip wall thickness) & hollow left pod rear pocket
        p_lip_i = Plane(origin=(0.0, BP_Y_BACK - lip_h - 0.1, main_cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_lip_i):
            RectangleRounded((BP_W - 3.60) - 2 * LID_LIP_CLEAR - 3.2, (main_h - 3.60) - 2 * LID_LIP_CLEAR - 3.2, 1.4)
        extrude(amount=lip_h + 0.25)

        # Hollow pod extension inside lid (Y = 28.00 .. 29.50 -> 1.4 mm extra depth matching gable roof!)
        tun_cx = (POD_TUNNEL_X0 + POD_TUNNEL_X1) / 2.0
        tun_w = POD_TUNNEL_X1 - POD_TUNNEL_X0
        gable_peak_z = POD_TUNNEL_Z1 + tun_w / 2.0
        p_pod_cav = Plane(origin=(0.0, BP_Y_BACK - 0.20, 0.0), x_dir=(1, 0, 0), y_dir=(0, 0, 1))
        with BuildSketch(p_pod_cav):
            Polygon(
                (POD_TUNNEL_X0, POD_TUNNEL_Z0),
                (POD_TUNNEL_X1, POD_TUNNEL_Z0),
                (POD_TUNNEL_X1, POD_TUNNEL_Z1),
                (tun_cx, gable_peak_z),
                (POD_TUNNEL_X0, POD_TUNNEL_Z1),
            )
        extrude(amount=-1.60)

    # Build clean debossed detail grooves separately so Boolean subtraction is exact
    with BuildPart() as deco:
        # Top flap seam groove (1.1 mm wide, 0.80 mm deep from LID_OUTER_Y inward)
        p_deco = Plane(origin=(0.0, LID_OUTER_Y + 0.05, 0.0), x_dir=(1, 0, 0), y_dir=(0, 0, 1))
        with BuildSketch(p_deco):
            with Locations((0.0, 39.20)):
                RectangleRounded(36.0, 14.2, 5.0)
            with Locations((0.0, 39.80)):
                RectangleRounded(33.8, 13.0, 4.1, mode=Mode.SUBTRACT)
        extrude(amount=0.85)

        # Center strap + buckle outline on flap
        with BuildSketch(p_deco):
            with Locations((0.0, 34.50)):
                RectangleRounded(9.4, 7.6, 1.6)
            with Locations((0.0, 34.50)):
                RectangleRounded(6.8, 5.0, 0.9, mode=Mode.SUBTRACT)
            with Locations((0.0, 39.80)):
                Rectangle(4.8, 5.2)
            with Locations((0.0, 39.80)):
                Rectangle(2.8, 4.4, mode=Mode.SUBTRACT)
        extrude(amount=0.85)

        # Lower front backpack pocket seam + zipper line
        with BuildSketch(p_deco):
            with Locations((0.0, 20.80)):
                RectangleRounded(30.0, 13.0, 3.0)
            with Locations((0.0, 20.80)):
                RectangleRounded(27.8, 10.8, 2.1, mode=Mode.SUBTRACT)
            # Horizontal zipper slit inside pocket
            with Locations((0.0, 23.60)):
                SlotOverall(22.0, 1.10)
            # Little zipper pull tag
            with Locations((4.5, 22.10)):
                RectangleRounded(2.0, 3.2, 0.6)
        extrude(amount=0.85)

        # Subtle bottom pry notch (for opening lid later if snap-fit instead of glued)
        with Locations(Pos(0.0, LID_OUTER_Y - 0.90, BP_Z_BOT + 0.50)):
            Box(5.5, 2.2, 1.2)

    # Apply cutouts (skipping the unused draft Box inside lid_cutters by building lid cleanly)
    with BuildPart() as lid_clean_cut:
        p_lip_i = Plane(origin=(0.0, BP_Y_BACK - lip_h - 0.1, main_cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_lip_i):
            RectangleRounded((BP_W - 3.60) - 2 * LID_LIP_CLEAR - 3.2, (main_h - 3.60) - 2 * LID_LIP_CLEAR - 3.2, 1.4)
        extrude(amount=lip_h + 0.25)

        tun_cx = (POD_TUNNEL_X0 + POD_TUNNEL_X1) / 2.0
        tun_cz = (POD_TUNNEL_Z0 + POD_TUNNEL_Z1) / 2.0
        p_pod_cav = Plane(origin=(tun_cx, BP_Y_BACK - 0.20, tun_cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_pod_cav):
            RectangleRounded(POD_TUNNEL_X1 - POD_TUNNEL_X0, POD_TUNNEL_Z1 - POD_TUNNEL_Z0, 1.4)
        extrude(amount=1.60)

    lid = (lid_bp.part - lid_clean_cut.part) - deco.part
    return lid


# ==============================================================================
# 4. BACKPACK TOP CROWN CLIP & CARRY HANDLE (`cat_backpack_top_clip`)
# ==============================================================================

def build_cat_backpack_top_clip() -> object:
    """Build the printable top carry handle + forward crown clip.
    Inserts into the top-center socket of `cat_backpack_body` and arches smoothly
    over the cat head crown (Z = 49.00) with >= 0.25 mm rest clearance and front hook.
    Prints flat on its X side (X_world -> Z_print, 8.0 mm thick) with ZERO supports."""
    clip_w = 8.00                             # X = -4.00 .. +4.00 (clears moving ear button at X=-4.90!)

    with BuildPart() as clip_bp:
        # YZ plane centered at X = -clip_w/2, extruded +clip_w along +X
        p_yz = Plane(origin=(-clip_w / 2.0, 0.0, 0.0), x_dir=(0, 1, 0), y_dir=(0, 0, 1))

        # 1. Bottom tenon dropping into socket (explicitly Z = 44.85 .. 48.20 -> 0.25 mm bottom & side clearance!)
        tenon_z0 = SOCKET_Z0 + 0.25
        tenon_z1 = BP_Z_TOP + 0.20
        with BuildSketch(p_yz):
            with Locations(((SOCKET_Y0 + SOCKET_Y1) / 2.0, (tenon_z0 + tenon_z1) / 2.0)):
                Rectangle(SOCKET_Y1 - SOCKET_Y0 - 0.50, tenon_z1 - tenon_z0)
        extrude(amount=clip_w)

        # 2. Crown Clip Arm arching cleanly over cat head back (Y=+9.0 -> Z=44.1, flat Z=49.00, front hook Y=-10.5 -> Z=48.45)
        # Keep Z >= 48.05 behind Y=9.15 and Y <= 9.10 below Z=48.05 for ZERO overlap with body!
        arm_outer = [
            (18.00, 48.05),
            (17.60, 50.60),
            (12.50, 51.60),
            (3.00,  51.60),
            (-8.00, 51.60),
            (-10.80, 51.00),
            (-11.80, 49.80),
            (-11.50, 48.95),
        ]
        arm_inner = [
            (-10.75, 48.62),  # 0.17 mm clear of cat front crown fillet (48.45) & hooks below 49.00 flat top!
            (-9.80,  48.92),  # clear of 48.74
            (-8.00,  49.28),  # 0.28 mm above flat crown (49.00)
            (3.00,   49.28),
            (6.00,   48.62),  # clear of 48.25
            (8.20,   47.00),  # clear of 46.2 (Y = 8.2..9.10 < BP_Y_FRONT = 9.35)
            (9.10,   47.00),
            (9.10,   48.05),
        ]
        with BuildSketch(p_yz):
            Polygon(*(arm_outer + arm_inner))
        extrude(amount=clip_w)

        # 3. Cute Backpack Carry Handle Loop at top rear (sits on Z = 48.02, Y = 14.8 .. 24.8, Z = 48.02 .. 53.8)
        with BuildSketch(p_yz):
            with Locations((19.80, 50.92)):
                RectangleRounded(10.0, 5.8, 2.5)
            with Locations((19.80, 50.92)):
                RectangleRounded(5.6, 2.6, 1.1, mode=Mode.SUBTRACT)
        extrude(amount=clip_w)

        # Gentle edge chamfer on top handle & outer arm edges
        fillet_edges = [e for e in clip_bp.edges() if e.length > 0.8 and e.center().Z > 52.8]
        if fillet_edges:
            try:
                fillet(fillet_edges, radius=0.5)
            except Exception:
                pass

    return clip_bp.part


# ==============================================================================
# 5. ORIENT FOR PRINT & LIGHTWEIGHT HARDWARE PLACEHOLDERS
# ==============================================================================

def orient_for_print(part, mode: str):
    """Orient printable part flat onto Z = 0 with minimum/zero supports."""
    if mode == "body_upright":
        bb = part.bounding_box()
        return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * part
    if mode == "divider_flat":
        p = Rot(-90, 0, 0) * part
        bb = p.bounding_box()
        return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * p
    if mode == "lid_flat":
        # Rotate +Y outer back face down to -Z -> Z = 0
        p = Rot(90, 0, 0) * part
        bb = p.bounding_box()
        return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * p
    if mode == "clip_flat":
        # Rotate X_world side flat onto Z = 0
        p = Rot(0, -90, 0) * part
        bb = p.bounding_box()
        return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * p
    return part


def build_hardware_placeholders() -> list[tuple[str, object, Color]]:
    """Build B-Rep placeholders for the Hama adapter and all 5 ordered backpack components."""
    items = []

    # 1. Hama 90-deg USB-C adapter (6.7 thick X x ~25.0 mm Y x 12.7 mm Z) with hollow female socket
    with BuildPart() as hama_bp:
        p_hama = Plane(origin=(HAMA_CX, HAMA_FRONT_Y, HAMA_CZ), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_hama):
            RectangleRounded(HAMA_THICK_X, HAMA_HEIGHT_Z, 2.8)
        extrude(amount=HAMA_BACK_Y - HAMA_FRONT_Y)
        # Male plug into Waveshare USB-C at X = -20.41, Y = -5.13
        with Locations(Pos(-19.50, -5.13, HAMA_CZ)):
            Box(5.5, 8.4, 2.6)
        # Female USB-C receptacle pocket on rear face (HAMA_BACK_Y)
        with BuildPart(mode=Mode.SUBTRACT):
            with Locations(Pos(HAMA_CX, HAMA_BACK_Y - 3.0, HAMA_CZ)):
                Box(2.9, 7.2, 8.8)
    items.append(("hama_90_usbc_adapter", hama_bp.part, Color(0.15, 0.15, 0.17)))

    # 2. PENGLIN USB-C Male Breakout plugged into Hama rear face (Y = +14.37 .. +27.50)
    with BuildPart() as penglin_bp:
        # Male metal tongue inside Hama
        with Locations(Pos(HAMA_CX, HAMA_BACK_Y - 3.2, HAMA_CZ)):
            Box(2.6, 6.7, 8.4)
        # Breakout PCB behind Hama rear face
        with Locations(Pos(HAMA_CX, HAMA_BACK_Y + 6.5, HAMA_CZ)):
            Box(3.2, 13.0, 12.0)
    items.append(("penglin_usbc_male_breakout", penglin_bp.part, Color(0.10, 0.45, 0.25)))

    # 3. 803040 LiPo pouch (40.0 x 8.0 x 30.0 mm) inside Rear LiPo Bay (Y = 18.6 .. 26.6)
    with BuildPart() as lipo_bp:
        with Locations(Pos(1.50, 22.60, 27.60)):
            Box(40.0, 8.0, 30.0)
    items.append(("lipo_803040_1000mah", lipo_bp.part, Color(0.75, 0.77, 0.80)))

    # 4. Aideepen USB-C TC4056 (27.0 x 4.2 x 17.3 mm) in TC4056 bay
    with BuildPart() as tc_bp:
        with Locations(Pos(8.50, 14.50, 21.10)):
            Box(27.0, 4.2, 17.3)
        # USB-C port flush toward +X right wall (9.0 mm wide in Z x 3.2 mm thick in Y)
        with Locations(Pos(22.10, 14.50, 21.10)):
            Box(3.5, 3.2, 9.0)
    items.append(("tc4056_usbc_charger", tc_bp.part, Color(0.12, 0.30, 0.65)))

    # 5. Eltichorix 5V Mini Boost (22.0 x 4.0 x 11.0 mm) in Boost bay
    with BuildPart() as boost_bp:
        with Locations(Pos(-0.20, 14.50, 37.40)):
            Box(22.0, 4.0, 11.0)
    items.append(("eltichorix_5v_boost", boost_bp.part, Color(0.12, 0.38, 0.62)))

    # 6. SUCHUANGUANG SS12D00G3 Mini Slide Switch (body 4.0 x 4.0 x 8.5 + 3.0 mm knob out +X)
    with BuildPart() as sw_bp:
        with Locations(Pos(20.00, 14.60, 38.20)):
            Box(4.0, 4.0, 8.5)
        with Locations(Pos(23.50, 14.60, 38.20)):
            Box(3.0, 1.5, 1.5)
    items.append(("ss12d00g3_slide_switch", sw_bp.part, Color(0.22, 0.22, 0.24)))

    return items


# ==============================================================================
# 6. BUILD, EXPORT & FULL INTERFERENCE AUDIT
# ==============================================================================

def _overlap_vol(a, b) -> float:
    abb = a.bounding_box()
    bbb = b.bounding_box()
    if (abb.max.X < bbb.min.X or abb.min.X > bbb.max.X or
        abb.max.Y < bbb.min.Y or abb.min.Y > bbb.max.Y or
        abb.max.Z < bbb.min.Z or abb.min.Z > bbb.max.Z):
        return 0.0
    inter = a & b
    if not inter:
        return 0.0
    return sum(s.volume for s in inter.solids())


def build_all(export_files: bool = True):
    import trimesh

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    bp_body = build_cat_backpack_body()
    bp_divider = build_cat_backpack_divider()
    bp_lid = build_cat_backpack_lid()
    bp_clip = build_cat_backpack_top_clip()
    hw_items = build_hardware_placeholders()

    # Load existing Luna-C6 v3 cat enclosure parts (read-only!)
    cat_body = import_step(str(OUT_DIR / "cat_body_front.step"))
    cat_cover = import_step(str(OUT_DIR / "cat_back_cover.step"))
    cat_ear = import_step(str(OUT_DIR / "cat_ear_button.step"))

    if export_files:
        export_step(bp_body, str(OUT_DIR / "cat_backpack_body.step"))
        export_step(bp_divider, str(OUT_DIR / "cat_backpack_divider.step"))
        export_step(bp_lid, str(OUT_DIR / "cat_backpack_lid.step"))
        export_step(bp_clip, str(OUT_DIR / "cat_backpack_top_clip.step"))

        stl_specs = [
            ("cat_backpack_body.stl", orient_for_print(bp_body, "body_upright"), 0.01, 0.10),
            ("cat_backpack_divider.stl", orient_for_print(bp_divider, "divider_flat"), 0.01, 0.10),
            ("cat_backpack_lid.stl", orient_for_print(bp_lid, "lid_flat"), 0.01, 0.10),
            ("cat_backpack_top_clip.stl", orient_for_print(bp_clip, "clip_flat"), 0.01, 0.10),
        ]
        for fname, part_obj, tol, ang_tol in stl_specs:
            p_stl = OUT_DIR / fname
            export_stl(part_obj, str(p_stl), tolerance=tol, angular_tolerance=ang_tol)
            mesh = trimesh.load(str(p_stl), force="mesh")
            if not mesh.is_watertight:
                mesh.update_faces(mesh.nondegenerate_faces())
                mesh.merge_vertices()
                mesh.export(str(p_stl))
            print(
                f"STL[{fname}] watertight={mesh.is_watertight} "
                f"solids={len(list(part_obj.solids()))} triangles={len(mesh.faces)} "
                f"z_min={float(mesh.bounds[0][2]):.4f}"
            )

    # Full interference checks
    checks = [
        ("bp_body vs cat_body_front", bp_body, cat_body),
        ("bp_body vs cat_back_cover", bp_body, cat_cover),
        ("bp_body vs cat_ear_button", bp_body, cat_ear),
        ("bp_clip vs cat_body_front", bp_clip, cat_body),
        ("bp_clip vs cat_ear_rest", bp_clip, cat_ear),
        ("bp_clip vs cat_ear_pressed", bp_clip, Pos(0, 0, -EAR_MAX_TRAVEL_MM) * cat_ear),
        ("bp_lid vs cat_body_front", bp_lid, cat_body),
        ("bp_lid vs bp_body", bp_lid, bp_body),
        ("bp_divider vs bp_body", bp_divider, bp_body),
        ("bp_divider vs bp_lid", bp_divider, bp_lid),
    ]
    for label, a, b in checks:
        print(f"Overlap[{label}] = {_overlap_vol(a, b):.6f} mm3")

    for hw_name, hw_part, _ in hw_items:
        for bp_name, bp_part in [
            ("bp_body", bp_body),
            ("bp_divider", bp_divider),
            ("bp_lid", bp_lid),
            ("bp_clip", bp_clip),
        ]:
            ov = _overlap_vol(bp_part, hw_part)
            print(f"Overlap[{bp_name} vs {hw_name}] = {ov:.6f} mm3")

    # Colored assembly compound (backpack + electronics + cat)
    cat_body.label = "cat_body_front"
    cat_body.color = Color(0.84, 0.80, 0.88)
    cat_cover.label = "cat_back_cover"
    cat_cover.color = Color(0.78, 0.74, 0.83)
    cat_ear.label = "cat_ear_button"
    cat_ear.color = Color(0.75, 0.65, 0.86)

    bp_body.label = "cat_backpack_body"
    bp_body.color = Color(0.68, 0.82, 0.78)
    bp_divider.label = "cat_backpack_divider"
    bp_divider.color = Color(0.86, 0.88, 0.84)
    bp_lid.label = "cat_backpack_lid"
    bp_lid.color = Color(0.62, 0.76, 0.72)
    bp_clip.label = "cat_backpack_top_clip"
    bp_clip.color = Color(0.55, 0.70, 0.66)

    children = [cat_body, cat_cover, cat_ear, bp_body, bp_divider, bp_lid, bp_clip]
    for hw_name, hw_part, hw_col in hw_items:
        hw_part.label = hw_name
        hw_part.color = hw_col
        children.append(hw_part)

    assembly = Compound(label="luna_c6_cat_with_backpack_assembly", children=children)
    if export_files:
        export_step(assembly, str(OUT_DIR / "cat_with_backpack_assembly.step"))

    print("Backpack Body bbox:", bp_body.bounding_box())
    print("Backpack Divider bbox:", bp_divider.bounding_box())
    print("Backpack Lid bbox:", bp_lid.bounding_box())
    print("Backpack Top Clip bbox:", bp_clip.bounding_box())
    return assembly, bp_body, bp_divider, bp_lid, bp_clip


if __name__ == "__main__":
    build_all(export_files=True)
