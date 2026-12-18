"""Parametric single-color FDM Cat Pillow Base ("Luna-C6 Pillow v2")
for the Waveshare ESP32-C6-LCD-1.47 Cat Enclosure.

Compact cushion (~60 x 44 x 18 mm) — roughly cat / backpack footprint, not a
giant pedestal. Soft elliptical pillow silhouette with stitch + tufts.
Same LiPo backpack BOM inside; short PENGLIN USB-C pigtail to the cat.

Hardware:
  1. 803040 LiPo 40 x 30 x 8 mm (B0GJSH4J3S)
  2. Aideepen TC4056 ~27 x 17.3 x 4.2 mm (B0BZSB3SBN)
  3. Eltichorix 5V Boost 22 x 11 x 4 mm (B0H38WW9CZ → 5.0 V bridges!)
  4. SS12D00G3 slide switch (B08SJ2HVQB)
  5. PENGLIN USB-C Male (B0D7V6XTYB) on short pigtail

Exports (`out/`):
  - cat_pillow_body.stl / .step
  - cat_pillow_lid.stl / .step
  - cat_pillow_divider.stl / .step
  - cat_on_pillow_assembly.step
"""

from pathlib import Path
from build123d import (
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Color,
    Compound,
    Cylinder,
    Ellipse,
    Locations,
    Mode,
    Plane,
    Pos,
    Rectangle,
    RectangleRounded,
    Rot,
    SlotOverall,
    Sphere,
    export_step,
    export_stl,
    extrude,
    fillet,
    import_step,
    loft,
)

BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "out"
CAT_BODY_STEP = OUT_DIR / "cat_body_front.step"
CAT_COVER_STEP = OUT_DIR / "cat_back_cover.step"
CAT_EAR_STEP = OUT_DIR / "cat_ear_button.step"

# ==============================================================================
# Compact pillow ≈ cat / backpack footprint (backpack was ~56 x 40 x 38)
# ==============================================================================

PILLOW_W = 60.0                  # X — just a hair wider than the cat (~58)
PILLOW_D = 44.0                  # Y — similar to backpack depth (~40)
PILLOW_H = 18.0                  # Z — flat cushion, not a pedestal
WALL = 1.8
FLOOR = 1.8
ROOF = 2.2

# Shallow nest for paws / torso base
NEST_W = 48.0
NEST_D = 34.0
NEST_DEPTH = 1.8
NEST_CY = -1.0

# Interior (open from bottom)
CAV_W = PILLOW_W - 2 * WALL      # 56.4
CAV_D = PILLOW_D - 2 * WALL      # 40.4
CAV_Z0 = FLOOR
CAV_Z1 = PILLOW_H - ROOF         # 15.8 → ~14 mm clear

# Pack: LiPo flat in front half, electronics strip along rear (+Y)
LIPO_CX, LIPO_CY = -1.0, -5.5
TC_CX, TC_CY = 12.5, 11.0
BOOST_CX, BOOST_CY = -8.0, 11.5
SW_CY = 11.0
SW_CZ = CAV_Z0 + 7.5

DIV_Y = 3.5                      # between LiPo (-Y) and electronics (+Y)
DIV_T = 1.2

LID_STEP = 1.2
LID_CLEAR = 0.28
LID_T = 1.8

GROMMET_R = 2.6
GROMMET_Y = 0.0
GROMMET_Z = CAV_Z0 + 6.0


# ==============================================================================
# Builders
# ==============================================================================

def build_pillow_body() -> object:
    """Soft elliptical cushion shell with nest, bays, and side ports."""
    # Lofted ellipse pillow: slightly smaller top & bottom → puffy midsection look
    with BuildPart() as body:
        with BuildSketch(Plane.XY.offset(0.0)):
            Ellipse(PILLOW_W / 2.0 - 1.2, PILLOW_D / 2.0 - 1.2)
        with BuildSketch(Plane.XY.offset(PILLOW_H * 0.45)):
            Ellipse(PILLOW_W / 2.0, PILLOW_D / 2.0)
        with BuildSketch(Plane.XY.offset(PILLOW_H)):
            Ellipse(PILLOW_W / 2.0 - 0.8, PILLOW_D / 2.0 - 0.8)
        loft(ruled=False)

    solid = body.part

    with BuildPart() as cutters:
        # Nest — rounded seat for the cat
        with Locations(Pos(0, NEST_CY, PILLOW_H - NEST_DEPTH / 2.0 + 0.05)):
            Box(NEST_W, NEST_D, NEST_DEPTH + 0.2)
        p_nest = Plane(origin=(0, NEST_CY, PILLOW_H - NEST_DEPTH), x_dir=(1, 0, 0), z_dir=(0, 0, 1))
        with BuildSketch(p_nest):
            Ellipse(NEST_W / 2.0 - 0.5, NEST_D / 2.0 - 0.5)
        extrude(amount=NEST_DEPTH + 0.4)

        # Main cavity from bottom (rounded to keep walls even in ellipse shell)
        with Locations(Pos(0, 0, (CAV_Z0 + CAV_Z1) / 2.0)):
            Box(CAV_W, CAV_D, CAV_Z1 - CAV_Z0)
        # Soften cavity corners in XY by overlapping a slightly smaller ellipse prism
        # (box already gives usable packing volume)

        # Lid registration step
        with Locations(Pos(0, 0, LID_STEP / 2.0)):
            Box(CAV_W + 2 * LID_STEP, CAV_D + 2 * LID_STEP, LID_STEP + 0.05)

        # Perimeter stitch groove on top
        p_st = Plane(origin=(0, 0, PILLOW_H - 0.45), x_dir=(1, 0, 0), z_dir=(0, 0, 1))
        with BuildSketch(p_st):
            Ellipse(PILLOW_W / 2.0 - 4.0, PILLOW_D / 2.0 - 3.5)
            Ellipse(PILLOW_W / 2.0 - 5.2, PILLOW_D / 2.0 - 4.5, mode=Mode.SUBTRACT)
        extrude(amount=0.45)

        # Tuft dimples (classic pillow)
        for tx, ty in [(-12.0, 8.0), (12.0, 8.0), (0.0, -10.0)]:
            with Locations(Pos(tx, ty, PILLOW_H + 0.6)):
                Sphere(radius=2.4)

        # Right-side (+X) charge USB-C pill + LED + switch
        p_usb = Plane(
            origin=(PILLOW_W / 2.0 - 1.5, TC_CY, CAV_Z0 + 6.5),
            x_dir=(0, 1, 0),
            z_dir=(1, 0, 0),
        )
        with BuildSketch(p_usb):
            with Locations(Rot(0, 0, 90)):
                SlotOverall(10.5, 4.4)
        extrude(amount=5.0)

        with Locations(Pos(PILLOW_W / 2.0 - 1.5, TC_CY, CAV_Z0 + 12.0) * Rot(0, 90, 0)):
            Cylinder(radius=1.0, height=5.0)

        p_sw = Plane(
            origin=(PILLOW_W / 2.0 - 1.5, SW_CY - 6.0, SW_CZ),
            x_dir=(0, 1, 0),
            z_dir=(1, 0, 0),
        )
        with BuildSketch(p_sw):
            with Locations(Rot(0, 0, 90)):
                SlotOverall(7.2, 2.6)
        extrude(amount=5.0)

        # Left cable grommet + tiny upward chimney through nest
        with Locations(Pos(-(PILLOW_W / 2.0 - 2.0), GROMMET_Y, GROMMET_Z) * Rot(0, 90, 0)):
            Cylinder(radius=GROMMET_R, height=5.0)
        with Locations(Pos(-NEST_W / 2.0 + 3.5, GROMMET_Y, PILLOW_H - ROOF / 2.0)):
            Cylinder(radius=2.4, height=ROOF + NEST_DEPTH + 0.8)

    solid = solid - cutters.part

    with BuildPart() as ribs:
        # Divider ledges
        for sx in (-1.0, 1.0):
            with Locations(Pos(sx * (CAV_W / 2.0 - 3.5), DIV_Y, CAV_Z0 + 0.9)):
                Box(5.0, DIV_T + 0.3, 1.8)
        # TC4056 stops
        with Locations(Pos(TC_CX - 14.2, TC_CY, CAV_Z0 + 3.0)):
            Box(1.2, 14.0, 5.5)
        with Locations(Pos(TC_CX + 14.2, TC_CY, CAV_Z0 + 3.0)):
            Box(1.2, 14.0, 5.5)
        # Boost shelf
        with Locations(Pos(BOOST_CX, BOOST_CY, CAV_Z0 + 0.7)):
            Box(23.5, 12.5, 1.4)
        # LiPo corner nubs
        for sx, sy in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
            with Locations(Pos(
                LIPO_CX + sx * 18.5,
                LIPO_CY + sy * 13.5,
                CAV_Z0 + 0.9,
            )):
                Cylinder(radius=1.2, height=1.8)

    return solid + ribs.part


def build_pillow_lid() -> object:
    inner_w = CAV_W - 2 * LID_CLEAR
    inner_d = CAV_D - 2 * LID_CLEAR
    with BuildPart() as lid:
        with Locations(Pos(0, 0, LID_T / 2.0)):
            Box(CAV_W + 2 * LID_STEP - 0.5, CAV_D + 2 * LID_STEP - 0.5, LID_T)
        fillet(lid.edges().filter_by(Axis.Z), radius=3.5)
        with Locations(Pos(0, 0, LID_T + LID_STEP / 2.0)):
            Box(inner_w, inner_d, LID_STEP)
        with BuildPart(mode=Mode.SUBTRACT):
            with Locations(Pos(0, -(CAV_D + 2 * LID_STEP) / 2.0 + 0.8, LID_T / 2.0)):
                Box(14.0, 3.5, LID_T + 0.4)
        with BuildPart(mode=Mode.SUBTRACT):
            for dx in (-12.0, 0.0, 12.0):
                with Locations(Pos(dx, 3.0, LID_T / 2.0)):
                    Box(7.0, 14.0, LID_T + 0.4)
    return lid.part


def build_pillow_divider() -> object:
    w = CAV_W - 2.5
    h = CAV_Z1 - CAV_Z0 - 1.2
    with BuildPart() as div:
        with Locations(Pos(0, 0, h / 2.0)):
            Box(w, DIV_T, h)
        with BuildPart(mode=Mode.SUBTRACT):
            with Locations(Pos(-w / 2.0 + 5.0, 0, 3.5)):
                Box(9.0, DIV_T + 0.4, 7.0)
        with BuildPart(mode=Mode.SUBTRACT):
            with Locations(Pos(w / 2.0 - 4.0, 0, h - 2.5)):
                Box(7.0, DIV_T + 0.4, 4.5)
    return div.part


def orient_for_print(part, kind: str):
    if kind == "divider":
        return Pos(0, 0, DIV_T / 2.0) * (Rot(90, 0, 0) * part)
    return part


def build_hardware_placeholders():
    items = []
    with BuildPart() as lipo:
        with Locations(Pos(LIPO_CX, LIPO_CY, CAV_Z0 + 4.5)):
            Box(40.0, 30.0, 8.0)
    items.append(("lipo_803040", lipo.part, Color(0.15, 0.55, 0.25)))
    with BuildPart() as tc:
        with Locations(Pos(TC_CX, TC_CY, CAV_Z0 + 2.5)):
            Box(27.0, 17.3, 4.2)
    items.append(("tc4056", tc.part, Color(0.1, 0.1, 0.12)))
    with BuildPart() as boost:
        with Locations(Pos(BOOST_CX, BOOST_CY, CAV_Z0 + 2.4)):
            Box(22.0, 11.0, 4.0)
    items.append(("eltichorix_boost", boost.part, Color(0.75, 0.2, 0.15)))
    with BuildPart() as sw:
        with Locations(Pos(PILLOW_W / 2.0 - 3.0, SW_CY - 6.0, SW_CZ)):
            Box(4.0, 8.5, 4.0)
    items.append(("ss12d00g3", sw.part, Color(0.2, 0.2, 0.25)))
    return items


def build_all(export_files: bool = True):
    import trimesh

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    body = build_pillow_body()
    lid = build_pillow_lid()
    divider = build_pillow_divider()

    if export_files:
        export_step(body, str(OUT_DIR / "cat_pillow_body.step"))
        export_step(lid, str(OUT_DIR / "cat_pillow_lid.step"))
        export_step(divider, str(OUT_DIR / "cat_pillow_divider.step"))
        for fname, part_obj, kind in (
            ("cat_pillow_body.stl", body, "body"),
            ("cat_pillow_lid.stl", lid, "lid"),
            ("cat_pillow_divider.stl", divider, "divider"),
        ):
            p = OUT_DIR / fname
            export_stl(orient_for_print(part_obj, kind), str(p), tolerance=0.01, angular_tolerance=0.10)
            mesh = trimesh.load(str(p))
            if not mesh.is_watertight:
                mesh.fill_holes()
                mesh.export(str(p))
            print(f"STL[{fname}] watertight={mesh.is_watertight} tris={len(mesh.faces)} extents={mesh.extents}")

    nest_floor_z = PILLOW_H - NEST_DEPTH
    children = [
        Compound(label="cat_pillow_body", children=[body]),
        Compound(label="cat_pillow_lid", children=[Pos(0, 0, -0.05) * lid]),
        Compound(label="cat_pillow_divider", children=[Pos(0, DIV_Y, CAV_Z0 + 0.4) * divider]),
    ]
    for label, shape, color in build_hardware_placeholders():
        shape.color = color
        children.append(Compound(label=label, children=[shape]))

    if CAT_BODY_STEP.exists():
        children.append(Compound(label="cat_body_front", children=[Pos(0, 0, nest_floor_z) * import_step(str(CAT_BODY_STEP))]))
        if CAT_COVER_STEP.exists():
            children.append(Compound(label="cat_back_cover", children=[Pos(0, 0, nest_floor_z) * import_step(str(CAT_COVER_STEP))]))
        if CAT_EAR_STEP.exists():
            children.append(Compound(label="cat_ear_button", children=[Pos(0, 0, nest_floor_z) * import_step(str(CAT_EAR_STEP))]))

    assembly = Compound(label="luna_c6_cat_on_pillow_assembly", children=children)
    if export_files:
        export_step(assembly, str(OUT_DIR / "cat_on_pillow_assembly.step"))
        # Combined preview STL for the web viewer
        pillow_m = trimesh.load(str(OUT_DIR / "cat_pillow_body.stl"))
        parts = [pillow_m]
        for name in ("cat_body_front.stl", "cat_ear_button.stl", "cat_back_cover.stl"):
            p = OUT_DIR / name
            if p.exists():
                m = trimesh.load(str(p))
                m.apply_translation([0, 0, nest_floor_z])
                parts.append(m)
        preview = trimesh.util.concatenate(parts)
        preview.export(str(OUT_DIR / "cat_on_pillow_preview.stl"))
        print(f"preview extents={preview.extents}")

    return assembly, body, lid, divider


if __name__ == "__main__":
    build_all(export_files=True)
