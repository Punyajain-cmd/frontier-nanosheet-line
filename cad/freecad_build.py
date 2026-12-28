"""Build the machine solids in FreeCAD and export editable STEP files.

Run with:
    "C:\\Program Files\\FreeCAD 1.0\\bin\\freecadcmd.exe" cad\\freecad_build.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import FreeCAD
import Part

from frontier import package
from frontier.manufacture import WAFER_DIAMETER_MM, WAFER_THICKNESS_MM, crystal_plan, distillation_plan, siemens_plan
from frontier.source import ellipsoid, rim_radius_m

OUT = ROOT / "output" / "cad"
WAFER_R = WAFER_DIAMETER_MM / 2.0


def box(name, x, y, z, dx, dy, dz):
    shape = Part.makeBox(dx, dy, dz, FreeCAD.Vector(x, y, z))
    return name, shape


def cyl(name, x, y, z, radius, height, axis="z"):
    direction = {"z": FreeCAD.Vector(0, 0, 1), "y": FreeCAD.Vector(0, 1, 0), "x": FreeCAD.Vector(1, 0, 0)}[axis]
    shape = Part.makeCylinder(radius, height, FreeCAD.Vector(x, y, z), direction)
    return name, shape


def shell_box(name, x, y, z, dx, dy, dz, wall):
    outer = Part.makeBox(dx, dy, dz, FreeCAD.Vector(x, y, z))
    inner = Part.makeBox(
        dx - 2 * wall,
        dy - 2 * wall,
        dz - 2 * wall,
        FreeCAD.Vector(x + wall, y + wall, z + wall),
    )
    return name, outer.cut(inner)


def tube(name, x, y, z, r_outer, r_inner, height):
    outer = Part.makeCylinder(r_outer, height, FreeCAD.Vector(x, y, z))
    inner = Part.makeCylinder(r_inner, height + 2.0, FreeCAD.Vector(x, y, z - 1.0))
    return name, outer.cut(inner)


def export(name, parts):
    doc = FreeCAD.newDocument(name)
    objects = []
    for part_name, shape in parts:
        obj = doc.addObject("Part::Feature", part_name)
        obj.Shape = shape
        objects.append(obj)
    doc.recompute()
    path = OUT / f"{name}.step"
    Part.export(objects, str(path))
    FreeCAD.closeDocument(doc.Name)
    print(f"wrote {path} ({len(objects)} solids)")


def _ellipsoid_shell(a, b, thickness):
    outer = Part.makeSphere(b)
    scale = FreeCAD.Matrix()
    scale.A33 = a / b
    outer = outer.transformGeometry(scale)
    inner_b = b - thickness
    inner_a = a - thickness
    inner = Part.makeSphere(inner_b)
    inner_scale = FreeCAD.Matrix()
    inner_scale.A33 = inner_a / inner_b
    inner = inner.transformGeometry(inner_scale)
    return outer.cut(inner)


def _collector():
    shape = ellipsoid()
    a = shape["a"] * 1000.0
    b = shape["b"] * 1000.0
    c = shape["c"] * 1000.0
    shell = _ellipsoid_shell(a, b, 8.0)
    shell.translate(FreeCAD.Vector(0, 0, c))
    # Keep the bowl behind the plasma. Plasma focus is z = 0.
    cutter = Part.makeBox(2 * a, 2 * a, 2 * a, FreeCAD.Vector(-a, -a, 0))
    bowl = shell.cut(cutter)
    jacket = _ellipsoid_shell(a + 12.0, b + 12.0, 6.0)
    jacket.translate(FreeCAD.Vector(0, 0, c))
    jacket = jacket.cut(cutter)
    rim = rim_radius_m() * 1000.0
    return [
        ("collector", bowl),
        ("cooling_jacket", jacket),
        cyl("rim_aperture", 0, 0, 0, rim, 8),
        cyl("plasma_focus", 0, 0, -0.67, 0.67, 1.34),
        cyl("intermediate_focus", 0, 0, 2 * c, 20, 8),
    ]


def _package():
    sub = package.SUBSTRATE_MM
    die = package.DIE_MM
    z = 0.4
    parts = [box("substrate", -sub / 2, -sub / 2, z, sub, sub, package.SUBSTRATE_THICK_MM)]
    side = int(round(package.ball_count() ** 0.5))
    start = -(side - 1) * package.BALL_PITCH_MM / 2
    balls = [
        Part.makeSphere(0.25, FreeCAD.Vector(start + i * package.BALL_PITCH_MM, start + j * package.BALL_PITCH_MM, 0.25))
        for i in range(side)
        for j in range(side)
    ]
    parts.append(("solder_balls", Part.makeCompound(balls)))
    top = z + package.SUBSTRATE_THICK_MM
    gap = package.BUMP_HEIGHT_UM / 1000.0
    parts.append(box("underfill", -die / 2, -die / 2, top, die, die, gap))
    parts.append(box("die", -die / 2, -die / 2, top + gap, die, die, WAFER_THICKNESS_MM))
    tim_z = top + gap + WAFER_THICKNESS_MM
    tim = package.TIM_UM / 1000.0
    parts.append(box("interface_material", -die / 2, -die / 2, tim_z, die, die, tim))
    lid = sub - 1.0
    parts.append(box("copper_lid", -lid / 2, -lid / 2, tim_z + tim, lid, lid, package.LID_THICK_MM))
    return parts


def _cold_plate():
    size = package.PLATE_MM
    base = package.PLATE_BASE_MM
    ch = package.CHANNEL_MM
    body = Part.makeBox(size, size, base + ch + base, FreeCAD.Vector(0, 0, 0))
    pitch = size / package.CHANNEL_COUNT
    for i in range(package.CHANNEL_COUNT):
        x = pitch * (i + 0.5) - ch / 2
        body = body.cut(Part.makeBox(ch, size + 2.0, ch, FreeCAD.Vector(x, -1.0, base)))
    return [
        ("channel_plate", body),
        box("inlet_manifold", 0, -4.0, 0, size, 4.0, base + ch + base),
        box("outlet_manifold", 0, size, 0, size, 4.0, base + ch + base),
    ]


def machines():
    crystal = crystal_plan()
    siemens = siemens_plan(crystal["charge_kg"])
    leg = siemens["length_m"] * 1000.0 / 2.0
    column = distillation_plan()
    column_h = column["height_mm"]
    column_outer = column["outer_mm"] / 2.0
    column_inner = column["inner_mm"] / 2.0
    crucible_r = crystal["crucible_mm"] / 2.0
    return {
        "arc_furnace": [
            tube("shell", 0, 0, 0, 280, 220, 700),
            cyl("hearth", 0, 0, 40, 200, 80),
            cyl("electrode_1", -70, 0, 400, 25, 500),
            cyl("electrode_2", 0, 0, 400, 25, 500),
            cyl("electrode_3", 70, 0, 400, 25, 500),
            box("tap", 200, -40, 40, 120, 80, 60),
        ],
        "tcs_reactor": [
            tube("fluidized_bed", 0, 0, 0, 160, 140, 900),
            cyl("distributor", 0, 0, 40, 140, 20),
            cyl("gas_inlet", 0, 0, -80, 30, 80),
            cyl("gas_outlet", 0, 0, 900, 40, 80),
        ],
        "distillation_column": [
            tube("column", 0, 0, 0, column_outer, column_inner, column_h),
            cyl("reboiler", 0, 0, -300, column_outer + 20.0, 300),
            cyl("condenser", 0, 0, column_h, column_outer + 10.0, 250),
            box("feed", column_outer, -20, column_h / 2.0, column_outer * 2.0, 40, 40),
        ],
        "siemens_reactor": [
            tube("bell", 0, 0, 0, 220, 200, leg + 250),
            cyl("baseplate", 0, 0, -30, 240, 30),
            cyl("rod_leg_a", -40, 0, 40, 25, leg),
            cyl("rod_leg_b", 40, 0, 40, 25, leg),
            box("rod_bridge", -40, -25, 40 + leg, 80, 50, 50),
            cyl("electrode_a", -40, 0, -30, 12, 70),
            cyl("electrode_b", 40, 0, -30, 12, 70),
        ],
        "crystal_puller": [
            tube("chamber", 0, 0, 0, 280, 260, 1400),
            cyl("crucible", 0, 0, 80, crucible_r, 180),
            tube("graphite_heater", 0, 0, 60, crucible_r + 25, crucible_r + 8, 220),
            cyl("pull_rod", 0, 0, 700, 8, 600),
            cyl("seed", 0, 0, 640, 2.5, 60),
        ],
        "wire_saw": [
            box("frame", 0, 0, 0, 700, 400, 40),
            cyl("guide_left", 80, 200, 40, 30, 180),
            cyl("guide_right", 620, 200, 40, 30, 180),
            box("wire", 80, 196, 200, 540, 8, 2),
            box("crystal_mount", 280, 140, 40, 140, 120, 40),
        ],
        "oxidation_furnace": [
            tube("quartz_tube", 0, 0, 0, 95, 85, 900),
            tube("heater", 0, 0, 200, 130, 100, 500),
            box("boat", -20, -60, 40, 40, 120, 8),
            cyl("wafer", 0, 0, 48, WAFER_R, 1),
        ],
        "wafer_bonder": [
            tube("chamber", 0, 0, 0, 160, 145, 220),
            cyl("lower_chuck", 0, 0, 30, 90, 20),
            cyl("upper_chuck", 0, 0, 120, 90, 20),
            cyl("wafer", 0, 0, 50, WAFER_R, 1),
        ],
        "wafer_grinder": [
            box("base", 0, 0, 0, 500, 400, 40),
            cyl("chuck", 180, 200, 40, 90, 25),
            cyl("wheel", 320, 200, 80, 100, 20),
            cyl("spindle", 320, 200, 100, 20, 160),
        ],
        "cmp_polisher": [
            cyl("platen", 0, 0, 0, 220, 30),
            cyl("pad", 0, 0, 30, 210, 2),
            cyl("head", 70, 0, 40, 85, 25),
            cyl("wafer", 70, 0, 38, WAFER_R, 1),
            box("slurry_arm", -20, 180, 40, 40, 80, 15),
        ],
        "wet_bench": [
            box("deck", 0, 0, 0, 900, 400, 30),
            box("tank_clean", 40, 60, 30, 240, 280, 220),
            box("tank_hf", 320, 60, 30, 240, 280, 220),
            box("tank_rinse", 600, 60, 30, 240, 280, 220),
        ],
        "epitaxy_reactor": [
            tube("chamber", 0, 0, 0, 180, 160, 280),
            cyl("susceptor", 0, 0, 40, 100, 15),
            cyl("wafer", 0, 0, 55, WAFER_R, 1),
            cyl("gas_inlet", 0, 0, 280, 25, 60),
            box("load_lock", 180, -60, 40, 160, 120, 80),
        ],
        "dielectric_cvd": [
            tube("chamber", 0, 0, 0, 180, 160, 260),
            cyl("showerhead", 0, 0, 180, 120, 20),
            cyl("heater_chuck", 0, 0, 40, 100, 20),
            cyl("wafer", 0, 0, 60, WAFER_R, 1),
        ],
        "ald_reactor": [
            tube("chamber", 0, 0, 0, 160, 145, 180),
            cyl("chuck", 0, 0, 30, 100, 15),
            cyl("wafer", 0, 0, 45, WAFER_R, 1),
            cyl("precursor_line", 160, 0, 90, 8, 80, "x"),
            cyl("oxidant_line", -240, 0, 90, 8, 80, "x"),
        ],
        "plasma_etch": [
            tube("chamber", 0, 0, 0, 190, 170, 300),
            cyl("lower_electrode", 0, 0, 40, 100, 20),
            cyl("wafer", 0, 0, 60, WAFER_R, 1),
            tube("coil", 0, 0, 220, 150, 140, 40),
        ],
        "euv_scanner": [
            shell_box("vacuum_vessel", 0, 0, 0, 900, 700, 1600, 20),
            box("wafer_stage", 250, 200, 80, 220, 220, 40),
            cyl("wafer", 360, 310, 120, WAFER_R, 1),
            box("reticle_stage", 250, 200, 1400, 280, 240, 40),
            box("reticle", 300, 240, 1440, 132, 104, 6),
            box("projection_column", 300, 220, 400, 200, 180, 900),
            cyl("source_flange", 0, 350, 1200, 60, 40, "x"),
            box("source_interface", -180, 290, 1140, 180, 120, 120),
        ],
        "resist_track": [
            box("deck", 0, 0, 0, 1200, 500, 40),
            cyl("coat_bowl", 200, 250, 40, 110, 40),
            box("bake_plate", 450, 140, 40, 200, 220, 15),
            cyl("develop_bowl", 900, 250, 40, 110, 40),
        ],
        "tungsten_cvd": [
            tube("chamber", 0, 0, 0, 180, 160, 260),
            cyl("chuck", 0, 0, 40, 100, 20),
            cyl("wafer", 0, 0, 60, WAFER_R, 1),
            cyl("gas_inlet", 0, 0, 260, 20, 50),
        ],
        "sputter_tool": [
            tube("chamber", 0, 0, 0, 220, 200, 320),
            cyl("platen", 0, 0, 40, 100, 20),
            cyl("wafer", 0, 0, 60, WAFER_R, 1),
            cyl("target_copper_seed", -80, 0, 220, 40, 12),
            cyl("target_aluminum", 0, 0, 220, 40, 12),
            cyl("target_molybdenum", 80, 0, 220, 40, 12),
        ],
        "copper_plating_cell": [
            box("tank", 0, 0, 0, 400, 300, 250),
            box("anode", 40, 40, 40, 20, 220, 160),
            cyl("wafer_holder", 260, 150, 40, 90, 15),
            cyl("wafer", 260, 150, 55, WAFER_R, 1),
        ],
        "ellipsometer": [
            box("base", 0, 0, 0, 500, 300, 30),
            cyl("stage", 250, 150, 30, 90, 15),
            cyl("source_arm", 80, 150, 80, 15, 160, "x"),
            cyl("detector_arm", 260, 150, 80, 15, 160, "x"),
        ],
        "cd_sem": [
            tube("chamber", 0, 0, 0, 180, 160, 200),
            cyl("stage", 0, 0, 30, 100, 20),
            cyl("column", 0, 0, 200, 40, 400),
        ],
        "overlay_tool": [
            box("base", 0, 0, 0, 600, 400, 40),
            cyl("stage", 300, 200, 40, 100, 20),
            cyl("objective", 300, 200, 180, 25, 80),
            box("illuminator", 80, 160, 200, 80, 80, 60),
        ],
        "ebeam_mask_writer": [
            tube("chamber", 0, 0, 0, 200, 180, 180),
            box("stage", -80, -80, 30, 160, 160, 25),
            box("mask_blank", -76, -76, 55, 152, 152, 6),
            cyl("column", 0, 0, 180, 35, 500),
        ],
        "source_collector": _collector(),
        "actinic_mask_inspector": [
            tube("chamber", 0, 0, 0, 200, 180, 220),
            box("mask_stage", -80, -80, 40, 160, 160, 20),
            box("mask", -76, -76, 60, 152, 152, 6),
            cyl("euv_inlet", -200, 0, 140, 30, 40, "x"),
            cyl("detector", 0, 0, 220, 25, 80),
        ],
        "probe_station": [
            box("base", 0, 0, 0, 500, 400, 30),
            cyl("chuck", 250, 200, 30, 90, 20),
            box("probe_arm", 40, 180, 60, 160, 20, 15),
            cyl("microscope", 250, 200, 120, 20, 180),
        ],
        "dicing_saw": [
            box("base", 0, 0, 0, 600, 450, 40),
            cyl("chuck", 250, 225, 40, 100, 25),
            cyl("wafer", 250, 225, 65, WAFER_R, 1),
            cyl("blade", 250, 225, 96, 30, 0.5, "y"),
            cyl("spindle", 250, 226, 96, 15, 140, "y"),
            box("column", 220, 366, 40, 60, 50, 200),
        ],
        "flip_chip_bonder": [
            box("base", 0, 0, 0, 600, 400, 40),
            box("substrate_stage", 200, 120, 40, 200, 160, 30),
            box("substrate", 292.5, 192.5, 70, package.SUBSTRATE_MM, package.SUBSTRATE_MM, package.SUBSTRATE_THICK_MM),
            box("bond_head", 280, 180, 110, 40, 40, 120),
            box("gantry", 100, 170, 230, 400, 60, 40),
        ],
        "reflow_oven": [
            shell_box("tunnel", 0, 0, 0, 1600, 400, 300, 20),
            box("conveyor", -100, 100, 60, 1800, 200, 10),
            box("preheat_zone", 100, 80, 200, 400, 240, 30),
            box("reflow_zone", 600, 80, 200, 400, 240, 30),
            box("cooling_zone", 1100, 80, 200, 400, 240, 30),
        ],
        "underfill_dispenser": [
            box("base", 0, 0, 0, 500, 400, 40),
            box("heated_stage", 150, 120, 40, 200, 160, 25),
            cyl("syringe", 250, 200, 120, 12, 120),
            cyl("needle", 250, 200, 90, 1, 30),
            box("gantry", 80, 180, 240, 340, 40, 30),
        ],
        "final_tester": [
            box("handler", 0, 0, 0, 900, 700, 600),
            box("test_head", 250, 150, 600, 400, 400, 250),
            box("socket", 430, 330, 590, 40, 40, 10),
            box("load_tray", -250, 200, 300, 250, 300, 20),
        ],
        "chip_package": _package(),
        "cold_plate": _cold_plate(),
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    built = machines()
    for name, parts in built.items():
        export(name, parts)
    index = OUT / "INDEX.txt"
    index.write_text(
        "Editable STEP models, millimetres, exported from FreeCAD.\n"
        "Each file is one machine. Each named solid is a separate body.\n"
        "Tubes are hollow. source_collector.step is the ellipsoid collector and its cooling jacket.\n"
        "actinic_mask_inspector.step inspects the mask multilayer at 13.5 nm.\n"
        "chip_package.step and cold_plate.step are the packaged die and its cooler.\n"
        "The dicing blade is drawn 0.5 mm thick so it stays visible; the process blade is 30 um.\n"
        f"Wafer diameter {WAFER_DIAMETER_MM:.0f} mm.\n\n"
        + "\n".join(f"{name}.step" for name in built)
        + "\n",
        encoding="utf-8",
    )
    print(f"wrote {index}")
    print(f"{len(built)} STEP files")


main()
