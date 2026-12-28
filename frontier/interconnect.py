"""Metal stack, repeaters, clock tree, and the power grid of a full die.

M1 to M3 keep the 12 by 24 nm local wire. M4 to M7 are added for the die:
intermediate wires at twice the local pitch and global wires at eight times.
Those multipliers are design choices. Resistance and capacitance come from
the same copper model as the local wire.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from frontier.circuit import CopperWire
from frontier.design import VDD
from frontier.library import library


@dataclass(frozen=True)
class Level:
    name: str
    scale: float
    role: str

    def wire(self, length: float) -> CopperWire:
        s = self.scale
        return CopperWire(
            length=length,
            width=12e-9 * s,
            height=24e-9 * s,
            spacing=12e-9 * s,
            vertical_gap=12e-9 * s,
        )

    @property
    def pitch(self) -> float:
        return 24e-9 * self.scale

    def per_metre(self) -> tuple[float, float]:
        w = self.wire(1.0)
        return w.resistance(), w.capacitance()


STACK = (
    Level("M1", 1.0, "cell wiring"),
    Level("M2", 1.0, "cell wiring"),
    Level("M3", 1.0, "local routing"),
    Level("M4", 2.0, "intermediate routing"),
    Level("M5", 2.0, "intermediate routing"),
    Level("M6", 8.0, "global routing and clock"),
    Level("M7", 8.0, "global routing and power"),
)
LEVELS = {level.name: level for level in STACK}


def driver_resistance() -> float:
    """Effective resistance of the unit inverter, so 0.69 R C matches its delay."""
    inv = library()["INV"]
    c = inv.input_capacitance
    # delay = (C V/2) / I, and the 50 percent point of an RC is 0.69 R C.
    return inv.delay(c) / (0.69 * (c + inv.output_capacitance))


def repeater_plan(level: Level, length: float) -> dict:
    """Bakoglu repeater insertion for minimum delay.

    Segment delay = 0.69 r0 (c0 + p0) + 0.69 (r0/h) c l + 0.69 r l h c0 + 0.38 r c l^2
    where h is the repeater size and l the segment length.
    """
    inv = library()["INV"]
    r0 = driver_resistance()
    c0 = inv.input_capacitance
    p0 = inv.output_capacitance
    r, c = level.per_metre()
    self_delay = 0.69 * r0 * (c0 + p0)
    l_opt = math.sqrt(self_delay / (0.38 * r * c))
    h_opt = math.sqrt((r0 * c) / (r * c0))
    segments = max(1, round(length / l_opt))
    seg = length / segments
    seg_delay = (
        self_delay
        + 0.69 * (r0 / h_opt) * c * seg
        + 0.69 * r * seg * h_opt * c0
        + 0.38 * r * c * seg * seg
    )
    unbuffered = 0.69 * r0 * (c0 + p0 + c * length) + 0.69 * r * length * c0 + 0.38 * r * c * length**2
    return {
        "segments": segments,
        "segment_length": seg,
        "size": h_opt,
        "delay": segments * seg_delay,
        "unbuffered": unbuffered,
        "capacitance": c * length + segments * h_opt * (c0 + p0),
    }


def clock_tree(side: float, sinks: int, sink_capacitance: float, level: Level = LEVELS["M6"]) -> dict:
    """H-tree over a square die.

    Each H-tree level halves the span. The tree stops when a leaf region
    holds about 1024 sinks. Wire length of an H-tree of L levels is
    side * sum over levels of 2^(k/2) style segments.
    """
    leaf_sinks = 1024
    leaves = max(1, math.ceil(sinks / leaf_sinks))
    depth = 0
    while 4**depth < leaves:
        depth += 1
    wire_length = 0.0
    span = side
    count = 1
    path = 0.0
    for _ in range(depth):
        # One H: a horizontal bar of span/2 and two vertical bars of span/2.
        wire_length += count * 1.5 * span
        path += 0.5 * span
        span /= 2.0
        count *= 4
    _, c = level.per_metre()
    wire_c = wire_length * c
    insertion = repeater_plan(level, path)["delay"] if path > 0 else 0.0
    # Leaf buffers drive the sinks at fanout 4.
    inv = library()["INV"]
    load = sinks * sink_capacitance
    buffer_c = load / 3.0
    total_c = wire_c + load + buffer_c
    return {
        "depth": depth,
        "leaves": 4**depth,
        "wire_length": wire_length,
        "path": path,
        "insertion": insertion,
        "capacitance": total_c,
        "energy": total_c * VDD**2,
    }


def power_grid(current_density: float, bump_pitch: float, level: Level = LEVELS["M7"], share: float = 0.5) -> dict:
    """IR drop on a uniformly loaded strap between two power bumps.

    The strap is fed from both ends. The worst drop, at midspan, is
    j_line * r_line * L^2 / 8, where j_line is the current per metre of strap.
    `share` is the fraction of the level given to this supply rail.
    """
    r, _ = level.per_metre()
    straps_per_metre = share / level.pitch
    r_sheet = r / straps_per_metre
    drop = current_density * r_sheet * bump_pitch**2 / 8.0
    return {"sheet_resistance": r_sheet, "drop": drop}


def wire_energy_per_bit(level: Level, length: float) -> float:
    return repeater_plan(level, length)["capacitance"] * VDD**2
