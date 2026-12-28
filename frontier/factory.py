"""Line throughput, die yield, plating, and the films left on one wafer.

Only steps whose time is already computed enter the throughput ledger.
Yield is swept over defect density, because this project has no measured
defect density of its own.
"""

from __future__ import annotations

import math

from frontier.interconnect import STACK
from frontier.manufacture import (
    BOX_NM,
    FIELD_Y_MM,
    SCAN_SPEED_M_S,
    SI_DENSITY,
    STACK_SI_NM,
    STACK_SIGE_NM,
    WAFER_DIAMETER_MM,
    crystal_plan,
    epitaxy_plan,
    fields_on_wafer,
    hfo2_cycles,
    oxidation_minutes,
    puller_radiated_kw,
    reduction_energy,
    siemens_plan,
)

FARADAY = 96485.33212
CU_MOLAR = 0.063546
CU_DENSITY = 8960.0
SIO2_DENSITY = 2200.0
HFO2_DENSITY = 9680.0
SIGE_DENSITY = 0.7 * 2330.0 + 0.3 * 5323.0
# Plating current density. A process choice inside the usual damascene range.
PLATE_A_M2 = 100.0
# Fraction of each metal level that is copper.
METAL_FILL = 0.5
BASE_MASKS = 14
LOT = 25
DUTY = 0.30
RATED_WPH = 150.0


def wafer_area() -> float:
    return math.pi * (WAFER_DIAMETER_MM / 2000.0) ** 2


def mask_count() -> int:
    """Fourteen masks for the three-level chip, plus a via and a trench per added level."""
    added = sum(1 for level in STACK if level.scale > 1.0)
    return BASE_MASKS + 2 * added


def poisson_yield(area_cm2: float, d0: float) -> float:
    return math.exp(-area_cm2 * d0)


def murphy_yield(area_cm2: float, d0: float) -> float:
    x = area_cm2 * d0
    if x == 0:
        return 1.0
    return ((1.0 - math.exp(-x)) / x) ** 2


def negative_binomial_yield(area_cm2: float, d0: float, cluster: float = 2.0) -> float:
    return (1.0 + area_cm2 * d0 / cluster) ** (-cluster)


def plating(thickness_m: float, current_density: float = PLATE_A_M2) -> dict:
    """Faraday's law for Cu2+ + 2e- -> Cu."""
    charge_per_m2 = thickness_m * CU_DENSITY / CU_MOLAR * 2.0 * FARADAY
    seconds = charge_per_m2 / current_density
    return {"seconds": seconds, "current_a": current_density * wafer_area(), "charge_c": charge_per_m2 * wafer_area()}


def films() -> list[tuple[str, float, float]]:
    """(film, thickness nm, mass in milligrams) left on one wafer."""
    area = wafer_area()
    _, _, hfo2 = hfo2_cycles()
    rows = [
        ("Buried oxide", BOX_NM, SIO2_DENSITY, 1.0),
        ("Silicon sheets", STACK_SI_NM, SI_DENSITY, 1.0),
        ("SiGe grown, later removed", STACK_SIGE_NM, SIGE_DENSITY, 1.0),
        ("Hafnium oxide, blanket equivalent", hfo2, HFO2_DENSITY, 1.0),
    ]
    copper_nm = sum(24.0 * level.scale for level in STACK)
    rows.append(("Copper in all metal levels", copper_nm, CU_DENSITY, METAL_FILL))
    return [(name, t, area * t * 1e-9 * rho * fill * 1e6) for name, t, rho, fill in rows]


def throughput() -> list[dict]:
    """Wafers per hour of each timed step, for one tool."""
    fields = fields_on_wafer()
    field_s = FIELD_Y_MM * 1e-3 / SCAN_SPEED_M_S
    # One layer takes the scanner's rated 24 s slot unless exposure needs longer.
    layer_s = max(fields * field_s / DUTY, 3600.0 / RATED_WPH)
    masks = mask_count()
    epi = epitaxy_plan()
    crystal = crystal_plan()
    siemens = siemens_plan(crystal["charge_kg"])
    copper_s = sum(plating(24e-9 * level.scale)["seconds"] for level in STACK)
    rows = [
        ("Siemens reactor", wafers_in_body() / siemens["hours"], f"{wafers_in_body()} wafers from one charge in {siemens['hours']:.0f} h"),
        ("Crystal puller", wafers_in_body() / (crystal["body_minutes"] / 60.0), "body pull for one crystal"),
        ("Oxidation furnace", LOT / (oxidation_minutes(1000, BOX_NM) / 60.0), f"{LOT}-wafer batch"),
        ("Epitaxy reactor", 60.0 / epi["stack_min_max"], "one wafer, stack growth"),
        ("EUV scanner", 3600.0 / (layer_s * masks), f"{masks} masks, 150 layers/h rated"),
        ("Copper plating cell", 3600.0 / copper_s, f"{len(STACK)} levels at {PLATE_A_M2/10:.0f} mA/cm2"),
    ]
    return [{"tool": tool, "wph": wph, "basis": basis} for tool, wph, basis in rows]


def wafers_in_body() -> int:
    from frontier.manufacture import KERF_MM, WAFER_THICKNESS_MM

    return int((crystal_plan()["body_mm"] - 20.0) // (WAFER_THICKNESS_MM + KERF_MM))


def energy_per_wafer() -> dict:
    crystal = crystal_plan()
    siemens = siemens_plan(crystal["charge_kg"])
    furnace = reduction_energy(crystal["charge_kg"])["furnace_kwh"]
    # Radiation scales with rod radius, which grows linearly from 4 to 25 mm.
    rods = (14.5 / 25.0) * siemens["radiated_kw"] * siemens["hours"]
    pull = 2.0 * puller_radiated_kw(crystal["crucible_mm"]) * crystal["body_minutes"] / 60.0
    wafers = wafers_in_body()
    return {
        "furnace": furnace / wafers,
        "siemens": rods / wafers,
        "puller": pull / wafers,
        "total": (furnace + rods + pull) / wafers,
    }
