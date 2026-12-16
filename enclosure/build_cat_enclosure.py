"""Parametric single-color FDM Cat Enclosure ("Luna-C6 v2") for Waveshare ESP32-C6-LCD-1.47.

Compact USB-cable-only edition (~54 mm wide body, ~23 mm deep head, ~68 mm tall):
  - Sculpted cat nose, ":3" smile mouth, and 3 chamfered whiskers per cheek.
  - Prominent seated front paws with 3 divided toes per paw.
  - Natural tapering single-side S-curve tail anchored at center lower back.
  - Pushing the left cat ear mechanically actuates the onboard BOOT button (GPIO9).

Board-to-World orientation:
  X_pcb -> -Z_world  (puts -X_pcb = BOOT switch on TOP edge under left ear)
  Y_pcb -> +X_world  (puts -Y_pcb = USB-C on -X left side, +Y_pcb = C3 antenna on +X right side)
  Z_pcb -> -Y_world  (puts +Z_pcb = LCD glass facing -Y front)
  Firmware display setting: provision rotation=1 or rotation=3 on arrival.
"""

from pathlib import Path
import math
from build123d import (
    Axis,
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    Circle,
    Color,
    Compound,
    Cylinder,
    Ellipse,
    Locations,
    Mode,
    Plane,
    Polygon,
    Pos,
    Rectangle,
    RectangleRounded,
    Rot,
    SlotOverall,
    Sphere,
    Spline,
    export_step,
    export_stl,
    extrude,
    fillet,
    import_step,
    loft,
    sweep,
)

# ==============================================================================
# 1. PARAMETRIC DIMENSIONS & BOARD DATUMS (mm, verified from Waveshare STEP/PDF)
# ==============================================================================

BASE_DIR = Path(__file__).resolve().parent
REF_STEP_PATH = BASE_DIR / "reference" / "3d_drawing" / "ESP32-C6-LCD-1.47.stp"
OUT_DIR = BASE_DIR / "out"

# FDM printing & tolerance knobs (AnkerMake M5, 0.4 mm nozzle, PLA)
PCB_RADIAL_CLEAR_MM = 0.35       # Clearance around FR4 PCB edges
EAR_GAP_MM = 0.40                # Radial gap around moving ear base in socket
CHIMNEY_CLEAR_MM = 0.35          # Sliding clearance for ear plunger stem inside chimney

# Waveshare ESP32-C6-LCD-1.47 exact STEP coordinates (board local frame)
PCB_X_HALF = 10.169              # Total PCB short half-width (20.338 mm)
PCB_Y_MIN = -19.194              # USB-C end of FR4
PCB_Y_MAX = 17.194               # Antenna end of FR4
PCB_Z_BACK = -3.650              # Back face of FR4
PCB_Z_FRONT = -2.850             # Front face of FR4 (under LCD)

LCD_X_HALF = 9.695               # LCD outer module half-width (19.390 mm)
LCD_Y_MIN = -19.825              # Includes bottom FPC fold
LCD_Y_MAX = 17.175
LCD_Z_FRONT = 1.450              # Front glass surface

LCD_AA_W = 32.350                # Active Display Area length (along Y_pcb -> X_world)
LCD_AA_H = 17.390                # Active Display Area height (along X_pcb -> Z_world)
LCD_AA_CORNER_R = 2.40           # Corner radius for active visor opening

USBC_Y_MIN = -20.407             # Protrudes 1.21 mm past PCB edge
USBC_Y_MAX = -12.868
USBC_X_HALF = 4.808              # 9.616 mm width (along Z_world)
USBC_Z_BACK = -6.904             # Furthest rear point on board
USBC_Z_FRONT = -2.739

BOOT_Y_CENTER = -12.149          # Along Y_pcb -> X_world = -12.149 mm (left ear!)
BOOT_X_TIP = -11.360             # Plunger tip extends 1.19 mm past -10.169 PCB edge
BOOT_Z_CENTER = -4.550

RST_Y_CENTER = -12.149           # Symmetric on +X_pcb -> bottom edge (-Z_world)
RST_X_TIP = 11.360
RST_Z_CENTER = -4.550

# 4 x SMTSO-M2-2_5ET rear standoffs (safe rigid clamping targets, z_pcb = -6.150)
STANDOFF_Z_BACK = -6.150
STANDOFF_DIA = 3.50
STANDOFF_COORDS_PCB = [
    (-8.160, -16.785),
    (8.160, -16.785),
    (-6.640, 15.215),
    (6.640, 15.215),
]

# Compact world placement of board datum (no battery compartment!)
EYE_Z = 31.00                    # Height of eye center above desk (Z = 0; 8.5 mm shorter!)
HEAD_FRONT_Y = -14.00            # Flat front face/visor plane
FRONT_GLASS_Y = -11.40           # Front surface of LCD glass (2.60 mm bezel depth)
EYE_Y = FRONT_GLASS_Y + LCD_Z_FRONT  # -9.95 mm (world Y of board local z_pcb=0)

# Derived world coordinates for key board features
PCB_W_X_MIN = PCB_Y_MIN                     # -19.194
PCB_W_X_MAX = PCB_Y_MAX                     # +17.194
PCB_W_Z_MIN = EYE_Z - PCB_X_HALF            # 29.331
PCB_W_Z_MAX = EYE_Z + PCB_X_HALF            # 49.669
PCB_FRONT_Y = EYE_Y - PCB_Z_FRONT           # -7.100
PCB_BACK_Y = EYE_Y - PCB_Z_BACK             # -6.300
STANDOFF_BACK_Y = EYE_Y - STANDOFF_Z_BACK   # -3.800
USBC_BACK_Y = EYE_Y - USBC_Z_BACK           # -3.046

BOOT_W_X = BOOT_Y_CENTER                    # -12.149
BOOT_W_Y = EYE_Y - BOOT_Z_CENTER            # -5.400
BOOT_W_Z_TIP = EYE_Z - BOOT_X_TIP           # 50.860

RST_W_X = RST_Y_CENTER                      # -12.149
RST_W_Y = EYE_Y - RST_Z_CENTER              # -5.400
RST_W_Z_TIP = EYE_Z - RST_X_TIP             # 28.140

# Ear-Push BOOT Button kinematics (must NEVER pre-load BOOT at rest!)
BOOT_REST_GAP_MM = 0.25          # Air gap above uncompressed BOOT tip at rest
BOOT_ACTUATION_STROKE_MM = 0.50  # Tactile switch travel past contact
EAR_MAX_TRAVEL_MM = BOOT_REST_GAP_MM + BOOT_ACTUATION_STROKE_MM  # 0.75 mm hard stop

# Compact enclosure proportions ("Luna-C6 v3" shorter seated cat, ~59.6 mm tall)
HEAD_W = 54.0                    # Head width (X = -27.0 .. +27.0)
HEAD_D = 23.0                    # Head depth (Y = -14.0 .. +9.0)
HEAD_CY = -2.50
HEAD_H = 35.0                    # Z = 14.0 .. 49.0 (4.00 mm solid roof above EAR_FLANGE_CEIL_Z = 45.00)
HEAD_CZ = 31.50
HEAD_FILLET_R = 6.0

TORSO_W = 47.0                   # Seated body width (X = -23.5 .. +23.5)
TORSO_D = 24.0                   # Seated body depth (Y = -14.0 .. +10.0)
TORSO_CY = -2.00

EAR_X = abs(BOOT_W_X)            # 12.149 mm (symmetric left & right ear X!)
EAR_CY = -3.10                   # Centered on flat head crown; Y = -7.00 .. +0.80 covers BOOT (-6.70 .. -4.50) & clears lip (+1.00)
EAR_WIDTH_X = 12.0               # Smooth rounded cat ear base width
EAR_DEPTH_Y = 7.8                # Smooth rounded cat ear base depth
EAR_FLANGE_CEIL_Z = EYE_Z + 14.00  # 45.00 mm (underside of 4.00 mm roof Z = 45.00 .. 49.00)
EAR_COLLAR_H = 4.20              # Straight vertical elliptical guide collar (Z = 45.00 .. 49.20)
EAR_CONE_H = 10.35               # Tapering cat ear cone above collar (tip at Z = 59.55 mm)
EAR_FLANGE_W = 14.50             # Captive flange X width (X = -19.40 .. -4.90 -> 0.85 mm solid catch/side, clears inner_x_min -19.60!)
EAR_FLANGE_D = 7.80              # Captive flange Y depth (Y = -7.00 .. +0.80 -> clears cover lip at Y = +1.00!)

# Flush glue-on rear hatch (sits flush with HEAD_BACK_Y = +9.00 mm; no screws!)
HATCH_SPLIT_Y = 5.80             # Cover plate (3.20 mm thick) spans Y = +5.80 .. +9.00 mm -> DEAD FLUSH!
HATCH_CX = -0.15                 # Opening spans X = -20.80 .. +20.50; cover plate spans -20.50 .. +20.20
HATCH_W = 41.30
HATCH_H = 24.80                  # Opening Z = 18.70 .. 43.50; cover plate Z = 19.00 .. 43.20 (flush inside head back flat!)
HATCH_CZ = 31.10

# Hama 90-deg USB-C Male-to-Female adapter recess (backward exit toward +Y along -X cheek)
USBC_ADAPTER_H_Z = 14.80         # Fits 12.7 mm tall adapter housing with 1.05 mm margin top & bottom
USBC_ADAPTER_INNER_X = -20.80    # Coplanar with hatch left edge (-20.80) -> 0.39 mm outside USB-C (-20.41), 1.20 mm cavity wall
USBC_ADAPTER_FRONT_Y = -12.00    # 6.87 mm forward of plug center (-5.13) -> 1.37 mm spare past 4.3 mm forward adapter nose!


# ==============================================================================
# 2. GEOMETRY HELPERS
# ==============================================================================

def pcb_to_world(px: float, py: float, pz: float) -> tuple[float, float, float]:
    """Convert Waveshare STEP local coordinates to world coordinates."""
    return (py, EYE_Y - pz, EYE_Z - px)


def transform_pcb_shape(shape):
    """Orient imported Waveshare STEP from local frame to assembled world frame."""
    return Pos(0, EYE_Y, EYE_Z) * Rot(90, 0, 0) * Rot(0, 0, -90) * shape


def make_ear_outer_solid(cx: float, cy: float, base_z: float,
                         width_x: float, depth_y: float,
                         collar_h: float, cone_h: float) -> object:
    """Create a 100% solid, closed, smooth rounded cat ear with a straight vertical guide collar."""
    sx = -1.0 if cx < 0 else 1.0
    top_collar_z = base_z + collar_h
    with BuildPart() as ep:
        with BuildSketch(Plane.XY.offset(base_z)):
            Ellipse(width_x / 2.0, depth_y / 2.0)
        with BuildSketch(Plane.XY.offset(top_collar_z)):
            Ellipse(width_x / 2.0, depth_y / 2.0)
        with BuildSketch(Plane.XY.offset(top_collar_z + cone_h * 0.55)):
            with Locations((sx * 0.7, 0.25)):
                Ellipse(width_x * 0.31, depth_y * 0.34)
        with BuildSketch(Plane.XY.offset(top_collar_z + cone_h)):
            with Locations((sx * 1.2, 0.50)):
                Ellipse(width_x * 0.14, depth_y * 0.16)
        loft(ruled=True)
        # Subtle shallow front inner ear conch facing -Y (kept shallow so wall thickness >= 1.5 mm everywhere!)
        with BuildPart(mode=Mode.SUBTRACT):
            with Locations(Pos(0, -depth_y * 0.48, top_collar_z + cone_h * 0.34) * Rot(-14, 0, 0)):
                Cylinder(radius=width_x * 0.15, height=depth_y * 0.18)
    return Pos(cx, cy, 0) * ep.part


def build_cat_face_details(head_shell) -> object:
    """Build raised, chamfered single-color FDM cat face details on the front muzzle/cheeks:
    - Rounded triangular button nose
    - Cute ':3' w-smile mouth
    - 3 fanned whiskers per cheek (conformal to the rounded cheek surface)
    """
    with BuildPart() as details:
        # 1. Button nose centered below eye visor at EYE_Z - 13.6 mm (protrudes 1.1 mm forward)
        p_nose_back = Plane(origin=(0, HEAD_FRONT_Y + 0.5, EYE_Z - 13.60), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
        p_nose_front = Plane(origin=(0, HEAD_FRONT_Y - 1.1, EYE_Z - 13.30), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
        with BuildSketch(p_nose_back):
            Polygon([(-2.3, 1.3), (2.3, 1.3), (0.0, -1.6)])
        with BuildSketch(p_nose_front):
            Polygon([(-1.4, 0.7), (1.4, 0.7), (0.0, -0.9)])
        loft()

        # 2. Cute ":3" curved smile ridges below nose (two overlapping U-arcs + short stem)
        for sx in (-1, 1):
            for i in range(9):
                t = i / 8.0
                ang = math.radians(-165 + t * 150)  # Bottom half arc
                mx = sx * 1.75 + 1.75 * math.cos(ang)
                mz = (EYE_Z - 15.85) + 1.15 * math.sin(ang)
                with Locations(Pos(mx, HEAD_FRONT_Y - 0.35, mz) * Rot(90, 0, 0)):
                    Cylinder(radius=0.52, height=1.2)
        # Vertical philtrum line connecting nose to smile center
        with Locations(Pos(0, HEAD_FRONT_Y - 0.35, EYE_Z - 15.10)):
            Box(0.95, 1.1, 1.7)

    # 3. Cheek whiskers (3 fanned bevelled bars per side, clipped conformal to +0.85 mm head shell)
    with BuildPart() as raw_whiskers:
        whisker_specs = [
            (EYE_Z - 2.70, 9.0),
            (EYE_Z - 5.40, 0.0),
            (EYE_Z - 8.10, -9.0),
        ]
        for sx in (-1, 1):
            for wz, ang_deg in whisker_specs:
                ang = sx * ang_deg
                p_wh = Plane(
                    origin=(sx * 21.8, HEAD_FRONT_Y - 0.8, wz),
                    x_dir=(math.cos(math.radians(ang)), 0, math.sin(math.radians(ang))),
                    z_dir=(0, -1, 0),
                )
                with BuildSketch(p_wh):
                    SlotOverall(5.2, 1.15)
                extrude(amount=-5.5)  # Extrude backward into cheek so conformal boolean catches full bar

    # Intersect whiskers with a 0.85 mm forward-shifted head shell so relief is uniformly 0.85 mm proud!
    whisker_envelope = Pos(0, -0.85, 0) * head_shell
    conformal_whiskers = raw_whiskers.part & whisker_envelope

    return details.part + conformal_whiskers


def build_cat_body_front() -> object:
    """Build the compact monolithic front/body shell with face details, 3-toe paws,
    natural single-side S-curve tail, visor bezel, PCB cradle, USB-C pill port, and ear chimney."""
    # 1. Smooth organic seated torso (shortened for compact glue-on proportions)
    with BuildPart() as torso_bp:
        with Locations(Pos(0, TORSO_CY, 7.5)):
            Box(TORSO_W, TORSO_D, 19.0)
        fillet(torso_bp.edges(), radius=5.5)

    # 2. Smooth organic rounded cat head
    with BuildPart() as head_bp:
        with Locations(Pos(0, HEAD_CY, HEAD_CZ)):
            Box(HEAD_W, HEAD_D, HEAD_H)
        fillet(head_bp.edges(), radius=HEAD_FILLET_R)

    # 2b. Smooth neck/muzzle collar keeping front face flush at HEAD_FRONT_Y (-14.0)
    with BuildPart() as neck_bp:
        with BuildSketch(Plane.XY.offset(11.5)):
            with Locations((0, TORSO_CY)):
                RectangleRounded(TORSO_W - 2.0, TORSO_D - 1.5, 5.5)
        with BuildSketch(Plane.XY.offset(20.0)):
            with Locations((0, HEAD_CY)):
                RectangleRounded(HEAD_W - 2.0, HEAD_D, 6.0)
        loft(ruled=True)

    # 3. Prominent seated front paws with 3 divided toes per paw!
    paws = []
    for sx in (-1, 1):
        with BuildPart() as paw_bp:
            with Locations(Pos(0, 0, 3.3)):
                Box(12.6, 12.6, 9.6)
            fillet(paw_bp.edges().filter_by(Axis.Z), radius=4.2)
            fillet(paw_bp.faces().sort_by(Axis.Z)[-1].edges(), radius=3.4)
            # Two gentle shallow vertical toe indentations ("Einbuchtungen") on the front of each paw
            with BuildPart(mode=Mode.SUBTRACT):
                for tx in (-2.15, 2.15):
                    with Locations(Pos(tx, -6.35, 4.5)):
                        Cylinder(radius=0.90, height=10.5)
        paws.append(Pos(sx * 11.5, -13.0, 0.0) * paw_bp.part)

    # 4. Natural cat-like tapering S-curve tail anchored at center lower back (X = 0, Y = +8.5)
    # Sweeps gracefully out around the right hip (+X) and curls forward beside the right paw
    tail_pts = [
        (0.0, 6.5, 4.3),
        (7.5, 11.5, 4.3),
        (17.5, 11.5, 4.1),
        (25.0, 5.0, 3.9),
        (26.5, -4.0, 3.7),
        (23.0, -11.5, 3.5),
    ]
    with BuildPart() as tail_bp:
        with BuildLine() as tail_path:
            Spline(*tail_pts)
        w = tail_path.wire()
        radii = [4.5, 4.2, 3.9, 3.6]
        fracs = [0.0, 0.33, 0.67, 1.0]
        for f, r in zip(fracs, radii):
            pt = w.position_at(f)
            tan = w.tangent_at(f)
            with BuildSketch(Plane(origin=pt, z_dir=tan)):
                Circle(r)
        loft(ruled=False)
        # Smooth rounded tail tip
        with Locations(Pos(w.position_at(1.0)) * Rot(37, 53, 0)):
            Sphere(3.55)

    right_ear = make_ear_outer_solid(
        cx=+EAR_X,
        cy=EAR_CY,
        base_z=EAR_FLANGE_CEIL_Z,
        width_x=EAR_WIDTH_X,
        depth_y=EAR_DEPTH_Y,
        collar_h=EAR_COLLAR_H,
        cone_h=EAR_CONE_H,
    )

    face_details = build_cat_face_details(head_bp.part)

    solid = torso_bp.part + neck_bp.part + head_bp.part + right_ear + tail_bp.part + face_details
    for pw in paws:
        solid = solid + pw

    with BuildPart() as cutters:
        # Flatten bottom cleanly at Z = 0
        with Locations(Pos(0, 0, -10.0)):
            Box(120.0, 120.0, 20.0)

        # Recessed LCD Eye Visor Window (45 deg flared bezel, zero active pixel clipping)
        visor_w = LCD_AA_W + 0.80  # 33.15 mm
        visor_h = LCD_AA_H + 0.80  # 18.19 mm
        p_outer = Plane(origin=(0, HEAD_FRONT_Y - 0.2, EYE_Z), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
        p_inner = Plane(origin=(0, FRONT_GLASS_Y + 0.10, EYE_Z), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
        with BuildSketch(p_outer):
            RectangleRounded(visor_w + 3.8, visor_h + 3.8, LCD_AA_CORNER_R + 1.5)
        with BuildSketch(p_inner):
            RectangleRounded(visor_w, visor_h, LCD_AA_CORNER_R)
        loft()

        # LCD module pocket stops EXACTLY at Y = FRONT_GLASS_Y (-11.40 mm) so board Y-stack is exact (7.60 mm)
        lcd_pocket_w = (LCD_Y_MAX - LCD_Y_MIN) + 2 * 0.45   # 37.90 mm
        lcd_pocket_h = (2 * LCD_X_HALF) + 2 * 0.45          # 20.29 mm
        lcd_pocket_cx = (LCD_Y_MIN + LCD_Y_MAX) / 2.0       # -1.325 mm
        lcd_y0 = FRONT_GLASS_Y                              # -11.400 mm exact!
        lcd_y1 = PCB_FRONT_Y + 0.20                         # -6.900 mm (overlaps PCB pocket cleanly)
        with Locations(Pos(lcd_pocket_cx, (lcd_y0 + lcd_y1) / 2.0, EYE_Z)):
            Box(lcd_pocket_w, lcd_y1 - lcd_y0, lcd_pocket_h)

        # PCB perimeter pocket (locates FR4 on -X, +X, +Z, -Z; LCD FPC cleared by lcd_pocket at Y = -11.40..-6.90)
        pcb_x_min = PCB_W_X_MIN - PCB_RADIAL_CLEAR_MM                         # -19.544 mm
        pcb_x_max = PCB_W_X_MAX + PCB_RADIAL_CLEAR_MM                         # +17.544 mm
        pcb_pocket_w = pcb_x_max - pcb_x_min
        pcb_pocket_h = (PCB_W_Z_MAX - PCB_W_Z_MIN) + 2 * PCB_RADIAL_CLEAR_MM  # 21.04 mm
        pcb_pocket_cx = (pcb_x_min + pcb_x_max) / 2.0
        with Locations(Pos(pcb_pocket_cx, (PCB_FRONT_Y + HATCH_SPLIT_Y) / 2.0, EYE_Z)):
            Box(pcb_pocket_w, HATCH_SPLIT_Y - PCB_FRONT_Y + 0.5, pcb_pocket_h)

        # Captive ear flange pocket under head roof (stops at Y = +0.95 so rear lip shelf at Y >= +1.00 stays intact!)
        flange_bot_z = EYE_Z + PCB_X_HALF - 0.5  # 49.17 mm
        flange_top_z = EAR_FLANGE_CEIL_Z         # 53.50 mm
        flange_pocket_w = EAR_FLANGE_W + 0.80    # 16.80 mm (X = -20.55 .. -3.75 -> 0.40 mm clearance per side)
        flange_pocket_y0 = EAR_CY - EAR_FLANGE_D / 2.0 - 0.40  # -7.40 mm
        flange_pocket_y1 = 0.95                                # stops before cover lip at +1.00 mm
        with Locations(Pos(
            -EAR_X,
            (flange_pocket_y0 + flange_pocket_y1) / 2.0,
            (flange_bot_z + flange_top_z) / 2.0,
        )):
            Box(flange_pocket_w, flange_pocket_y1 - flange_pocket_y0, flange_top_z - flange_bot_z)
        # Rearward BOOT extraction channel (reaches cleanly to HATCH_SPLIT_Y = 5.80!)
        boot_ch_y0 = -4.50
        boot_ch_y1 = HATCH_SPLIT_Y
        with Locations(Pos(BOOT_W_X, (boot_ch_y0 + boot_ch_y1) / 2.0, EYE_Z + 10.15)):
            Box(6.8, boot_ch_y1 - boot_ch_y0, 2.7)
        # RST bottom switch pocket
        with Locations(Pos(RST_W_X, RST_W_Y, EYE_Z - 10.80)):
            Box(6.8, 4.8, 2.6)

        # Rear service opening & stepped hatch registration shelf (no screws -> sleeker width & height!)
        p_hatch = Plane(origin=(HATCH_CX, HATCH_SPLIT_Y, HATCH_CZ), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_hatch):
            RectangleRounded(HATCH_W, HATCH_H, 4.5)
        extrude(amount=14.0)

        # Inner cavity centered at -0.50 so USB-C channel (-20.80) retains a solid 1.20 mm inner wall!
        inner_w = 38.20           # X = -19.60 .. +18.60
        inner_h = 22.40
        inner_cz = 30.95          # Z = 19.75 .. 42.15 (leaves 2.85 mm roof + shelf intact)
        p_inner = Plane(origin=(-0.50, PCB_BACK_Y - 0.10, inner_cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_inner):
            RectangleRounded(inner_w, inner_h, 2.5)
        extrude(amount=HATCH_SPLIT_Y - (PCB_BACK_Y - 0.10) + 0.5)

        # Clean elliptical left ear guide bore straight through the 4.00 mm roof (Z = 45.00 .. 49.00)
        with BuildSketch(Plane.XY.offset(EAR_FLANGE_CEIL_Z - 0.10)):
            with Locations((-EAR_X, EAR_CY)):
                Ellipse(EAR_WIDTH_X / 2.0 + EAR_GAP_MM, EAR_DEPTH_Y / 2.0 + EAR_GAP_MM)
        extrude(amount=8.5)

        # USB-C Cheek Port (-X side): generous 14.0 x 8.8 mm inner plug slot + 90-deg adapter channel
        usbc_cy = (EYE_Y - USBC_Z_BACK + EYE_Y - USBC_Z_FRONT) / 2.0  # -5.129 mm
        usbc_cz = EYE_Z
        p_usbc = Plane(origin=(-18.5, usbc_cy, usbc_cz), x_dir=(0, 1, 0), z_dir=(-1, 0, 0))
        with BuildSketch(p_usbc):
            with Locations(Rot(0, 0, 90)):
                SlotOverall(14.0, 8.8)
        extrude(amount=14.0)

        p_adap = Plane(
            origin=(USBC_ADAPTER_INNER_X, (USBC_ADAPTER_FRONT_Y + 12.0) / 2.0, usbc_cz),
            x_dir=(0, 1, 0),
            z_dir=(-1, 0, 0),
        )
        with BuildSketch(p_adap):
            RectangleRounded(12.0 - USBC_ADAPTER_FRONT_Y, USBC_ADAPTER_H_Z, 2.5)
        extrude(amount=11.0)

        # RESET Pinhole Access from Bottom Base (Z = 0 straight up to RST switch at Z = 19.64)
        with Locations(Pos(RST_W_X, RST_W_Y, 4.0)):
            Cylinder(radius=3.5, height=8.5)
        with Locations(Pos(RST_W_X, RST_W_Y, 13.0)):
            Cylinder(radius=1.30, height=14.0)

    solid = solid - cutters.part
    return solid


def build_cat_ear_button() -> object:
    """Build the inside-inserted captive Left Cat Ear button:
    - 100% solid, closed, smooth rounded cat ear matching the right ear.
    - 4.20 mm vertical elliptical guide collar (zero twist, smooth piston travel).
    - 2.39 mm thick flat captive base flange (Z = 51.11 .. 53.50) trapped under the 4.00 mm head roof;
      its dead-flat bottom face sits 0.25 mm directly above the BOOT switch and prints upright with zero supports!"""
    flange_bot_z = BOOT_W_Z_TIP + BOOT_REST_GAP_MM  # 51.11 mm (0.25 mm rest gap above BOOT at 50.86 mm)
    flange_top_z = EAR_FLANGE_CEIL_Z                # 53.50 mm (2.39 mm thick solid flange!)

    ear_outer = make_ear_outer_solid(
        cx=-EAR_X,
        cy=EAR_CY,
        base_z=flange_top_z - 0.20,
        width_x=EAR_WIDTH_X,
        depth_y=EAR_DEPTH_Y,
        collar_h=EAR_COLLAR_H + 0.20,
        cone_h=EAR_CONE_H,
    )

    with BuildPart() as flange_bp:
        with BuildSketch(Plane.XY.offset(flange_bot_z)):
            with Locations((-EAR_X, EAR_CY)):
                RectangleRounded(EAR_FLANGE_W, EAR_FLANGE_D, 2.5)
        extrude(amount=flange_top_z - flange_bot_z)

    return ear_outer + flange_bp.part


def build_cat_back_cover() -> object:
    """Build the compact glue-on rear service backplate with registration lip,
    4 x M2-standoff PCB hold-down posts (touching only brass standoffs!), and cooling slots."""
    cover_gap = 0.30
    lip_inset = 0.35
    with BuildPart() as cover_clean:
        # Main glue-on backplate (Y = HATCH_SPLIT_Y .. HATCH_SPLIT_Y + 3.20)
        p_plate = Plane(origin=(HATCH_CX, HATCH_SPLIT_Y, HATCH_CZ), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_plate):
            RectangleRounded(HATCH_W - 2 * cover_gap, HATCH_H - 2 * cover_gap, 4.2)
        extrude(amount=3.20)

        # Inner stepped registration lip (Y = HATCH_SPLIT_Y - 2.00 .. HATCH_SPLIT_Y)
        lip_bot_z = EYE_Z - 10.85   # 20.15 mm (0.59 mm below lower standoff collar 20.74 mm)
        lip_top_z = EYE_Z + 10.85   # 41.85 mm (0.59 mm above upper standoff collar 41.26 mm)
        p_lip = Plane(origin=(-0.50, HATCH_SPLIT_Y - 2.00, (lip_bot_z + lip_top_z) / 2.0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_lip):
            RectangleRounded(38.20 - 2 * lip_inset, lip_top_z - lip_bot_z, 2.0)
        extrude(amount=2.10)

        # 4 x short sturdy PCB Standoff Hold-Down Posts reaching forward to STANDOFF_BACK_Y + 0.05 (-3.75 mm)
        post_tip_y = STANDOFF_BACK_Y + 0.05
        post_base_y = HATCH_SPLIT_Y - 1.8
        post_len = post_base_y - post_tip_y
        for sx_pcb, sy_pcb in STANDOFF_COORDS_PCB:
            wx, _, wz = pcb_to_world(sx_pcb, sy_pcb, STANDOFF_Z_BACK)
            with Locations(Pos(wx, (post_tip_y + post_base_y) / 2.0, wz) * Rot(90, 0, 0)):
                Cylinder(radius=1.70, height=post_len)
            with Locations(Pos(wx, HATCH_SPLIT_Y - 2.2, wz) * Rot(90, 0, 0)):
                Cylinder(radius=2.10, height=2.00)

        # Subtle rear pill ventilation slots behind ESP32-C6 SoC
        with BuildPart(mode=Mode.SUBTRACT):
            for sz in (EYE_Z - 4.0, EYE_Z - 0.5, EYE_Z + 3.0):
                p_vent = Plane(origin=(5.5, HATCH_SPLIT_Y - 2.5, sz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
                with BuildSketch(p_vent):
                    SlotOverall(9.5, 1.80)
                extrude(amount=8.0)

    return cover_clean.part


def build_fit_test_coupon(body):
    """Build a compact (~15 min print) fit-test coupon by directly slicing the exact
    head/PCB/ear/USB-C/BOOT/RST region of cat_body_front so orientation and every pocket
    are 100% identical to the final enclosure."""
    z_min_cut = EYE_Z - 14.50
    z_max_cut = EYE_Z + 18.50
    x_min_cut = -27.50
    x_max_cut = 20.00
    y_min_cut = -16.00
    y_max_cut = 3.00           # Keep quick-print coupon compact at 18 mm depth
    with BuildPart() as crop:
        with Locations(Pos(
            (x_min_cut + x_max_cut) / 2.0,
            (y_min_cut + y_max_cut) / 2.0,
            (z_min_cut + z_max_cut) / 2.0,
        )):
            Box(x_max_cut - x_min_cut, y_max_cut - y_min_cut, z_max_cut - z_min_cut)
    sliced = body & crop.part
    bb = sliced.bounding_box()
    return Pos(0, 0, -bb.min.Z) * sliced, bb.min.Z


def orient_for_print(part, mode: str):
    """Re-orient a part flat onto Z = 0 in its optimal support-minimized FDM orientation."""
    if mode == "upright":
        bb = part.bounding_box()
        return Pos(0, 0, -bb.min.Z) * part
    if mode == "ear_upright":
        bb = part.bounding_box()
        return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * part
    if mode == "cover_flat":
        p = Rot(-90, 0, 0) * part
        bb = p.bounding_box()
        return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * p
    return part


def build_lightweight_pcb_ref() -> object:
    """Build a lightweight single-solid B-Rep reference of the Waveshare ESP32-C6-LCD-1.47."""
    with BuildPart() as ref:
        pcb_cx = (PCB_W_X_MIN + PCB_W_X_MAX) / 2.0
        with Locations(Pos(pcb_cx, (PCB_FRONT_Y + PCB_BACK_Y) / 2.0, EYE_Z)):
            Box(PCB_W_X_MAX - PCB_W_X_MIN, PCB_BACK_Y - PCB_FRONT_Y, 2 * PCB_X_HALF)
        lcd_cx = (LCD_Y_MIN + LCD_Y_MAX) / 2.0
        lcd_y_back = EYE_Y + 2.80
        with Locations(Pos(lcd_cx, (FRONT_GLASS_Y + lcd_y_back) / 2.0, EYE_Z)):
            Box(LCD_Y_MAX - LCD_Y_MIN, lcd_y_back - FRONT_GLASS_Y, 2 * LCD_X_HALF)
        with Locations(Pos((USBC_Y_MIN + USBC_Y_MAX) / 2.0, (EYE_Y - USBC_Z_FRONT + USBC_BACK_Y) / 2.0, EYE_Z)):
            Box(USBC_Y_MAX - USBC_Y_MIN, USBC_BACK_Y - (EYE_Y - USBC_Z_FRONT), 2 * USBC_X_HALF)
        with Locations(Pos(BOOT_W_X, BOOT_W_Y, (EYE_Z + 7.710 + BOOT_W_Z_TIP) / 2.0)):
            Box(4.55, 2.20, BOOT_W_Z_TIP - (EYE_Z + 7.710))
        with Locations(Pos(RST_W_X, RST_W_Y, (RST_W_Z_TIP + EYE_Z - 7.710) / 2.0)):
            Box(4.55, 2.20, (EYE_Z - 7.710) - RST_W_Z_TIP)
        for sx_pcb, sy_pcb in STANDOFF_COORDS_PCB:
            wx, _, wz = pcb_to_world(sx_pcb, sy_pcb, STANDOFF_Z_BACK)
            with Locations(Pos(wx, (PCB_BACK_Y + STANDOFF_BACK_Y) / 2.0, wz) * Rot(90, 0, 0)):
                Cylinder(radius=STANDOFF_DIA / 2.0, height=STANDOFF_BACK_Y - PCB_BACK_Y)
        tf_y_min = EYE_Y + 3.60
        tf_y_max = EYE_Y + 6.25
        with Locations(Pos((-11.346 + -5.843) / 2.0, (tf_y_min + tf_y_max) / 2.0, EYE_Z + 0.338)):
            Box(5.503, tf_y_max - tf_y_min, 11.401)
        with Locations(Pos((14.735 + 16.875) / 2.0, EYE_Y + 4.15, EYE_Z + 0.168)):
            Box(2.14, 1.00, 7.337)
    return ref.part


def build_all(export_files: bool = True):
    import trimesh

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    body = build_cat_body_front()
    ear_btn = build_cat_ear_button()
    back_cover = build_cat_back_cover()
    coupon, coupon_z_shift = build_fit_test_coupon(body)
    pcb_ref = build_lightweight_pcb_ref()

    if export_files:
        export_step(body, str(OUT_DIR / "cat_body_front.step"))
        export_step(ear_btn, str(OUT_DIR / "cat_ear_button.step"))
        export_step(back_cover, str(OUT_DIR / "cat_back_cover.step"))

        stl_specs = [
            ("cat_body_front.stl", orient_for_print(body, "upright"), 0.01, 0.10),
            ("cat_ear_button.stl", orient_for_print(ear_btn, "ear_upright"), 0.01, 0.10),
            ("cat_back_cover.stl", orient_for_print(back_cover, "cover_flat"), 0.01, 0.10),
            ("fit_test_coupon.stl", coupon, 0.01, 0.10),
        ]
        for fname, part_obj, tol, ang_tol in stl_specs:
            p_stl = OUT_DIR / fname
            export_stl(part_obj, str(p_stl), tolerance=tol, angular_tolerance=ang_tol)
            mesh = trimesh.load(str(p_stl), force="mesh")
            if not mesh.is_watertight:
                mesh.update_faces(mesh.nondegenerate_faces())
                mesh.merge_vertices()
                mesh.export(str(p_stl))
            z_min = float(mesh.bounds[0][2])
            print(f"STL[{fname}] watertight={mesh.is_watertight} triangles={len(mesh.faces)} z_min={z_min:.4f}")

    # Direct OpenCASCADE overlap audit against the full 183-solid Waveshare STEP (bbox-prefiltered)
    pcb_raw = import_step(str(REF_STEP_PATH))
    pcb_world = transform_pcb_shape(pcb_raw)
    pcb_solids = list(pcb_world.solids())
    coupon_world = Pos(0, 0, coupon_z_shift) * coupon
    for pname, part_obj in [
        ("cat_body_front", body),
        ("cat_ear_button", ear_btn),
        ("cat_back_cover", back_cover),
        ("fit_test_coupon", coupon_world),
    ]:
        pbb = part_obj.bounding_box()
        ov_vol = 0.0
        for s in pcb_solids:
            sbb = s.bounding_box()
            if (pbb.min.X <= sbb.max.X and pbb.max.X >= sbb.min.X and
                pbb.min.Y <= sbb.max.Y and pbb.max.Y >= sbb.min.Y and
                pbb.min.Z <= sbb.max.Z and pbb.max.Z >= sbb.min.Z):
                inter = part_obj & s
                if inter:
                    ov_vol += sum(isolid.volume for isolid in inter.solids())
        print(f"Real-STEP overlap[{pname} vs {len(pcb_solids)}_solids] = {ov_vol:.6f} mm3")

    ear_pressed_cover_inter = (Pos(0, 0, -EAR_MAX_TRAVEL_MM) * ear_btn) & back_cover
    ear_pressed_cover_vol = sum(s.volume for s in ear_pressed_cover_inter.solids()) if ear_pressed_cover_inter else 0.0
    print(f"Ear-pressed vs Cover overlap = {ear_pressed_cover_vol:.6f} mm3")
    ear_pressed_body_inter = (Pos(0, 0, -EAR_MAX_TRAVEL_MM) * ear_btn) & body
    ear_pressed_body_vol = sum(s.volume for s in ear_pressed_body_inter.solids()) if ear_pressed_body_inter else 0.0
    print(f"Ear-pressed vs Body overlap = {ear_pressed_body_vol:.6f} mm3")
    print(f"fit_test_coupon solid count = {len(list(coupon.solids()))}, z_shift = {coupon_z_shift:.3f}")

    body.label = "cat_body_front"
    body.color = Color(0.84, 0.80, 0.88)
    ear_btn.label = "cat_ear_button"
    ear_btn.color = Color(0.75, 0.65, 0.86)
    back_cover.label = "cat_back_cover"
    back_cover.color = Color(0.78, 0.74, 0.83)
    pcb_ref.label = "waveshare_esp32_c6_lcd_147"
    pcb_ref.color = Color(0.18, 0.22, 0.26)

    assembly = Compound(
        label="luna_c6_cat_assembly",
        children=[body, ear_btn, back_cover, pcb_ref],
    )

    if export_files:
        export_step(assembly, str(OUT_DIR / "cat_enclosure_assembly.step"))

    return assembly, body, ear_btn, back_cover, pcb_ref, pcb_world, coupon


assembly, body, ear_btn, back_cover, pcb_ref, pcb_world, coupon = build_all(export_files=True)
print("BOOT world target:", (round(BOOT_W_X, 3), round(BOOT_W_Y, 3), round(BOOT_W_Z_TIP, 3)))
print("RST  world target:", (round(RST_W_X, 3), round(RST_W_Y, 3), round(RST_W_Z_TIP, 3)))
print("Ear plunger tip Z:", round(BOOT_W_Z_TIP + BOOT_REST_GAP_MM, 3), "max pressed Z:", round(BOOT_W_Z_TIP - BOOT_ACTUATION_STROKE_MM, 3))
print("Body bbox:", body.bounding_box())
print("Ear bbox:", ear_btn.bounding_box())
print("Cover bbox:", back_cover.bounding_box())
print("PCB bbox:", pcb_world.bounding_box())
result = assembly
