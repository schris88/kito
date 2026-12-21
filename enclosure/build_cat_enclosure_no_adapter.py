"""Parametric single-color FDM Cat Enclosure — USB-C direct (no 90° adapter).

Same Luna-C6 cat as build_cat_enclosure.py, but the left cheek is a compact vertical
pill slot for a straight USB-C cable (no Hama 90° adapter channel). The rear bay is
deepened for an internal 803040 LiPo plus charging electronics, with thick cheeks,
a snug battery pocket, a tapered flush backplate, a right-side charge USB-C slot,
an SS12D00G3 slide-switch pocket, a TP4056 charge-module cradle, an
Eltichorix boost-module cradle on the back cover, and a removable
left-cheek USB-C dust plug with a pull handle. Exports to
out_no_adapter/.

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
    chamfer,
    export_step,
    export_stl,
    extrude,
    fillet,
    import_step,
    loft,
    sweep,
    vertices,
)
from build123d import add

# ==============================================================================
# 1. PARAMETRIC DIMENSIONS & BOARD DATUMS (mm, verified from Waveshare STEP/PDF)
# ==============================================================================

BASE_DIR = Path(__file__).resolve().parent
REF_STEP_PATH = BASE_DIR / "reference" / "3d_drawing" / "ESP32-C6-LCD-1.47.stp"
OUT_DIR = BASE_DIR / "out_no_adapter"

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
EYE_Z = 39.50                    # Height of eye center above desk (Z = 0)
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

# Compact enclosure proportions ("Luna-C6 v2" seated cat).
# Outer X/Z stay unchanged; only +Y depth grows for the internal battery bay.
WALL_MM = 2.20                   # Minimum torso wall; cheeks stay thicker than this
COVER_THICKNESS = 1.90           # Thin glued backplate (was 3.20 mm)
COVER_LIP_DEPTH = 1.40           # Thin perimeter registration flange
COVER_LIP_WALL = 1.60            # Radial width of the hollow registration ring
USABLE_REAR_DEPTH = 16.50        # Free depth behind USBC_BACK_Y with cover closed
RABBET_CLEAR_MM = 0.28           # Perimeter clearance between backplate and rear rabbet

HEAD_W = 54.0                    # Head width (X = -27.0 .. +27.0) — unchanged
HEAD_BACK_Y = USBC_BACK_Y + USABLE_REAR_DEPTH + COVER_THICKNESS  # 15.354 mm
HEAD_D = HEAD_BACK_Y - HEAD_FRONT_Y                             # 29.354 mm
HEAD_CY = (HEAD_FRONT_Y + HEAD_BACK_Y) / 2.0                    # 0.677 mm
HEAD_H = 36.0                    # Z = 21.5 .. 57.5 — unchanged
HEAD_CZ = 39.50
HEAD_FILLET_R = 4.0              # Rear face stays wide enough for a flush 46.3 mm plate

TORSO_W = 47.0                   # Seated body width (X = -23.5 .. +23.5) — unchanged
TORSO_FRONT_Y = -14.00
TORSO_BACK_Y = HEAD_BACK_Y       # Rear planes coplanar so the backplate sits flush
TORSO_D = TORSO_BACK_Y - TORSO_FRONT_Y                          # 29.354 mm
TORSO_CY = (TORSO_FRONT_Y + TORSO_BACK_Y) / 2.0                 # 0.677 mm
TORSO_FILLET_R = 4.5             # Lower rear stays wide enough for the tapered plate

EAR_X = abs(BOOT_W_X)            # 12.149 mm (symmetric left & right ear X!)
EAR_CY = -3.10                   # Centered on flat head crown; Y = -7.00 .. +0.80 covers BOOT (-6.70 .. -4.50) & clears lip (+1.00)
EAR_WIDTH_X = 12.0               # Smooth rounded cat ear base width
EAR_DEPTH_Y = 7.8                # Smooth rounded cat ear base depth (fits cleanly inside cavity Y = -7.10 .. +0.90)
EAR_FLANGE_CEIL_Z = 53.50        # Underside of 4.00 mm thick head roof (Z = 53.50 .. 57.50) that traps the captive flange
EAR_COLLAR_H = 4.20              # Straight vertical elliptical guide collar (Z = 53.50 .. 57.70) sliding inside roof bore
EAR_CONE_H = 10.35               # Tapering cat ear cone above collar (tip at Z = 68.05 mm)
EAR_FLANGE_W = 16.00             # Captive flange X width (X = -20.15 .. -4.15 -> 1.55 mm solid catch per side under roof!)
EAR_FLANGE_D = 7.80              # Captive flange Y depth (Y = -7.00 .. +0.80 -> clears cover lip at Y = +1.00!)

# Flush glue-on rear hatch (no screws, no PCB hold-down pins).
HATCH_SPLIT_Y = USBC_BACK_Y + USABLE_REAR_DEPTH  # 13.454 mm; thin lip does not eat this depth
HATCH_Z0 = 11.50
HATCH_Z1 = 51.50
HATCH_CZ = (HATCH_Z0 + HATCH_Z1) / 2.0

# Tapered backplate: wide in the head, narrower in the filleted lower torso.
# Stations are (Z, full width). Rabbet = plate + 2 * RABBET_CLEAR_MM.
PLATE_STATIONS = (
    (11.50, 37.00),
    (16.00, 37.40),
    (19.00, 38.20),
    (22.00, 40.00),
    (25.00, 46.30),
    (28.00, 46.30),
    (51.50, 46.30),
)
# Level 3 rear opening, smaller than the plate so the rabbet shelf remains.
# Head band is 44.80 mm so the TP4056 +X rail at X=22.00 still clears.
LEVEL3_STATIONS = (
    (11.50, 34.80),
    (16.00, 35.20),
    (19.00, 36.00),
    (22.00, 37.80),
    (25.00, 44.80),
    (28.00, 44.80),
    (51.50, 44.80),
)

# Level 2 snug LiPo pocket for the measured 43.0 x 7.6 x 30.0 mm cell.
BAY_Y0 = USBC_BACK_Y + 0.20      # Starts just behind the board USB-C shell
BAT_W = 43.60                    # X = -21.80 .. +21.80; 0.60 mm X clearance
BAT_H = 30.60                    # Z = 18.20 .. 48.80; stays below the ear-flange pocket
BAT_CZ = 33.50
BAT_DEPTH = 8.00                 # 7.6 mm LiPo + 0.40 mm
BAT_Y1 = BAY_Y0 + BAT_DEPTH      # 5.154 mm; Level 3 starts here

# USB-C cheek port: nominal center tracks the connector in PCB space, then offset
# rearward so a stiff cable cannot shove the board into the LCD (bright corner pressure).
USBC_PORT_Y_SHIFT = 0.75         # midpoint of +2.0 and -0.5; slot center usbc_cy = -4.379 mm
USBC_SLOT_Y = 6.60               # Vertical pill width
USBC_SLOT_Z = 12.00              # Vertical pill length
USBC_CHEEK_OUTER_X = -HEAD_W / 2.0  # -27.000 mm flat left cheek at the slot
USBC_SHELL_OUTER_X = USBC_Y_MIN     # -20.407 mm design datum; STEP shell measures -20.401 mm

# Removable left-cheek USB-C dust plug. Stem is a snug FDM fit in the 6.6 x 12.0 mm slot.
USBC_COVER_CLEAR_MM = 0.15       # Radial clearance per side
USBC_COVER_CHAMFER_MM = 0.40     # Lead-in on the inner stem tip
USBC_COVER_PCB_CLEAR_MM = 0.80   # Gap from stem nose to the USB-C shell datum
USBC_COVER_FLANGE_T = 1.10       # Outer lip thickness
USBC_COVER_FLANGE_OVERLAP = 1.10 # Radial overlap beyond the slot
USBC_COVER_HANDLE_PROJ = 5.50    # Outward pull-tab projection past the flange
USBC_COVER_HANDLE_TIP_Y = 6.40
USBC_COVER_HANDLE_TIP_Z = 8.00
USBC_COVER_LIP_H = 0.70          # Grip lip height at the outer handle end
USBC_COVER_LIP_GROW = 0.45       # Grip lip radial growth for a fingernail catch

# HW-373 / TP4056 USB-C charger, flat on the inner backplate, USB-C toward +X.
TC_CZ = 37.20                    # Pocket Z = 28.40 .. 46.00; >= 6 mm above the switch cradle
TC_POCKET_W = 28.50              # 28.0 mm HW-373 PCB + 0.50 mm clearance
TC_POCKET_H = 17.60              # Inner pocket Z for 16.5–17.3 mm boards
TC_POCKET_X1 = 22.00             # Flush with the right outer edge of the backplate
TC_POCKET_X0 = TC_POCKET_X1 - TC_POCKET_W  # -6.50 mm
TC_CX = (TC_POCKET_X0 + TC_POCKET_X1) / 2.0
TC_BOSS_H = 1.80                 # Seating pad inward from the cover inner face
TC_PCB_T = 1.20
TC_USBC_H = 3.20                 # USB-C height above the PCB
TC_RAIL_T = 1.50
TC_RAIL_H = 3.50
TC_BACKSTOP_T = 1.25             # Shared divider: X = -7.75 .. -6.50
TC_WIRE_GAP = 8.00               # Central notch in the -X backstop for B+/B-/OUT+/OUT-
TC_SEAT_Y = HATCH_SPLIT_Y - TC_BOSS_H                 # 11.654 mm PCB back
TC_PCB_FRONT_Y = TC_SEAT_Y - TC_PCB_T                 # 10.454 mm
TC_USBC_CY = TC_PCB_FRONT_Y - TC_USBC_H / 2.0         # 8.854 mm
TC_USBC_FRONT_Y = TC_PCB_FRONT_Y - TC_USBC_H          # 7.254 mm

# Right-side (+X) charge USB-C aligned to the mounted TP4056 receptacle.
CHARGE_USBC_Y = TC_USBC_CY
CHARGE_USBC_Z = TC_CZ
CHARGE_USBC_SLOT_Z = 12.2        # Pill length along Z
CHARGE_USBC_SLOT_Y = 6.8         # Pill width along Y

# SS12D00G3 mini vertical slide switch on the glued backplate (slide along X).
SW_CX = 0.0
SW_CZ = 19.0
SW_SLOT_W = 5.0                  # Actuator through-slot X (3.5 mm sweep + FDM clearance)
SW_SLOT_H = 2.3                  # Actuator through-slot Z
SW_POCKET_W = 9.0                # Inner body pocket X
SW_POCKET_H = 4.3                # Inner body pocket Z
SW_CRADLE_WALL = 1.2
SW_CRADLE_DEPTH = 2.2

# Through-vent pills beside the switch, tucked inside the tapered lower lip.
VENT_SLOT_L = 5.50               # X span 8.00 .. 13.50
VENT_SLOT_H = 1.80
VENT_CX = 10.75
VENT_ZS = (17.50, 20.50)

# Eltichorix mini boost, vertical on the inner backplate in the left-hand bay.
# No seating boss: PCB back sits on the cover inner face Y = HATCH_SPLIT_Y.
BST_POCKET_X0 = -19.15           # Left guide-rail inner face
BST_LEFT_RAIL_X0 = -19.95        # Left rail X = -19.95 .. -19.15, inside the tapered bay
BST_POCKET_X1 = -7.75            # TP4056 -X backstop outer face
BST_POCKET_W = BST_POCKET_X1 - BST_POCKET_X0  # 11.40 mm
BST_POCKET_Z0 = 24.20
BST_POCKET_Z1 = 46.80
BST_POCKET_H = BST_POCKET_Z1 - BST_POCKET_Z0  # 22.60 mm
BST_CX = (BST_POCKET_X0 + BST_POCKET_X1) / 2.0
BST_CZ = (BST_POCKET_Z0 + BST_POCKET_Z1) / 2.0
BST_WALL = 1.20
BST_STOP_H = 2.60                # End-stop height: Y = 10.854 .. 13.454
BST_WIRE_GAP = 5.00
BST_RAIL_X1 = -6.55              # Lower +X guide rail X = -7.75 .. -6.55
BST_PCB_H = 3.80


# ==============================================================================
# 2. GEOMETRY HELPERS
# ==============================================================================

def hatch_plane(y: float) -> Plane:
    """Sketch plane on the rear XZ face. Local +Y maps to world -Z, so negate Z."""
    return Plane(origin=(0.0, y, 0.0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))


def add_tapered_hatch_sketch(stations, inset: float = 0.0) -> None:
    """Draw the tapered head-to-torso hatch outline, optionally inset on every side."""
    pts = []
    for z, width in stations:
        half = width / 2.0 - inset
        pts.append((half, -z))
    for z, width in reversed(stations):
        half = width / 2.0 - inset
        pts.append((-half, -z))
    Polygon(*pts)
    fillet(vertices(), radius=2.2)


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
        # 1. Button nose centered below eye visor at Z = 25.8 mm (protrudes 1.1 mm forward)
        p_nose_back = Plane(origin=(0, HEAD_FRONT_Y + 0.5, 25.9), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
        p_nose_front = Plane(origin=(0, HEAD_FRONT_Y - 1.1, 26.2), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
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
                mz = 23.65 + 1.15 * math.sin(ang)
                with Locations(Pos(mx, HEAD_FRONT_Y - 0.35, mz) * Rot(90, 0, 0)):
                    Cylinder(radius=0.52, height=1.2)
        # Vertical philtrum line connecting nose to smile center
        with Locations(Pos(0, HEAD_FRONT_Y - 0.35, 24.4)):
            Box(0.95, 1.1, 1.7)

    # 3. Cheek whiskers (3 fanned bevelled bars per side, clipped conformal to +0.85 mm head shell)
    with BuildPart() as raw_whiskers:
        whisker_specs = [
            (36.8, 9.0),
            (34.1, 0.0),
            (31.4, -9.0),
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
    # 1. Smooth organic seated torso (extends slightly below Z=0 for crisp flat base)
    with BuildPart() as torso_bp:
        with Locations(Pos(0, TORSO_CY, 11.0)):
            Box(TORSO_W, TORSO_D, 26.0)
        fillet(torso_bp.edges(), radius=TORSO_FILLET_R)

    # 2. Smooth organic rounded cat head
    with BuildPart() as head_bp:
        with Locations(Pos(0, HEAD_CY, HEAD_CZ)):
            Box(HEAD_W, HEAD_D, HEAD_H)
        fillet(head_bp.edges(), radius=HEAD_FILLET_R)

    # 2b. Smooth neck/muzzle collar keeping front face flush at HEAD_FRONT_Y (-14.0)
    with BuildPart() as neck_bp:
        with BuildSketch(Plane.XY.offset(17.5)):
            with Locations((0, TORSO_CY)):
                RectangleRounded(TORSO_W - 2.0, TORSO_D, 4.0)
        with BuildSketch(Plane.XY.offset(27.5)):
            with Locations((0, HEAD_CY)):
                RectangleRounded(HEAD_W - 2.0, HEAD_D, 4.0)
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

    # 4. Natural cat-like tapering S-curve tail anchored at center lower back.
    # Rear attachment follows the deepened torso; the forward curl stays beside the right paw.
    tail_pts = [
        (0.0, 12.5, 4.3),
        (7.5, 17.5, 4.3),
        (17.5, 17.5, 4.1),
        (25.0, 8.0, 3.9),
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

        # PCB perimeter pocket (locates FR4 on +X, +Z, -Z; -X matches LCD FPC bound -20.275).
        # Cradle stops just behind the USB-C shell so the rear battery bay can open fully.
        pcb_x_min = min(PCB_W_X_MIN - PCB_RADIAL_CLEAR_MM, LCD_Y_MIN - 0.45)  # -20.275 mm
        pcb_x_max = PCB_W_X_MAX + PCB_RADIAL_CLEAR_MM                         # +17.544 mm
        pcb_pocket_w = pcb_x_max - pcb_x_min
        pcb_pocket_h = (PCB_W_Z_MAX - PCB_W_Z_MIN) + 2 * PCB_RADIAL_CLEAR_MM  # 21.04 mm
        pcb_pocket_cx = (pcb_x_min + pcb_x_max) / 2.0
        pcb_pocket_y1 = USBC_BACK_Y + 0.50
        with Locations(Pos(pcb_pocket_cx, (PCB_FRONT_Y + pcb_pocket_y1) / 2.0, EYE_Z)):
            Box(pcb_pocket_w, pcb_pocket_y1 - PCB_FRONT_Y + 0.5, pcb_pocket_h)

        # Captive ear flange pocket under the 4.00 mm roof, opened down to the
        # battery ceiling and rearward into Level 3 so the ear can enter from the
        # rear hatch. The old Y=+0.95 stop left a solid shelf above the LiPo bay.
        flange_bot_z = BAT_CZ + BAT_H / 2.0      # 48.80 mm; battery pocket stays Z=18.20..48.80
        flange_top_z = EAR_FLANGE_CEIL_Z         # 53.50 mm
        flange_pocket_w = EAR_FLANGE_W + 0.80    # 16.80 mm (X = -20.55 .. -3.75 -> 0.40 mm clearance per side)
        flange_pocket_y0 = EAR_CY - EAR_FLANGE_D / 2.0 - 0.40  # -7.40 mm
        flange_pocket_y1 = BAT_Y1 + 0.40         # 5.554 mm; joins the rear electronics bay
        with Locations(Pos(
            -EAR_X,
            (flange_pocket_y0 + flange_pocket_y1) / 2.0,
            (flange_bot_z + flange_top_z) / 2.0,
        )):
            Box(flange_pocket_w, flange_pocket_y1 - flange_pocket_y0, flange_top_z - flange_bot_z)
        # Rearward BOOT extraction channel through the deepened hatch.
        boot_ch_y0 = -4.50
        boot_ch_y1 = HATCH_SPLIT_Y
        with Locations(Pos(BOOT_W_X, (boot_ch_y0 + boot_ch_y1) / 2.0, 49.65)):
            Box(6.8, boot_ch_y1 - boot_ch_y0, 2.7)
        # RST bottom switch pocket
        with Locations(Pos(RST_W_X, RST_W_Y, 28.70)):
            Box(6.8, 4.8, 2.6)

        # Board-side inner cavity (keeps the original PCB rear clearance in front of Level 2).
        inner_w = 40.60
        inner_h = 33.40
        inner_cz = 33.95          # Z = 17.25 .. 50.65 (leaves 2.85 mm roof + shelf intact)
        inner_y0 = PCB_BACK_Y - 0.10
        p_inner = Plane(origin=(-0.8, inner_y0, inner_cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_inner):
            RectangleRounded(inner_w, inner_h, 2.5)
        extrude(amount=BAY_Y0 - inner_y0 + 0.4)

        # Level 2: snug LiPo pocket directly behind the board. Step walls retain X and Z.
        with Locations(Pos(0.0, (BAY_Y0 + BAT_Y1) / 2.0, BAT_CZ)):
            Box(BAT_W, BAT_DEPTH + 0.05, BAT_H)

        # Level 3: rear electronics bay, tapered to the backplate opening.
        with BuildSketch(hatch_plane(BAT_Y1 - 0.05)):
            add_tapered_hatch_sketch(LEVEL3_STATIONS)
        extrude(amount=HATCH_SPLIT_Y - BAT_Y1 + 0.15)

        # Outer rabbet so the 1.90 mm backplate sits flush with the rear face.
        with BuildSketch(hatch_plane(HATCH_SPLIT_Y)):
            add_tapered_hatch_sketch(PLATE_STATIONS, inset=-RABBET_CLEAR_MM)
        extrude(amount=COVER_THICKNESS + 0.40)

        # Clean elliptical left ear guide bore straight through the 4.00 mm roof (Z = 53.50 .. 57.50)
        with BuildSketch(Plane.XY.offset(EAR_FLANGE_CEIL_Z - 0.10)):
            with Locations((-EAR_X, EAR_CY)):
                Ellipse(EAR_WIDTH_X / 2.0 + EAR_GAP_MM, EAR_DEPTH_Y / 2.0 + EAR_GAP_MM)
        extrude(amount=8.5)

        # USB-C Cheek Port (-X side): compact clean vertical pill slot (6.6 mm Y x 12.0 mm Z)
        # Shifted by USBC_PORT_Y_SHIFT so the real connector sits centered in the printed slot.
        usbc_cy = (EYE_Y - USBC_Z_BACK + EYE_Y - USBC_Z_FRONT) / 2.0 + USBC_PORT_Y_SHIFT  # -4.379 mm
        usbc_cz = EYE_Z
        p_usbc = Plane(origin=(-18.5, usbc_cy, usbc_cz), x_dir=(0, 1, 0), z_dir=(-1, 0, 0))
        with BuildSketch(p_usbc):
            with Locations(Rot(0, 0, 90)):
                SlotOverall(12.0, 6.6)
        extrude(amount=14.0)

        # Right-side (+X) charge USB-C in the rear battery bay, clear of the S-curve tail.
        p_charge = Plane(origin=(18.5, CHARGE_USBC_Y, CHARGE_USBC_Z), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        with BuildSketch(p_charge):
            with Locations(Rot(0, 0, 90)):
                SlotOverall(CHARGE_USBC_SLOT_Z, CHARGE_USBC_SLOT_Y)
        extrude(amount=14.0)

        # RESET pinhole: paperclip / SIM-pin size, kept inside the front wall.
        with Locations(Pos(RST_W_X, RST_W_Y, 0.75)):
            Cylinder(radius=1.80, height=1.50)
        with Locations(Pos(RST_W_X, RST_W_Y, 14.00)):
            Cylinder(radius=1.05, height=28.00)

    return solid - cutters.part


def usbc_slot_center() -> tuple[float, float]:
    """World Y/Z center of the left ESP32 USB-C cheek slot."""
    usbc_cy = (EYE_Y - USBC_Z_BACK + EYE_Y - USBC_Z_FRONT) / 2.0 + USBC_PORT_Y_SHIFT
    return usbc_cy, EYE_Z


def _usbc_cover_plane(x: float, usbc_cy: float, usbc_cz: float) -> Plane:
    """YZ sketch plane on the left cheek; local +X is world +Y, normal points -X."""
    return Plane(origin=(x, usbc_cy, usbc_cz), x_dir=(0, 1, 0), z_dir=(-1, 0, 0))


def build_cat_usbc_cover() -> object:
    """Removable snug plug for the left ESP32 USB-C cheek slot.

    Seated coordinates: stem enters +X through the cheek, flange sits flush on the
    flat outer face at X = -27.000 mm, and the pull handle projects further -X.
    The +Y nose is relieved to the battery-pocket wall so the plug cannot reach
    the LiPo; the remaining nose keeps 0.80 mm from the USB-C shell datum.
    """
    usbc_cy, usbc_cz = usbc_slot_center()
    stem_y = USBC_SLOT_Y - 2.0 * USBC_COVER_CLEAR_MM
    stem_z = USBC_SLOT_Z - 2.0 * USBC_COVER_CLEAR_MM
    stem_tip_x = USBC_SHELL_OUTER_X - USBC_COVER_PCB_CLEAR_MM
    flange_y = USBC_SLOT_Y + 2.0 * USBC_COVER_FLANGE_OVERLAP
    flange_z = USBC_SLOT_Z + 2.0 * USBC_COVER_FLANGE_OVERLAP
    flange_outer_x = USBC_CHEEK_OUTER_X - USBC_COVER_FLANGE_T
    handle_tip_x = flange_outer_x - USBC_COVER_HANDLE_PROJ
    lip_base_x = handle_tip_x + USBC_COVER_LIP_H

    with BuildPart() as cover:
        with BuildSketch(_usbc_cover_plane(stem_tip_x, usbc_cy, usbc_cz)):
            with Locations(Rot(0, 0, 90)):
                SlotOverall(stem_z, stem_y)
        extrude(amount=stem_tip_x - USBC_CHEEK_OUTER_X)

        with BuildSketch(_usbc_cover_plane(USBC_CHEEK_OUTER_X, usbc_cy, usbc_cz)):
            with Locations(Rot(0, 0, 90)):
                SlotOverall(flange_z, flange_y)
        extrude(amount=USBC_COVER_FLANGE_T)

        # Support-free taper: wide at the flange, narrower at the pinch end.
        with BuildSketch(_usbc_cover_plane(flange_outer_x, usbc_cy, usbc_cz)):
            with Locations(Rot(0, 0, 90)):
                SlotOverall(flange_z, flange_y)
        with BuildSketch(_usbc_cover_plane(lip_base_x, usbc_cy, usbc_cz)):
            RectangleRounded(USBC_COVER_HANDLE_TIP_Y, USBC_COVER_HANDLE_TIP_Z, 1.60)
        loft()

        # Slightly larger outer lip so a fingernail can catch the plug.
        with BuildSketch(_usbc_cover_plane(lip_base_x, usbc_cy, usbc_cz)):
            RectangleRounded(USBC_COVER_HANDLE_TIP_Y, USBC_COVER_HANDLE_TIP_Z, 1.60)
        with BuildSketch(_usbc_cover_plane(handle_tip_x, usbc_cy, usbc_cz)):
            RectangleRounded(
                USBC_COVER_HANDLE_TIP_Y + 2.0 * USBC_COVER_LIP_GROW,
                USBC_COVER_HANDLE_TIP_Z + 2.0 * USBC_COVER_LIP_GROW,
                1.80,
            )
        loft()

    part = cover.part
    tip_edges = [
        edge for edge in part.edges()
        if abs(edge.bounding_box().min.X - stem_tip_x) < 0.05
        and abs(edge.bounding_box().max.X - stem_tip_x) < 0.05
    ]
    if tip_edges:
        part = chamfer(tip_edges, USBC_COVER_CHAMFER_MM)

    # Keep the +Y nose flush with the battery-pocket wall (X = -21.80 mm).
    battery_wall_x = -BAT_W / 2.0
    relief_y0 = BAY_Y0 - 0.05
    relief_y1 = usbc_cy + stem_y / 2.0 + 0.50
    relief = Pos(
        (stem_tip_x + battery_wall_x) / 2.0,
        (relief_y0 + relief_y1) / 2.0,
        usbc_cz,
    ) * Box(
        abs(battery_wall_x - stem_tip_x) + 0.02,
        relief_y1 - relief_y0,
        stem_z + 2.0,
    )
    return part - relief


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
    """Build the thin glue-on rear backplate with a hollow perimeter registration lip,
    through-vents beside the switch, an SS12D00G3 slide-switch pocket, a rigid
    TP4056 charge-module cradle, and a vertical Eltichorix boost cradle. No screws
    and no PCB hold-down pins."""
    cover_outer_y = HATCH_SPLIT_Y + COVER_THICKNESS
    with BuildPart() as lip_bp:
        # Hollow tapered registration lip. Center stays open so usable rear depth
        # is measured to the inner face of the thin plate.
        with BuildSketch(hatch_plane(HATCH_SPLIT_Y - COVER_LIP_DEPTH)):
            add_tapered_hatch_sketch(LEVEL3_STATIONS, inset=0.20)
        extrude(amount=COVER_LIP_DEPTH + 0.10)
        with BuildPart(mode=Mode.SUBTRACT):
            with BuildSketch(hatch_plane(HATCH_SPLIT_Y - COVER_LIP_DEPTH - 0.05)):
                add_tapered_hatch_sketch(LEVEL3_STATIONS, inset=0.20 + COVER_LIP_WALL)
            extrude(amount=COVER_LIP_DEPTH + 0.25)

    with BuildPart() as cover_clean:
        # Thin tapered hatch plate, flush with the rear face at Y = HEAD_BACK_Y.
        with BuildSketch(hatch_plane(HATCH_SPLIT_Y)):
            add_tapered_hatch_sketch(PLATE_STATIONS)
        extrude(amount=COVER_THICKNESS)
        add(lip_bp.part)

        # Inner SS12D00G3 retention rim, open toward -Y so the body drops in from inside.
        cradle_w = SW_POCKET_W + 2.0 * SW_CRADLE_WALL
        cradle_h = SW_POCKET_H + 2.0 * SW_CRADLE_WALL
        p_cradle = Plane(
            origin=(SW_CX, HATCH_SPLIT_Y - SW_CRADLE_DEPTH, SW_CZ),
            x_dir=(1, 0, 0),
            z_dir=(0, 1, 0),
        )
        with BuildSketch(p_cradle):
            Rectangle(cradle_w, cradle_h)
            Rectangle(SW_POCKET_W, SW_POCKET_H, mode=Mode.SUBTRACT)
        extrude(amount=SW_CRADLE_DEPTH + 0.05)

        # TP4056 seating boss on the inner face; PCB back sits at TC_SEAT_Y.
        p_boss = Plane(origin=(TC_CX, TC_SEAT_Y, TC_CZ), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        with BuildSketch(p_boss):
            Rectangle(TC_POCKET_W, TC_POCKET_H + 0.20)
        extrude(amount=TC_BOSS_H + 0.05)

        # ±Z guide rails holding the PCB edges; USB-C stays open toward +X.
        rail_y = TC_SEAT_Y - TC_RAIL_H
        for sz in (-1.0, 1.0):
            rail_cz = TC_CZ + sz * (TC_POCKET_H / 2.0 + TC_RAIL_T / 2.0)
            with Locations(Pos(TC_CX, (rail_y + TC_SEAT_Y) / 2.0, rail_cz)):
                Box(TC_POCKET_W, TC_RAIL_H, TC_RAIL_T)

        # -X anti-push backstop with a central wire-exit notch; corner stops take insertion force.
        # Overlap the seating boss slightly so the union stays manifold at the seat plane.
        backstop_cx = TC_POCKET_X0 - TC_BACKSTOP_T / 2.0
        stop_h = TC_POCKET_H + 2.0 * TC_RAIL_T
        backstop_y0 = rail_y
        backstop_y1 = HATCH_SPLIT_Y + 0.05  # Also retains the boost PCB on the cover inner face
        with Locations(Pos(backstop_cx, (backstop_y0 + backstop_y1) / 2.0, TC_CZ)):
            Box(TC_BACKSTOP_T, backstop_y1 - backstop_y0, stop_h)
        with BuildPart(mode=Mode.SUBTRACT):
            with Locations(Pos(backstop_cx, (backstop_y0 + backstop_y1) / 2.0, TC_CZ)):
                Box(TC_BACKSTOP_T + 0.40, (backstop_y1 - backstop_y0) + 0.30, TC_WIRE_GAP)

        # Eltichorix boost: left rail is the -X wall, TP4056 backstop is the +X wall.
        bst_y0 = HATCH_SPLIT_Y - BST_STOP_H
        bst_y1 = HATCH_SPLIT_Y + 0.05
        with Locations(Pos(
            (BST_LEFT_RAIL_X0 + BST_POCKET_X0) / 2.0,
            (bst_y0 + bst_y1) / 2.0,
            BST_CZ,
        )):
            Box(BST_POCKET_X0 - BST_LEFT_RAIL_X0, bst_y1 - bst_y0, BST_POCKET_H + 0.20)
        # ±Z end-stops with central wire-exit notches.
        for sz, z_outer in ((-1.0, BST_POCKET_Z0), (1.0, BST_POCKET_Z1)):
            stop_cz = z_outer + sz * (BST_WALL / 2.0)
            with Locations(Pos(BST_CX, (bst_y0 + bst_y1) / 2.0, stop_cz)):
                Box(BST_POCKET_W, bst_y1 - bst_y0, BST_WALL)
        # Lower +X guide rail where the boost pocket extends below the TP4056 bottom rail.
        bst_rail_z0 = BST_POCKET_Z0 - 0.10  # Overlap the bottom end-stop for a manifold union
        bst_rail_z1 = TC_CZ - TC_POCKET_H / 2.0 - TC_RAIL_T  # 26.90 mm
        with Locations(Pos(
            (BST_POCKET_X1 + BST_RAIL_X1) / 2.0,
            (bst_y0 + bst_y1) / 2.0,
            (bst_rail_z0 + bst_rail_z1) / 2.0,
        )):
            Box(BST_RAIL_X1 - BST_POCKET_X1, bst_y1 - bst_y0, bst_rail_z1 - bst_rail_z0)

        # Through-vents beside the switch, and the remaining cover cutouts.
        with BuildPart(mode=Mode.SUBTRACT):
            for sx in (-1.0, 1.0):
                for sz in VENT_ZS:
                    p_vent = Plane(
                        origin=(sx * VENT_CX, HATCH_SPLIT_Y - 0.20, sz),
                        x_dir=(1, 0, 0),
                        z_dir=(0, 1, 0),
                    )
                    with BuildSketch(p_vent):
                        SlotOverall(VENT_SLOT_L, VENT_SLOT_H)
                    extrude(amount=COVER_THICKNESS + 0.40)

            # Interrupt the +X registration lip where the TP4056 / USB-C approach the right wall.
            # Keep the cut inside the lip Y-band so the seating boss stays intact.
            lip_notch_z = TC_POCKET_H + 2.0 * TC_RAIL_T + 1.20
            lip_y0 = HATCH_SPLIT_Y - COVER_LIP_DEPTH + 0.05
            with Locations(Pos(
                (TC_POCKET_X1 + 23.40) / 2.0,
                (lip_y0 + HATCH_SPLIT_Y + 0.15) / 2.0,
                TC_CZ,
            )):
                Box(23.40 - TC_POCKET_X1 + 1.20, (HATCH_SPLIT_Y + 0.15) - lip_y0, lip_notch_z)

            # Actuator through-slot through the flat 1.90 mm plate.
            p_slot = Plane(origin=(SW_CX, HATCH_SPLIT_Y - 0.30, SW_CZ), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
            with BuildSketch(p_slot):
                SlotOverall(SW_SLOT_W, SW_SLOT_H)
            extrude(amount=COVER_THICKNESS + 0.60)

            # Boost IN/OUT wire-exit notches in the ±Z end-stops.
            for z_outer, sz in ((BST_POCKET_Z0, -1.0), (BST_POCKET_Z1, 1.0)):
                stop_cz = z_outer + sz * (BST_WALL / 2.0)
                with Locations(Pos(BST_CX, (bst_y0 + bst_y1) / 2.0, stop_cz)):
                    Box(BST_WIRE_GAP, (bst_y1 - bst_y0) + 0.30, BST_WALL + 0.30)

    return cover_clean.part


def build_fit_test_coupon(body):
    """Build a compact (~15 min print) fit-test coupon by directly slicing the exact
    head/PCB/ear/USB-C/BOOT/RST region of cat_body_front so orientation and every pocket
    are 100% identical to the final enclosure."""
    z_min_cut = 25.00
    z_max_cut = 58.00
    x_min_cut = -27.50
    x_max_cut = 20.00
    y_min_cut = -16.00
    y_max_cut = HATCH_SPLIT_Y  # stops cleanly at rear hatch shelf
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
    if mode == "usbc_cover_handle_down":
        # Handle outer face on the bed, stem pointing up: taper widens upward, no supports.
        p = Rot(0, -90, 0) * part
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
    usbc_cover = build_cat_usbc_cover()
    coupon, coupon_z_shift = build_fit_test_coupon(body)
    pcb_ref = build_lightweight_pcb_ref()

    if export_files:
        export_step(body, str(OUT_DIR / "cat_body_front.step"))
        export_step(ear_btn, str(OUT_DIR / "cat_ear_button.step"))
        export_step(back_cover, str(OUT_DIR / "cat_back_cover.step"))
        export_step(usbc_cover, str(OUT_DIR / "cat_usbc_cover.step"))

        stl_specs = [
            ("cat_body_front.stl", orient_for_print(body, "upright"), 0.01, 0.10),
            ("cat_ear_button.stl", orient_for_print(ear_btn, "ear_upright"), 0.01, 0.10),
            ("cat_back_cover.stl", orient_for_print(back_cover, "cover_flat"), 0.01, 0.10),
            ("cat_usbc_cover.stl", orient_for_print(usbc_cover, "usbc_cover_handle_down"), 0.01, 0.10),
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
        ("cat_usbc_cover", usbc_cover),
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
    cover_body_inter = back_cover & body
    cover_body_vol = sum(s.volume for s in cover_body_inter.solids()) if cover_body_inter else 0.0
    print(f"cat_back_cover vs cat_body_front overlap = {cover_body_vol:.6f} mm3")
    usbc_cover_body_inter = usbc_cover & body
    usbc_cover_body_vol = sum(s.volume for s in usbc_cover_body_inter.solids()) if usbc_cover_body_inter else 0.0
    print(f"cat_usbc_cover vs cat_body_front overlap = {usbc_cover_body_vol:.6f} mm3")
    usbc_bb = usbc_cover.bounding_box()
    usbc_shell_clear = None
    for solid in pcb_solids:
        sbb = solid.bounding_box()
        if sbb.min.X > -18.0:
            continue
        dist = usbc_cover.distance_to(solid)
        if usbc_shell_clear is None or dist < usbc_shell_clear:
            usbc_shell_clear = dist
    usbc_cy, usbc_cz = usbc_slot_center()
    stem_y = USBC_SLOT_Y - 2.0 * USBC_COVER_CLEAR_MM
    stem_z = USBC_SLOT_Z - 2.0 * USBC_COVER_CLEAR_MM
    stem_tip_x = USBC_SHELL_OUTER_X - USBC_COVER_PCB_CLEAR_MM
    print(
        f"cat_usbc_cover seated bbox X={usbc_bb.min.X:.3f}..{usbc_bb.max.X:.3f} "
        f"Y={usbc_bb.min.Y:.3f}..{usbc_bb.max.Y:.3f} Z={usbc_bb.min.Z:.3f}..{usbc_bb.max.Z:.3f}"
    )
    print(
        f"cat_usbc_cover stem {stem_y:.2f} x {stem_z:.2f} mm pill, "
        f"clearance {USBC_COVER_CLEAR_MM:.2f} mm/side, tip X={stem_tip_x:.3f} mm, "
        f"cheek X={USBC_CHEEK_OUTER_X:.3f} mm, slot center Y={usbc_cy:.3f} Z={usbc_cz:.2f}"
    )
    print(
        f"cat_usbc_cover flange {USBC_SLOT_Y + 2.0 * USBC_COVER_FLANGE_OVERLAP:.2f} x "
        f"{USBC_SLOT_Z + 2.0 * USBC_COVER_FLANGE_OVERLAP:.2f} x {USBC_COVER_FLANGE_T:.2f} mm, "
        f"handle projection {USBC_COVER_HANDLE_PROJ:.2f} mm, "
        f"USB-C shell clearance {usbc_shell_clear:.3f} mm"
    )
    if usbc_cover_body_vol > 1e-6:
        raise RuntimeError("cat_usbc_cover overlaps cat_body_front in the seated position")
    print(f"fit_test_coupon solid count = {len(list(coupon.solids()))}, z_shift = {coupon_z_shift:.3f}")

    # Left ear bore / flange insertion: probes plus a swept rear-hatch path.
    def _overlap_mm3(a, b) -> float:
        inter = a & b
        if not inter:
            return 0.0
        return sum(s.volume for s in inter.solids())

    def _solid_at(shape, x, y, z) -> bool:
        probe = Pos(x, y, z) * Box(0.12, 0.12, 0.12)
        return _overlap_mm3(shape, probe) > 1e-8

    bore_rx = EAR_WIDTH_X / 2.0 + EAR_GAP_MM - 0.15
    bore_ry = EAR_DEPTH_Y / 2.0 + EAR_GAP_MM - 0.15
    bore_blocked = 0
    bore_samples = 0
    for ix in range(-5, 6):
        for iy in range(-4, 5):
            x = -EAR_X + ix * (bore_rx / 5.0)
            y = EAR_CY + iy * (bore_ry / 4.0)
            if (x + EAR_X) ** 2 / bore_rx ** 2 + (y - EAR_CY) ** 2 / bore_ry ** 2 > 1.0:
                continue
            for z in (49.20, 51.11, 53.20, 53.60, 55.50, 57.20):
                bore_samples += 1
                if _solid_at(body, x, y, z):
                    bore_blocked += 1
    print(f"Ear-bore probe blocked samples = {bore_blocked}/{bore_samples}")

    insert_dz = -17.0  # Tip clears the Level 3 ceiling at Z=51.50
    insert_fail = 0
    insert_max = 0.0
    for dy in (16.0, 14.0, 12.0, 10.0, 8.0, 6.0, 4.0, 2.0, 0.0):
        ov = _overlap_mm3(Pos(0, dy, insert_dz) * ear_btn, body)
        insert_max = max(insert_max, ov)
        if ov > 1e-6:
            insert_fail += 1
    for dz in (-17.0, -14.0, -10.0, -6.0, -3.0, -1.0, 0.0, -EAR_MAX_TRAVEL_MM):
        ov = _overlap_mm3(Pos(0, 0, dz) * ear_btn, body)
        insert_max = max(insert_max, ov)
        if ov > 1e-6:
            insert_fail += 1
    print(
        f"Ear insertion sweep max overlap = {insert_max:.6f} mm3, "
        f"failing poses = {insert_fail}"
    )
    if bore_blocked or insert_fail:
        raise RuntimeError("Left ear bore / insertion path is obstructed")

    body.label = "cat_body_front"
    body.color = Color(0.84, 0.80, 0.88)
    ear_btn.label = "cat_ear_button"
    ear_btn.color = Color(0.75, 0.65, 0.86)
    back_cover.label = "cat_back_cover"
    back_cover.color = Color(0.78, 0.74, 0.83)
    usbc_cover.label = "cat_usbc_cover"
    usbc_cover.color = Color(0.55, 0.72, 0.78)
    pcb_ref.label = "waveshare_esp32_c6_lcd_147"
    pcb_ref.color = Color(0.18, 0.22, 0.26)

    assembly = Compound(
        label="luna_c6_cat_assembly",
        children=[body, ear_btn, back_cover, usbc_cover, pcb_ref],
    )

    if export_files:
        export_step(assembly, str(OUT_DIR / "cat_enclosure_assembly.step"))

    return assembly, body, ear_btn, back_cover, usbc_cover, pcb_ref, pcb_world, coupon


assembly, body, ear_btn, back_cover, usbc_cover, pcb_ref, pcb_world, coupon = build_all(export_files=True)
print("BOOT world target:", (round(BOOT_W_X, 3), round(BOOT_W_Y, 3), round(BOOT_W_Z_TIP, 3)))
print("RST  world target:", (round(RST_W_X, 3), round(RST_W_Y, 3), round(RST_W_Z_TIP, 3)))
print("Ear plunger tip Z:", round(BOOT_W_Z_TIP + BOOT_REST_GAP_MM, 3), "max pressed Z:", round(BOOT_W_Z_TIP - BOOT_ACTUATION_STROKE_MM, 3))
body_bb = body.bounding_box()
cover_bb = back_cover.bounding_box()
print("Body bbox:", body_bb)
print("Ear bbox:", ear_btn.bounding_box())
print("Cover bbox:", cover_bb)
print("USB-C cover bbox:", usbc_cover.bounding_box())
print("PCB bbox:", pcb_world.bounding_box())
outer_x = body_bb.max.X - body_bb.min.X
outer_y = max(body_bb.max.Y, cover_bb.max.Y) - body_bb.min.Y
outer_z = body_bb.max.Z - body_bb.min.Z
print(f"Outer dimensions X x Y x Z = {outer_x:.3f} x {outer_y:.3f} x {outer_z:.3f} mm")
print(
    "Level 2 battery pocket X x Y x Z = "
    f"{BAT_W:.2f} x {BAT_DEPTH:.2f} x {BAT_H:.2f} mm "
    f"(Y={BAY_Y0:.3f}..{BAT_Y1:.3f}, Z={BAT_CZ - BAT_H/2:.2f}..{BAT_CZ + BAT_H/2:.2f})"
)
print(
    "Level 3 electronics bay Y = "
    f"{BAT_Y1:.3f}..{HATCH_SPLIT_Y:.3f} mm; "
    f"head opening {LEVEL3_STATIONS[4][1]:.2f} mm, lower opening {LEVEL3_STATIONS[0][1]:.2f} mm"
)
print(
    "Backplate taper: "
    f"head {PLATE_STATIONS[4][1]:.2f} mm, bottom {PLATE_STATIONS[0][1]:.2f} mm, "
    f"flush outer Y={HEAD_BACK_Y:.3f} mm"
)
print(
    f"Free depth behind USBC_BACK_Y ({USBC_BACK_Y:.3f}) = {HATCH_SPLIT_Y - USBC_BACK_Y:.3f} mm; "
    f"behind STANDOFF_BACK_Y ({STANDOFF_BACK_Y:.3f}) = {HATCH_SPLIT_Y - STANDOFF_BACK_Y:.3f} mm"
)
print(
    f"Right charge USB-C slot: +X wall, Y={CHARGE_USBC_Y:.3f} mm, Z={CHARGE_USBC_Z:.2f} mm, "
    f"pill {CHARGE_USBC_SLOT_Y:.1f} mm Y x {CHARGE_USBC_SLOT_Z:.1f} mm Z"
)
print(
    f"TP4056 cradle: pocket {TC_POCKET_W:.1f} x {TC_POCKET_H:.1f} mm, "
    f"X={TC_POCKET_X0:.2f}..{TC_POCKET_X1:.2f} mm, Z={TC_CZ - TC_POCKET_H/2:.2f}..{TC_CZ + TC_POCKET_H/2:.2f} mm, "
    f"center X={TC_CX:.2f} Z={TC_CZ:.2f}"
)
print(
    f"  boss seat Y={TC_SEAT_Y:.3f} mm ({TC_BOSS_H:.2f} mm pad), "
    f"USB-C center Y={TC_USBC_CY:.3f} mm, USB-C front Y={TC_USBC_FRONT_Y:.3f} mm, "
    f"clear depth in front of Level 2={TC_USBC_FRONT_Y - BAT_Y1:.3f} mm"
)
print(
    f"  rails {TC_RAIL_T:.1f} mm thick x {TC_RAIL_H:.1f} mm tall; "
    f"-X backstop {TC_BACKSTOP_T:.2f} mm with {TC_WIRE_GAP:.1f} mm wire notch"
)
print(
    f"Boost cradle: pocket {BST_POCKET_W:.2f} x {BST_POCKET_H:.2f} mm, "
    f"X={BST_POCKET_X0:.2f}..{BST_POCKET_X1:.2f} mm, Z={BST_POCKET_Z0:.2f}..{BST_POCKET_Z1:.2f} mm, "
    f"center X={BST_CX:.3f} Z={BST_CZ:.2f}"
)
print(
    f"  PCB back Y={HATCH_SPLIT_Y:.3f} mm (no boss), module front Y={HATCH_SPLIT_Y - BST_PCB_H:.3f} mm, "
    f"clear depth in front of Level 2={HATCH_SPLIT_Y - BST_PCB_H - BAT_Y1:.3f} mm"
)
print(
    f"  ±Z end-stops {BST_WALL:.1f} mm thick x {BST_STOP_H:.1f} mm tall, "
    f"{BST_WIRE_GAP:.1f} mm wire notches; lower +X rail X={BST_POCKET_X1:.2f}..{BST_RAIL_X1:.2f} mm"
)
cover_outer_y = HATCH_SPLIT_Y + COVER_THICKNESS
print(
    f"SS12D00G3 switch center: X={SW_CX:.2f} mm, Z={SW_CZ:.2f} mm; "
    f"slide along X, body length along X"
)
print(
    f"  outer face flat at Y={cover_outer_y:.3f} mm; actuator through-slot: "
    f"{SW_SLOT_W:.1f} x {SW_SLOT_H:.1f} mm at (X={SW_CX:.2f}, Z={SW_CZ:.2f}), "
    f"through Y={HATCH_SPLIT_Y:.3f}..{cover_outer_y:.3f} mm"
)
print(
    f"  through-vents: {VENT_SLOT_L:.1f} x {VENT_SLOT_H:.1f} mm pills at "
    f"X=±{VENT_CX:.2f}, Z={VENT_ZS[0]:.1f}/{VENT_ZS[1]:.1f}"
)
print(
    f"  inner cradle: pocket {SW_POCKET_W:.1f} x {SW_POCKET_H:.1f} mm, "
    f"wall {SW_CRADLE_WALL:.1f} mm, depth {SW_CRADLE_DEPTH:.1f} mm, "
    f"Y={HATCH_SPLIT_Y - SW_CRADLE_DEPTH:.3f}..{HATCH_SPLIT_Y:.3f} mm"
)
result = assembly
