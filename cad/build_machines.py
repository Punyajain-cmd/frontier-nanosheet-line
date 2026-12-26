"""Write one editable STEP file per machine on the line.

    python -m cad.build_machines

Dimensions come from frontier.manufacture. Tubes are an outer cylinder plus a
named bore solid; subtract the bore in CAD. The collector is source_collector.step.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cad.step_export import StepAssembly
from frontier.manufacture import (
    COLUMN_PATH_M,
    WAFER_DIAMETER_MM,
    crystal_plan,
    puller_radiated_kw,
    siemens_plan,
)

OUT = ROOT / "output" / "cad"


def arc_furnace() -> StepAssembly:
    # Charge is a few kilograms. A 400 mm hearth holds that charge with room
    # for the carbon bed. Three electrodes.
    m = StepAssembly("arc_furnace")
    m.tube("shell", (0, 0, 0), 280, 220, 700)
    m.cylinder("hearth", (0, 0, 40), 200, 80)
    for i, x in enumerate((-70, 0, 70)):
        m.cylinder(f"electrode_{i+1}", (x, 0, 400), 25, 500)
    m.box("tap", (200, -40, 40), (120, 80, 60))
    return m


def tcs_reactor() -> StepAssembly:
    m = StepAssembly("tcs_reactor")
    m.tube("fluidized_bed", (0, 0, 0), 160, 140, 900)
    m.cylinder("distributor", (0, 0, 40), 140, 20)
    m.cylinder("gas_inlet", (0, 0, -80), 30, 80)
    m.cylinder("gas_outlet", (0, 0, 900), 40, 80)
    return m


def distillation() -> StepAssembly:
    from frontier.manufacture import distillation_plan

    plan = distillation_plan()
    height = plan["height_mm"]
    outer = plan["outer_mm"] / 2.0
    inner = plan["inner_mm"] / 2.0
    m = StepAssembly("distillation_column")
    m.tube("column", (0, 0, 0), outer, inner, height)
    m.cylinder("reboiler", (0, 0, -300), outer + 20.0, 300)
    m.cylinder("condenser", (0, 0, height), outer + 10.0, 250)
    m.box("feed", (outer, -20, height / 2.0), (outer * 2.0, 40, 40))
    return m


def siemens() -> StepAssembly:
    plan = siemens_plan(crystal_plan()["charge_kg"])
    leg = plan["length_m"] * 1000.0 / 2.0
    m = StepAssembly("siemens_reactor")
    m.tube("bell", (0, 0, 0), 220, 200, leg + 250)
    m.cylinder("baseplate", (0, 0, -30), 240, 30)
    m.cylinder("rod_leg_a", (-40, 0, 40), 4, leg)
    m.cylinder("rod_leg_b", (40, 0, 40), 4, leg)
    m.box("rod_bridge", (-40, -4, 40 + leg), (80, 8, 8))
    m.cylinder("electrode_a", (-40, 0, -30), 12, 70)
    m.cylinder("electrode_b", (40, 0, -30), 12, 70)
    return m


def puller() -> StepAssembly:
    crystal = crystal_plan()
    m = StepAssembly("crystal_puller")
    m.tube("chamber", (0, 0, 0), 280, 260, 1400)
    m.cylinder("crucible", (0, 0, 80), crystal["crucible_mm"] / 2.0, 180)
    m.cylinder("graphite_heater", (0, 0, 60), crystal["crucible_mm"] / 2.0 + 25, 220)
    m.cylinder("pull_rod", (0, 0, 700), 8, 600)
    m.cylinder("seed", (0, 0, 640), 2.5, 60)
    return m


def wire_saw() -> StepAssembly:
    m = StepAssembly("wire_saw")
    m.box("frame", (0, 0, 0), (700, 400, 40))
    m.cylinder("guide_left", (80, 200, 40), 30, 180)
    m.cylinder("guide_right", (620, 200, 40), 30, 180)
    m.box("wire", (80, 196, 200), (540, 8, 2))
    m.box("crystal_mount", (280, 140, 40), (140, 120, 40))
    return m


def furnace() -> StepAssembly:
    # Tube ID clears a 150 mm wafer. Hot zone holds a short boat.
    m = StepAssembly("oxidation_furnace")
    m.tube("quartz_tube", (0, 0, 0), 95, 85, 900)
    m.tube("heater", (0, 0, 200), 130, 100, 500)
    m.box("boat", (-20, -60, 40), (40, 120, 8))
    m.cylinder("wafer_in_boat", (0, 0, 48), WAFER_DIAMETER_MM / 2.0, 1)
    return m


def bonder() -> StepAssembly:
    m = StepAssembly("wafer_bonder")
    m.tube("chamber", (0, 0, 0), 160, 145, 220)
    m.cylinder("lower_chuck", (0, 0, 30), 90, 20)
    m.cylinder("upper_chuck", (0, 0, 120), 90, 20)
    m.cylinder("wafer", (0, 0, 50), WAFER_DIAMETER_MM / 2.0, 1)
    return m


def grinder() -> StepAssembly:
    m = StepAssembly("wafer_grinder")
    m.box("base", (0, 0, 0), (500, 400, 40))
    m.cylinder("chuck", (180, 200, 40), 90, 25)
    m.cylinder("wheel", (320, 200, 80), 100, 20)
    m.cylinder("spindle", (320, 200, 100), 20, 160)
    return m


def polisher() -> StepAssembly:
    m = StepAssembly("cmp_polisher")
    m.cylinder("platen", (0, 0, 0), 220, 30)
    m.cylinder("pad", (0, 0, 30), 210, 2)
    m.cylinder("head", (70, 0, 40), 85, 25)
    m.cylinder("wafer", (70, 0, 38), WAFER_DIAMETER_MM / 2.0, 1)
    m.box("slurry_arm", (-20, 180, 40), (40, 80, 15))
    return m


def wet_bench() -> StepAssembly:
    m = StepAssembly("wet_bench")
    m.box("deck", (0, 0, 0), (900, 400, 30))
    for i, name in enumerate(("clean", "hf", "rinse")):
        m.box(f"tank_{name}", (40 + i * 280, 60, 30), (240, 280, 220))
    return m


def epi() -> StepAssembly:
    m = StepAssembly("epitaxy_reactor")
    m.tube("chamber", (0, 0, 0), 180, 160, 280)
    m.cylinder("susceptor", (0, 0, 40), 100, 15)
    m.cylinder("wafer", (0, 0, 55), WAFER_DIAMETER_MM / 2.0, 1)
    m.cylinder("gas_inlet", (0, 0, 280), 25, 60)
    m.box("load_lock", (180, -60, 40), (160, 120, 80))
    return m


def cvd() -> StepAssembly:
    m = StepAssembly("dielectric_cvd")
    m.tube("chamber", (0, 0, 0), 180, 160, 260)
    m.cylinder("showerhead", (0, 0, 180), 120, 20)
    m.cylinder("heater_chuck", (0, 0, 40), 100, 20)
    m.cylinder("wafer", (0, 0, 60), WAFER_DIAMETER_MM / 2.0, 1)
    return m


def ald() -> StepAssembly:
    m = StepAssembly("ald_reactor")
    m.tube("chamber", (0, 0, 0), 160, 145, 180)
    m.cylinder("chuck", (0, 0, 30), 100, 15)
    m.cylinder("wafer", (0, 0, 45), WAFER_DIAMETER_MM / 2.0, 1)
    m.cylinder("precursor_line", (160, 0, 90), 8, 80, axis="x")
    m.cylinder("oxidant_line", (-240, 0, 90), 8, 80, axis="x")
    return m


def etch() -> StepAssembly:
    m = StepAssembly("plasma_etch")
    m.tube("chamber", (0, 0, 0), 190, 170, 300)
    m.cylinder("lower_electrode", (0, 0, 40), 100, 20)
    m.cylinder("wafer", (0, 0, 60), WAFER_DIAMETER_MM / 2.0, 1)
    m.tube("coil", (0, 0, 220), 150, 140, 40)
    return m


def scanner() -> StepAssembly:
    # Vessel folds a 5 m optical path. Stages sized to the 150 mm wafer and
    # the 4x reticle of a 26 x 33 mm field.
    m = StepAssembly("euv_scanner")
    m.box("vacuum_vessel", (0, 0, 0), (900, 700, 1600))
    m.box("wafer_stage", (250, 200, 80), (220, 220, 40))
    m.cylinder("wafer", (360, 310, 120), WAFER_DIAMETER_MM / 2.0, 1)
    m.box("reticle_stage", (250, 200, 1400), (280, 240, 40))
    m.box("reticle", (300, 240, 1440), (132, 104, 6))
    m.box("projection_column", (300, 220, 400), (200, 180, 900))
    m.cylinder("source_flange", (0, 350, 1200), 60, 40, axis="x")
    m.box("source_interface", (-180, 290, 1140), (180, 120, 120))
    return m


def track() -> StepAssembly:
    m = StepAssembly("resist_track")
    m.box("deck", (0, 0, 0), (1200, 500, 40))
    m.cylinder("coat_bowl", (200, 250, 40), 110, 40)
    m.box("bake_plate", (450, 140, 40), (200, 220, 15))
    m.cylinder("develop_bowl", (900, 250, 40), 110, 40)
    return m


def metal_cvd() -> StepAssembly:
    m = StepAssembly("tungsten_cvd")
    m.tube("chamber", (0, 0, 0), 180, 160, 260)
    m.cylinder("chuck", (0, 0, 40), 100, 20)
    m.cylinder("wafer", (0, 0, 60), WAFER_DIAMETER_MM / 2.0, 1)
    m.cylinder("gas_inlet", (0, 0, 260), 20, 50)
    return m


def sputter() -> StepAssembly:
    m = StepAssembly("sputter_tool")
    m.tube("chamber", (0, 0, 0), 220, 200, 320)
    m.cylinder("platen", (0, 0, 40), 100, 20)
    m.cylinder("wafer", (0, 0, 60), WAFER_DIAMETER_MM / 2.0, 1)
    for i, x in enumerate((-80, 0, 80)):
        m.cylinder(f"target_{i+1}", (x, 0, 220), 40, 12)
    return m


def plating() -> StepAssembly:
    m = StepAssembly("copper_plating_cell")
    m.box("tank", (0, 0, 0), (400, 300, 250))
    m.box("anode", (40, 40, 40), (20, 220, 160))
    m.cylinder("wafer_holder", (260, 150, 40), 90, 15)
    m.cylinder("wafer", (260, 150, 55), WAFER_DIAMETER_MM / 2.0, 1)
    return m


def ellipsometer() -> StepAssembly:
    m = StepAssembly("ellipsometer")
    m.box("base", (0, 0, 0), (500, 300, 30))
    m.cylinder("stage", (250, 150, 30), 90, 15)
    m.cylinder("source_arm", (80, 150, 80), 15, 160, axis="x")
    m.cylinder("detector_arm", (260, 150, 80), 15, 160, axis="x")
    return m


def cd_sem() -> StepAssembly:
    m = StepAssembly("cd_sem")
    m.tube("chamber", (0, 0, 0), 180, 160, 200)
    m.cylinder("stage", (0, 0, 30), 100, 20)
    m.cylinder("column", (0, 0, 200), 40, 400)
    return m


def overlay() -> StepAssembly:
    m = StepAssembly("overlay_tool")
    m.box("base", (0, 0, 0), (600, 400, 40))
    m.cylinder("stage", (300, 200, 40), 100, 20)
    m.cylinder("objective", (300, 200, 180), 25, 80)
    m.box("illuminator", (80, 160, 200), (80, 80, 60))
    return m


def ebeam() -> StepAssembly:
    m = StepAssembly("ebeam_mask_writer")
    m.tube("chamber", (0, 0, 0), 200, 180, 180)
    m.box("stage", (-80, -80, 30), (160, 160, 25))
    m.box("mask_blank", (-76, -76, 55), (152, 152, 6))
    m.cylinder("column", (0, 0, 180), 35, 500)
    return m


def probe() -> StepAssembly:
    m = StepAssembly("probe_station")
    m.box("base", (0, 0, 0), (500, 400, 30))
    m.cylinder("chuck", (250, 200, 30), 90, 20)
    m.box("probe_arm", (40, 180, 60), (160, 20, 15))
    m.cylinder("microscope", (250, 200, 120), 20, 180)
    return m


BUILDERS = [
    arc_furnace,
    tcs_reactor,
    distillation,
    siemens,
    puller,
    wire_saw,
    furnace,
    bonder,
    grinder,
    polisher,
    wet_bench,
    epi,
    cvd,
    ald,
    etch,
    scanner,
    track,
    metal_cvd,
    sputter,
    plating,
    ellipsometer,
    cd_sem,
    overlay,
    ebeam,
    probe,
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    index = []
    for builder in BUILDERS:
        model = builder()
        path = OUT / f"{model.name}.step"
        model.write(path)
        index.append(path.name)
        print(f"wrote {path}")
    crystal = crystal_plan()
    note = OUT / "INDEX.txt"
    note.write_text(
        "Editable STEP models, millimetres.\n"
        "Each file is one machine. Named solids are separate bodies.\n"
        "A solid named *_bore_to_subtract is the bore: subtract it from the outer cylinder.\n"
        f"Wafer diameter {WAFER_DIAMETER_MM:.0f} mm.\n"
        f"Puller crucible {crystal['crucible_mm']:.0f} mm, heater about {2 * puller_radiated_kw(crystal['crucible_mm']):.1f} kW.\n"
        f"Scanner optical path {COLUMN_PATH_M:.0f} m, folded in the vessel. Source model stops at the flange.\n\n"
        + "\n".join(index)
        + "\n",
        encoding="utf-8",
    )
    print(f"wrote {note}")
    print(f"{len(index)} machines")


if __name__ == "__main__":
    main()
