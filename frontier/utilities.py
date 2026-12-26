"""Vacuum pumping and collector cooling, from the vessel and the heat already fixed.

The scanner vessel in the STEP model is 900 x 700 x 1600 mm with a 20 mm wall.
Pump-down assumes ideal gas and no outgassing. Outgassing is extra, so the
speeds below are lower bounds.

Collector heat is the in-band power the multilayer does not reflect.
Water flow uses a 5 K rise, which is a design choice, not a derived limit.
"""

from __future__ import annotations

import math

VESSEL_OUTER_MM = (900.0, 700.0, 1600.0)
VESSEL_WALL_MM = 20.0
ATMOSPHERE_PA = 101325.0
WATER_CP_J_PER_KG_K = 4180.0
COOLANT_RISE_K = 5.0


def vessel_volume_m3() -> float:
    inner = [side - 2.0 * VESSEL_WALL_MM for side in VESSEL_OUTER_MM]
    volume_mm3 = inner[0] * inner[1] * inner[2]
    return volume_mm3 * 1e-9


def pump_speed_m3_s(target_pa: float, seconds: float, volume_m3: float | None = None) -> float:
    """Ideal pumping speed that reaches `target_pa` from atmosphere in `seconds`."""
    if target_pa <= 0 or target_pa >= ATMOSPHERE_PA:
        raise ValueError("target pressure must lie between 0 and atmosphere")
    if seconds <= 0:
        raise ValueError("pump-down time must be positive")
    volume = vessel_volume_m3() if volume_m3 is None else volume_m3
    return (volume / seconds) * math.log(ATMOSPHERE_PA / target_pa)


def coolant_flow_kg_s(heat_w: float, rise_k: float = COOLANT_RISE_K) -> float:
    if heat_w < 0 or rise_k <= 0:
        raise ValueError("heat must be non-negative and the temperature rise positive")
    return heat_w / (WATER_CP_J_PER_KG_K * rise_k)
