"""A matrix-multiply die assembled from the cells, the SRAM banks, and the metal stack.

The die is a square that tiles the 26 by 33 mm exposure field. Its core is
a set of systolic arrays of 8-bit multiply-accumulate cells. The number of
arrays is the largest that fits the logic area and the power-density budget.
"""

from __future__ import annotations

from functools import lru_cache

from frontier.arithmetic import mac_registers, mac_unit
from frontier.design import VDD
from frontier.interconnect import LEVELS, clock_tree, power_grid, repeater_plan, wire_energy_per_bit
from frontier.library import flip_flop, library, setup_time, unit_inverter
from frontier.manufacture import FIELD_X_MM, FIELD_Y_MM, fields_on_wafer
from frontier.memory import bank, memory

from frontier.package import BUMP_PITCH_UM, DIE_MM, SCRIBE_MM

# Design choices for the die.
CLOCK_HZ = 4.0e9
ARRAY_SIDE = 32
UTILIZATION = 0.70
LOGIC_SHARE = 0.55
MEMORY_SHARE = 0.35
IO_SHARE = 0.10
# Fraction of MAC capacitance that toggles each cycle.
MAC_ACTIVITY = 0.25
POWER_DENSITY_W_CM2 = 100.0
IR_BUDGET = 0.05
HOT_K = 358.15


def die_grid() -> tuple[int, int]:
    pitch = DIE_MM + SCRIBE_MM
    return int((FIELD_X_MM + SCRIBE_MM) // pitch), int((FIELD_Y_MM + SCRIBE_MM) // pitch)


def dies_per_field() -> int:
    nx, ny = die_grid()
    return nx * ny


def hot_leakage_ratio() -> float:
    gate, _ = unit_inverter()
    cold = gate.nmos.current(0.0, VDD)
    hot = gate.nmos.with_temperature(HOT_K).current(0.0, VDD)
    return hot / cold


def cycle_budget() -> dict:
    mac = mac_unit()
    dff = flip_flop()
    period = 1.0 / CLOCK_HZ
    needed = mac.delay + dff.delay + setup_time()
    return {"period": period, "needed": needed, "slack": period - needed, "fmax": 1.0 / needed}


@lru_cache(maxsize=1)
def die() -> dict:
    side = DIE_MM * 1e-3
    area = side * side
    mac = mac_unit()
    per_array = ARRAY_SIDE * ARRAY_SIDE
    array_area = per_array * mac.area / UTILIZATION

    hot = hot_leakage_ratio()
    usable = (LOGIC_SHARE + MEMORY_SHARE) * area

    # Each array reads 2*side operands and writes side results per cycle.
    io_bits = 3 * ARRAY_SIDE * 8
    hop = side / 4.0
    e_wire = wire_energy_per_bit(LEVELS["M6"], hop)
    e_mem = bank()["energy_per_bit"]
    e_mac = mac.energy(MAC_ACTIVITY)
    array_dynamic = CLOCK_HZ * (per_array * e_mac + io_bits * (e_wire + e_mem))
    array_leak = per_array * mac.leakage * hot * VDD

    budget_w = POWER_DENSITY_W_CM2 * (area * 1e4)
    by_area = int(LOGIC_SHARE * area // array_area)

    inv = library()["INV"]
    sink_c = 2.0 * inv.input_capacitance
    regs = mac_registers()

    def totals(arrays: int) -> dict:
        macs = arrays * per_array
        tree = clock_tree(side, max(1, macs * regs), sink_c)
        clock_w = tree["energy"] * CLOCK_HZ
        dynamic = arrays * array_dynamic
        # Whatever the arrays leave of the usable area holds SRAM banks.
        banks = int((usable - arrays * array_area) // bank()["area"])
        mem = memory(banks * bank()["bits"])
        leak = arrays * array_leak + mem["leakage"] * hot * VDD
        return {
            "memory": mem,
            "arrays": arrays,
            "macs": macs,
            "tree": tree,
            "clock_w": clock_w,
            "dynamic_w": dynamic,
            "leak_w": leak,
            "power_w": dynamic + leak + clock_w,
        }

    lo, hi = 1, by_area
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if totals(mid)["power_w"] <= budget_w:
            lo = mid
        else:
            hi = mid - 1
    chosen = totals(lo)
    mem = chosen["memory"]
    power = chosen["power_w"]
    current = power / VDD
    density = current / area
    pitch = BUMP_PITCH_UM * 1e-6
    bumps_side = int(side // pitch)
    bumps = bumps_side * bumps_side
    # Half the bumps carry Vdd and Vss, a quarter each.
    supply_pitch = 2.0 * pitch
    m7 = power_grid(density, supply_pitch)
    # Vdd and Vss each take half of the IR budget.
    rail_budget = IR_BUDGET * VDD / 2.0
    across = repeater_plan(LEVELS["M6"], side)
    local = repeater_plan(LEVELS["M1"], side)
    transistors = chosen["macs"] * mac.transistors + 6 * mem["bits"]
    return {
        **chosen,
        "side": side,
        "area": area,
        "mac": mac,
        "array_area": array_area,
        "by_area": by_area,
        "budget_w": budget_w,
        "current": current,
        "current_density": density,
        "bumps": bumps,
        "bumps_side": bumps_side,
        "m7_drop": m7["drop"],
        "rail_budget": rail_budget,
        "across": across,
        "local_across": local,
        "transistors": transistors,
        "tops": 2.0 * chosen["macs"] * CLOCK_HZ / 1e12,
        "tops_per_w": 2.0 * chosen["macs"] * CLOCK_HZ / 1e12 / power,
        "dies_per_wafer": dies_per_field() * fields_on_wafer(),
        "energy_per_mac": e_mac,
        "wire_per_bit": e_wire,
        "logic_area_used": chosen["arrays"] * array_area,
    }
