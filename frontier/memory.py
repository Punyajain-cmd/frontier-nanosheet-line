"""SRAM banks built from the 6T bitcell.

A bank is 256 rows by 256 columns. The access path is the row decoder, the
wordline, the bitline, and the sense latch. The wordline runs on M4 because
the local wire is too resistive for a full row.
"""

from __future__ import annotations

import math
from functools import lru_cache

from frontier.design import VDD
from frontier.interconnect import LEVELS
from frontier.library import buffer_chain, library, stage_delay, unit_inverter
from frontier.sense import size_latch
from frontier.sram import bitline, geometry, high_density_cell

SENSE_V = 0.10
ROWS = 256
COLS = 256
# Periphery allowance around the cell array. A layout choice.
PERIPHERY = 0.25


@lru_cache(maxsize=1)
def bank() -> dict:
    cell = high_density_cell(VDD)
    geo = geometry(cell)
    cells = library()
    nand2, nand3, inv = cells["NAND2"], cells["NAND3"], cells["INV"]

    # Wordline: two pass gates per cell plus the row wire.
    row_length = COLS * geo.width
    wl_wire = LEVELS["M4"].wire(row_length)
    wl_c = wl_wire.capacitance() + COLS * 2.0 * cell.pass_gate.gate_capacitance()
    wl_rc = 0.38 * wl_wire.resistance() * wl_c

    # Decoder: 8 address bits, two-level predecode then a NAND3 per row.
    decode = stage_delay(nand2, 4.0) + stage_delay(inv, 4.0) + stage_delay(nand3, 2.0)
    stages, drive, drive_c = buffer_chain(wl_c)

    column = bitline(cell, ROWS, SENSE_V)
    gate, ratio = unit_inverter()
    amp = size_latch(gate.nmos, gate.pmos, VDD, SENSE_V, ratio)

    out = stage_delay(inv, 4.0)
    access = decode + drive + wl_rc + column["delay"] + amp["decide"] + out

    # Energy of one read of the whole row: wordline, every bitline swing, latches.
    e_wl = (wl_c + drive_c) * VDD**2
    e_bl = COLS * column["capacitance"] * SENSE_V * VDD
    e_sa = COLS * amp["capacitance"] * VDD**2
    # Output driver for each bit, a fanout-4 inverter.
    e_out = COLS * inv.energy(4.0 * inv.input_capacitance)

    # Hold leakage: one pull-down and one pull-up are off, plus the pass gate
    # on the low node when the bitline is precharged.
    leak_cell = (
        cell.pull_down.current(0.0, VDD)
        + cell.pull_up.current(0.0, VDD)
        + cell.pass_gate.current(0.0, VDD)
    )
    bits = ROWS * COLS
    array_area = bits * geo.area
    return {
        "bits": bits,
        "area": array_area * (1.0 + PERIPHERY),
        "width": COLS * geo.width,
        "height": ROWS * geo.height,
        "wordline_c": wl_c,
        "wordline_rc": wl_rc,
        "decode": decode,
        "driver": drive,
        "driver_stages": stages,
        "bitline": column["delay"],
        "sense": amp["decide"],
        "output": out,
        "access": access,
        "energy": e_wl + e_bl + e_sa + e_out,
        "energy_per_bit": (e_wl + e_bl + e_sa + e_out) / COLS,
        "leakage": leak_cell * bits,
    }


def memory(bits: int) -> dict:
    one = bank()
    banks = math.ceil(bits / one["bits"])
    return {
        "banks": banks,
        "bits": banks * one["bits"],
        "area": banks * one["area"],
        "leakage": banks * one["leakage"],
        "access": one["access"],
        "energy_per_bit": one["energy_per_bit"],
    }
