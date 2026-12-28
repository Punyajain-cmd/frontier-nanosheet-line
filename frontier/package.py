"""Packaging after the probe: dicing, flip-chip attach, underfill, and cooling.

This module is plain Python so the CAD builder can read its dimensions.
Material constants are handbook values. Thicknesses and pitches marked as
choices are layout choices of this package.
"""

from __future__ import annotations

import math

from frontier.manufacture import WAFER_DIAMETER_MM, WAFER_THICKNESS_MM
from frontier.utilities import coolant_flow_kg_s

# Handbook thermal conductivities, W/m K, near room temperature.
K_SILICON = 148.0
K_COPPER = 400.0
K_WATER = 0.60
# Thermal interface material. A design choice for a filled polymer pad.
K_TIM = 5.0
TIM_UM = 50.0
# Thermal expansion, 1/K.
CTE_SILICON = 2.6e-6
CTE_SUBSTRATE = 15.0e-6  # organic laminate, a design choice
# SAC305 solder liquidus is about 217 C. Reflow peaks above it.
SOLDER_LIQUIDUS_C = 217.0
REFLOW_PEAK_C = 245.0
UNDERFILL_CURE_C = 150.0

DIE_MM = 6.0
SCRIBE_MM = 0.10
BLADE_UM = 30.0
BUMP_PITCH_UM = 150.0
BUMP_DIAMETER_UM = 75.0
BUMP_HEIGHT_UM = 60.0
SUBSTRATE_MM = 15.0
SUBSTRATE_THICK_MM = 1.0
BALL_PITCH_MM = 0.8
LID_THICK_MM = 1.0

# Cold plate. Laminar flow in square channels, constant wall temperature,
# Nusselt number 2.98 (Shah and London).
NU_SQUARE = 2.98
CHANNEL_MM = 0.5
CHANNEL_COUNT = 12
PLATE_MM = 20.0
PLATE_BASE_MM = 1.0
WATER_IN_C = 25.0
WATER_RISE_K = 5.0
JUNCTION_LIMIT_C = 85.0


def dicing_plan(dies_x: int, dies_y: int, fields: int) -> dict:
    """Blade cuts across the wafer.

    Each field is cut on its own die grid. The cut length is the sum of the
    grid lines inside every field.
    """
    pitch = DIE_MM + SCRIBE_MM
    lines_x = dies_x + 1
    lines_y = dies_y + 1
    per_field = lines_x * dies_y * pitch + lines_y * dies_x * pitch
    return {
        "blade_um": BLADE_UM,
        "scribe_um": SCRIBE_MM * 1000.0,
        "margin_um": (SCRIBE_MM * 1000.0 - BLADE_UM) / 2.0,
        "cut_length_mm": per_field * fields,
        "depth_mm": WAFER_THICKNESS_MM,
        "wafer_mm": WAFER_DIAMETER_MM,
    }


def bump_plan(current_a: float) -> dict:
    side = int(DIE_MM * 1000.0 // BUMP_PITCH_UM)
    count = side * side
    supply = count // 4
    area_m2 = math.pi * (BUMP_DIAMETER_UM * 0.5e-6) ** 2
    per_bump = current_a / supply
    # Distance to the neutral point of the corner bump.
    dnp_mm = (side - 1) * BUMP_PITCH_UM * 1e-3 / 2.0 * math.sqrt(2.0)
    delta_t = SOLDER_LIQUIDUS_C - 25.0
    mismatch_um = (CTE_SUBSTRATE - CTE_SILICON) * delta_t * dnp_mm * 1000.0
    shear = mismatch_um / BUMP_HEIGHT_UM
    gap = DIE_MM * DIE_MM * BUMP_HEIGHT_UM * 1e-3
    underfill_mm3 = gap - count * area_m2 * 1e6 * BUMP_HEIGHT_UM * 1e-3
    return {
        "count": count,
        "supply": supply,
        "current_per_bump": per_bump,
        "current_density_a_cm2": per_bump / (area_m2 * 1e4),
        "dnp_mm": dnp_mm,
        "mismatch_um": mismatch_um,
        "shear_strain": shear,
        "underfill_mm3": underfill_mm3,
    }


def thermal_plan(power_w: float) -> dict:
    """Junction to water through silicon, interface material, lid, and cold plate."""
    area = (DIE_MM * 1e-3) ** 2
    r_si = (WAFER_THICKNESS_MM * 1e-3) / (K_SILICON * area)
    r_tim = (TIM_UM * 1e-6) / (K_TIM * area)
    # Lid and plate base spread heat. Using the die area is conservative.
    r_cu = ((LID_THICK_MM + PLATE_BASE_MM) * 1e-3) / (K_COPPER * area)
    dh = CHANNEL_MM * 1e-3
    h = NU_SQUARE * K_WATER / dh
    wetted = CHANNEL_COUNT * 4.0 * dh * (PLATE_MM * 1e-3)
    r_conv = 1.0 / (h * wetted)
    flow = coolant_flow_kg_s(power_w, WATER_RISE_K)
    velocity = flow / 1000.0 / (CHANNEL_COUNT * dh * dh)
    reynolds = 1000.0 * velocity * dh / 1.0e-3
    r_total = r_si + r_tim + r_cu + r_conv
    junction = WATER_IN_C + WATER_RISE_K + power_w * r_total
    return {
        "r_si": r_si,
        "r_tim": r_tim,
        "r_cu": r_cu,
        "r_conv": r_conv,
        "r_total": r_total,
        "h": h,
        "flow_l_min": flow * 60.0,
        "velocity": velocity,
        "reynolds": reynolds,
        "junction_c": junction,
        "max_power_w": (JUNCTION_LIMIT_C - WATER_IN_C - WATER_RISE_K) / r_total,
    }


def ball_count() -> int:
    side = int((SUBSTRATE_MM - 1.0) // BALL_PITCH_MM)
    return side * side
