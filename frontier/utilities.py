"""Vacuum pumping and collector cooling, from the vessel and the heat already fixed.

The scanner vessel in the STEP model is 900 x 700 x 1600 mm with a 20 mm wall.
Pump-down assumes ideal gas. Outgassing of the empty stainless shell is
computed separately from a published unbaked rate. Internals add area, so
that gas load is a lower bound.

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
# Baglin, arXiv:2006.07124: unbaked austenitic stainless steel, water,
# 3e-10 mbar L / s / cm^2 after 10 h of pumping. 1 mbar L/s = 0.1 Pa m^3/s.
OUTGAS_MBAR_L_S_CM2 = 3.0e-10
MBAR_L_TO_PA_M3 = 0.1


def vessel_inner_mm() -> tuple[float, float, float]:
    return tuple(side - 2.0 * VESSEL_WALL_MM for side in VESSEL_OUTER_MM)


def vessel_volume_m3() -> float:
    inner = vessel_inner_mm()
    volume_mm3 = inner[0] * inner[1] * inner[2]
    return volume_mm3 * 1e-9


def vessel_inner_area_m2() -> float:
    """Inner wall area of the empty rectangular vessel."""
    x, y, z = (side * 1e-3 for side in vessel_inner_mm())
    return 2.0 * (x * y + x * z + y * z)


def outgas_throughput_pa_m3_s(area_m2: float | None = None) -> float:
    """Water throughput of the empty shell after 10 h, from the Baglin rate."""
    area = vessel_inner_area_m2() if area_m2 is None else area_m2
    area_cm2 = area * 1.0e4
    return OUTGAS_MBAR_L_S_CM2 * area_cm2 * MBAR_L_TO_PA_M3


def pump_speed_to_hold_m3_s(pressure_pa: float, throughput_pa_m3_s: float | None = None) -> float:
    """Speed that holds `pressure_pa` against the outgassing throughput. S = Q / P."""
    if pressure_pa <= 0:
        raise ValueError("pressure must be positive")
    throughput = outgas_throughput_pa_m3_s() if throughput_pa_m3_s is None else throughput_pa_m3_s
    return throughput / pressure_pa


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
