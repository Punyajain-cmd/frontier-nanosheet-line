"""Standard cells built from the same nanosheet as the inverter.

A series stack is solved from the transistor current itself. Every gate in
the stack sits at Vdd, and the nodes between the devices settle where the
currents agree. Delay is the same step-input estimate the inverter uses,
(C Vdd / 2) / Iavg.

Each cell is sized so its worst-case drive matches the unit inverter.
Widening is done with parallel fingers of the unit ribbon, so the ribbon
width stays the one the process draws.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

from frontier.circuit import Inverter, logical_effort_units, size_p_over_n
from frontier.design import CPP, TRACK_PITCH, TRACKS, VDD, build_nmos
from frontier.transistor import Nanosheet

CELL_HEIGHT = TRACKS * TRACK_PITCH
# One dummy gate pitch on each side of a cell, the same allowance the
# 3-CPP inverter footprint uses around its single gate.
CELL_EDGE_CPP = 2.0


@lru_cache(maxsize=1)
def unit_inverter() -> tuple[Inverter, float]:
    return size_p_over_n(build_nmos(), VDD)


def stack_current(device: Nanosheet, count: int, v_out: float, vdd: float = VDD) -> float:
    """Current through `count` series devices with every gate at Vdd.

    Voltages are magnitudes measured from the rail the stack returns to.
    """
    if count < 1:
        raise ValueError("a stack needs at least one device")
    if v_out <= 0:
        return 0.0
    if count == 1:
        return device.current(vdd, v_out)

    # Search the stack current. Given I, walk up from the rail and find the
    # drain voltage each device needs to carry I.
    def drain_for(source: float, current: float) -> float:
        lo, hi = source, v_out + vdd
        if device.current(vdd - source, hi - source) < current:
            return float("inf")
        for _ in range(28):
            mid = 0.5 * (lo + hi)
            if device.current(vdd - source, mid - source) < current:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    lo_i, hi_i = 0.0, device.current(vdd, v_out)
    for _ in range(24):
        current = 0.5 * (lo_i + hi_i)
        node = 0.0
        for _index in range(count):
            node = drain_for(node, current)
            if node > v_out:
                break
        if node > v_out:
            hi_i = current
        else:
            lo_i = current
    return 0.5 * (lo_i + hi_i)


@lru_cache(maxsize=16)
def stack_drive(kind: str, count: int) -> float:
    """Average switching current of one finger of a series stack."""
    gate, _ = unit_inverter()
    device = gate.nmos if kind == "n" else gate.pmos
    return 0.5 * (stack_current(device, count, VDD) + stack_current(device, count, 0.5 * VDD))


@dataclass(frozen=True)
class Cell:
    name: str
    inputs: int
    n_stack: int
    p_stack: int
    n_fingers: float
    p_fingers: float
    input_capacitance: float
    output_capacitance: float
    drive_n: float
    drive_p: float
    logical_effort: float
    parasitic: float
    area: float
    transistors: int
    leakage: float

    def delay(self, load: float) -> float:
        capacitance = load + self.output_capacitance
        fall = capacitance * VDD / 2.0 / self.drive_n
        rise = capacitance * VDD / 2.0 / self.drive_p
        return 0.5 * (fall + rise)

    def energy(self, load: float) -> float:
        return (load + self.output_capacitance) * VDD**2


def leakage_current(device: Nanosheet, vdd: float = VDD) -> float:
    return device.current(0.0, vdd)


def _build_cell(name: str, inputs: int, n_stack: int, p_stack: int) -> Cell:
    gate, _ = unit_inverter()
    n, p = gate.nmos, gate.pmos
    i_n1, i_p1 = stack_drive("n", 1), stack_drive("p", 1)
    n_fingers = i_n1 / stack_drive("n", n_stack)
    p_fingers = i_p1 / stack_drive("p", p_stack)
    drive_n = n_fingers * stack_drive("n", n_stack)
    drive_p = p_fingers * stack_drive("p", p_stack)
    c_in = n_fingers * n.gate_capacitance() + p_fingers * p.gate_capacitance()

    # Output node: the top device of each stack, every parallel branch,
    # and one Miller spacer per branch.
    n_branches = 1 if n_stack > 1 else inputs
    p_branches = 1 if p_stack > 1 else inputs
    c_out = (
        n_branches * n_fingers * (n.drain_parasitic_capacitance() + n.spacer_capacitance_one_side())
        + p_branches * p_fingers * (p.drain_parasitic_capacitance() + p.spacer_capacitance_one_side())
    )
    # Internal stack nodes also charge. Count half of each internal node.
    c_out += 0.5 * (n_stack - 1) * n_fingers * n.drain_parasitic_capacitance()
    c_out += 0.5 * (p_stack - 1) * p_fingers * p.drain_parasitic_capacitance()

    c_inv = gate.input_capacitance()
    r_inv = 0.5 * (1.0 / i_n1 + 1.0 / i_p1)
    r_cell = 0.5 * (1.0 / drive_n + 1.0 / drive_p)
    effort = (c_in / c_inv) * (r_cell / r_inv)
    parasitic = (c_out / c_inv) * (r_cell / r_inv)

    # Folded fingers share the row. Width grows with the larger finger count.
    fold = math.ceil(max(n_fingers, p_fingers) - 1e-9)
    area = (inputs * fold + CELL_EDGE_CPP) * CPP * CELL_HEIGHT
    # Leakage of the off network. Parallel branches each leak; a series stack
    # leaks less than one device, and one device is kept as the upper bound.
    leak = max(
        n_branches * n_fingers * leakage_current(n),
        p_branches * p_fingers * leakage_current(p),
    )
    return Cell(
        name=name,
        inputs=inputs,
        n_stack=n_stack,
        p_stack=p_stack,
        n_fingers=n_fingers,
        p_fingers=p_fingers,
        input_capacitance=c_in,
        output_capacitance=c_out,
        drive_n=drive_n,
        drive_p=drive_p,
        logical_effort=effort,
        parasitic=parasitic,
        area=area,
        transistors=2 * inputs,
        leakage=leak,
    )


@lru_cache(maxsize=1)
def library() -> dict[str, Cell]:
    specs = (
        ("INV", 1, 1, 1),
        ("NAND2", 2, 2, 1),
        ("NAND3", 3, 3, 1),
        ("NOR2", 2, 1, 2),
        ("NOR3", 3, 1, 3),
    )
    return {name: _build_cell(name, inputs, ns, ps) for name, inputs, ns, ps in specs}


def delay_unit() -> tuple[float, float]:
    gate, _ = unit_inverter()
    d1 = gate.average_current_delay(gate.load(1.0))[2]
    d4 = gate.average_current_delay(gate.load(4.0))[2]
    return logical_effort_units(d1, d4)


def fo4() -> float:
    gate, _ = unit_inverter()
    return gate.average_current_delay(gate.load(4.0))[2]


def stage_delay(cell: Cell, fanout: float = 1.0, next_cell: Cell | None = None, wire: float = 0.0) -> float:
    target = next_cell or cell
    return cell.delay(fanout * target.input_capacitance + wire)


@dataclass(frozen=True)
class Block:
    """A composition of cells: area, energy, leakage, and one critical path."""

    name: str
    counts: tuple[tuple[str, int], ...]
    delay: float

    def total(self, attribute: str) -> float:
        cells = library()
        return sum(getattr(cells[name], attribute) * count for name, count in self.counts)

    @property
    def area(self) -> float:
        return self.total("area")

    @property
    def transistors(self) -> int:
        return int(self.total("transistors"))

    @property
    def leakage(self) -> float:
        return self.total("leakage")

    @property
    def switched_capacitance(self) -> float:
        """Output plus input capacitance of every cell, the charge one full toggle moves."""
        cells = library()
        total = 0.0
        for name, count in self.counts:
            cell = cells[name]
            total += count * (cell.output_capacitance + cell.inputs * cell.input_capacitance)
        return total

    def energy(self, activity: float = 1.0) -> float:
        return activity * self.switched_capacitance * VDD**2


def compose(name: str, parts: list[tuple[Block, int]], delay: float, extra: dict[str, int] | None = None) -> Block:
    counts: dict[str, int] = dict(extra or {})
    for part, times in parts:
        for cell, count in part.counts:
            counts[cell] = counts.get(cell, 0) + count * times
    return Block(name, tuple(sorted(counts.items())), delay)


def single(name: str, count: int = 1, delay: float = 0.0) -> Block:
    return Block(name, ((name, count),), delay)


def buffer_chain(load: float, start: float | None = None, stage_effort: float = 4.0) -> tuple[int, float, float]:
    """Tapered inverter chain driving `load`.

    Returns the number of stages, the delay, and the chain's own capacitance.
    """
    inv = library()["INV"]
    c0 = start or inv.input_capacitance
    if load <= c0:
        return 1, inv.delay(load), inv.output_capacitance
    stages = max(1, math.ceil(math.log(load / c0) / math.log(stage_effort)))
    effort = (load / c0) ** (1.0 / stages)
    tau, p = delay_unit()
    delay = stages * tau * (effort + p)
    # Capacitance of the chain stages after the first.
    scale = c0 / inv.input_capacitance
    chain_c = 0.0
    size = scale
    for _ in range(stages):
        chain_c += size * (inv.input_capacitance + inv.output_capacitance)
        size *= effort
    return stages, delay, chain_c


def flip_flop() -> Block:
    """Master-slave D flip-flop from two transmission-gate latches.

    Each latch is one transmission gate (counted as one inverter's worth of
    devices), a forward inverter, and a feedback inverter. The clock is
    buffered by two inverters. Clock-to-Q is one transmission gate plus one
    inverter driving a fanout of four. Setup is the master transmission gate
    plus its inverter.
    """
    inv = library()["INV"]
    clk_q = stage_delay(inv, 2.0) + stage_delay(inv, 4.0)
    return Block("DFF", (("INV", 8),), clk_q)


def setup_time() -> float:
    inv = library()["INV"]
    return 2.0 * stage_delay(inv, 2.0)
