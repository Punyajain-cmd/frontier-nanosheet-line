"""6T SRAM on the same nanosheet as the logic inverter.

The cell is two cross-coupled inverters and two access NMOS devices.
Read stability, write ability, and bitline delay all come from the same
current law as the inverter. No separate SRAM compact model.

Read. The bitline sits at Vdd, the wordline turns on, and the access device
fights the pull-down on the node that stores 0. The node rises to a bump
Vx. If Vx passes the trip point of the other inverter, the cell flips.
The static noise margin is the largest voltage that can be inserted in
series with both gates before the cell loses one of its two stable states.

Write. The bitline is driven to 0 and the access device fights the pull-up
on the node that stores 1. The cell writes if that fight settles below the
trip point.

Mismatch. Undoped sheets have no random dopant fluctuation. What remains is
Pelgrom's area law, σ_Vt = A_vt / sqrt(W L), from metal-gate granularity and
sheet-thickness variation. A_vt here is 1 mV·μm, a published FinFET-class
magnitude, not a measurement of this stack.

Layout. The thin cell is 2 contacted gate pitches wide plus a shared gate
cut. Height stacks the NMOS ribbon, the PMOS ribbon, the well gap, one
shared power rail, and the epi extension past the ribbon. This is a rule
deck, not a foundry bitcell, so the area is compared with the published
~0.021 μm² high-density cell rather than fitted to it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from frontier.circuit import CopperWire
from frontier.transistor import NMOS, PMOS, Nanosheet, fit_vt_for_ioff

# 1 mV·μm = 1e-9 V·m
AVT_V_M = 1.0e-9
CPP = 45e-9
TRACK = 24e-9


@dataclass(frozen=True)
class Bitcell:
    pull_down: Nanosheet
    pass_gate: Nanosheet
    pull_up: Nanosheet
    vdd: float

    def _solve(self, v_in: float, wordline_on: bool) -> float:
        """Storage-node voltage whose net current is zero."""
        vdd = self.vdd
        pd = self.pull_down
        pu = self.pull_up
        pg = self.pass_gate

        def residual(v: float) -> float:
            i_pd = pd.current(v_in, v) if v > 0 else 0.0
            i_pu = pu.current(vdd - v_in, vdd - v) if v < vdd else 0.0
            i_pg = 0.0
            if wordline_on and v < vdd:
                # Bitline held at Vdd. Source is the internal node.
                i_pg = pg.current(vdd - v, vdd - v)
            return i_pu + i_pg - i_pd

        lo, hi = 0.0, vdd
        if residual(min(1e-4, vdd / 2)) <= 0:
            return 0.0
        if residual(max(vdd - 1e-4, vdd / 2)) >= 0:
            return vdd
        for _ in range(36):
            mid = 0.5 * (lo + hi)
            if residual(mid) > 0:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    def transfer(self, samples: int = 31, wordline_on: bool = False) -> list[tuple[float, float]]:
        """Voltage transfer of one inverter, hold or read."""
        points = []
        for i in range(samples):
            v_in = self.vdd * i / (samples - 1)
            points.append((v_in, self._solve(v_in, wordline_on)))
        return points

    def trip(self, wordline_on: bool = False) -> float:
        """Unity-gain cross, f(V) = V."""
        lo, hi = 0.0, self.vdd
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if self._solve(mid, wordline_on) > mid:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    def read_bump(self) -> float:
        """Voltage on the stored-0 node with the other node held at Vdd."""
        vdd = self.vdd
        pd = self.pull_down
        pg = self.pass_gate

        def residual(vx: float) -> float:
            i_pd = pd.current(vdd, vx) if vx > 0 else 0.0
            i_pg = pg.current(vdd - vx, vdd - vx) if vx < vdd else 0.0
            return i_pd - i_pg

        lo, hi = 0.0, vdd
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if residual(mid) < 0:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    def write_level(self) -> float:
        """Voltage the stored-1 node is pulled to, other node held at 0, bitline at 0."""
        vdd = self.vdd
        pu = self.pull_up
        pg = self.pass_gate

        def residual(vq: float) -> float:
            # Positive when the pass gate is winning and the node is still falling.
            i_pu = pu.current(vdd, vdd - vq) if vq < vdd else 0.0
            i_pg = pg.current(vdd, vq) if vq > 0 else 0.0
            return i_pg - i_pu

        lo, hi = 0.0, vdd
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if residual(mid) > 0:
                hi = mid
            else:
                lo = mid
        return 0.5 * (lo + hi)


def _interp(points: list[tuple[float, float]], x: float) -> float:
    if x <= points[0][0]:
        return points[0][1]
    if x >= points[-1][0]:
        return points[-1][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= x <= x1:
            span = x1 - x0
            if span == 0:
                return y0
            return y0 + (y1 - y0) * (x - x0) / span
    return points[-1][1]


def noise_margin(points: list[tuple[float, float]]) -> float:
    """Largest series noise, on both gates, that leaves the cell bistable.

    A voltage s is inserted so each gate sees the other storage node shifted
    by s in the direction that shrinks the eyes. The loop map is
    N(v) = f(f(v + s) - s). At s = 0 a working cell has three fixed points
    (low, metastable, high). SNM is the largest s that still has all three.
    """
    vdd = points[-1][0]

    def f(v: float) -> float:
        return _interp(points, min(max(v, 0.0), vdd))

    def n_states(s: float) -> int:
        prev_h = None
        prev_v = None
        roots: list[float] = []
        steps = 200
        for i in range(steps + 1):
            v = vdd * i / steps
            h = f(f(v + s) - s) - v
            if h == 0.0:
                roots.append(v)
            elif prev_h is not None and prev_h * h < 0:
                frac = (0.0 - prev_h) / (h - prev_h)
                roots.append(prev_v + frac * (v - prev_v))
            prev_h = h
            prev_v = v
        unique: list[float] = []
        for root in roots:
            if not unique or abs(root - unique[-1]) > 0.008:
                unique.append(root)
        return len(unique)

    if n_states(0.0) < 3:
        return 0.0
    lo, hi = 0.0, vdd / 2.0
    for _ in range(24):
        mid = 0.5 * (lo + hi)
        if n_states(mid) >= 3:
            lo = mid
        else:
            hi = mid
    return lo


def sigma_vt(device: Nanosheet, avt: float = AVT_V_M) -> float:
    """Pelgrom σ of threshold (volts)."""
    area = device.width_eff * device.length
    return avt / math.sqrt(area)


@dataclass(frozen=True)
class CellGeometry:
    width: float
    height: float
    nmos_active: float
    pmos_active: float
    well_gap: float
    rail: float
    epi: float

    @property
    def area(self) -> float:
        return self.width * self.height


def geometry(cell: Bitcell) -> CellGeometry:
    nmos_active = max(cell.pull_down.w_sheet, cell.pass_gate.w_sheet)
    pmos_active = cell.pull_up.w_sheet
    well_gap = 40e-9
    rail = TRACK  # shared with the next row, so one rail is charged to this cell
    epi = 20e-9
    width = (2.0 + 0.5) * CPP
    height = nmos_active + pmos_active + well_gap + rail + epi
    return CellGeometry(width, height, nmos_active, pmos_active, well_gap, rail, epi)


def bitline(cell: Bitcell, cells_per_column: int, sense_voltage: float = 0.10) -> dict:
    """Time to develop `sense_voltage` on a column of identical cells.

    Capacitance is the pass-gate drain plus one cell-height of the bitline wire.
    Current is the DC current at the read bump, which is smaller than the
    current at the first instant because the internal node has already risen.
    """
    geo = geometry(cell)
    wire = CopperWire(length=geo.height, width=12e-9, height=24e-9, spacing=12e-9)
    c_cell = cell.pass_gate.drain_parasitic_capacitance() + wire.capacitance()
    c_bl = c_cell * cells_per_column
    bump = cell.read_bump()
    # Current leaving the bitline into the low node equals the pull-down current.
    i_read = cell.pull_down.current(cell.vdd, bump)
    if i_read <= 0:
        raise RuntimeError("read current is zero")
    return {
        "capacitance": c_bl,
        "current": i_read,
        "delay": c_bl * sense_voltage / i_read,
        "bump": bump,
        "cell_capacitance": c_cell,
    }


def make_bitcell(
    template_n: Nanosheet,
    w_pd: float,
    w_pg: float,
    w_pu: float,
    vdd: float,
    ioff_per_width: float,
) -> Bitcell:
    """High-Vt bitcell. The same work function is used on N and P."""
    fitted = fit_vt_for_ioff(template_n, ioff_per_width, vdd)
    pd = fitted.with_width(w_pd)
    pg = fitted.with_width(w_pg)
    pu_body = fitted.with_width(w_pu).with_vt(fitted.vt0)
    pu = Nanosheet(
        t_si=pu_body.t_si,
        t_ox=pu_body.t_ox,
        length=pu_body.length,
        w_sheet=pu_body.w_sheet,
        n_sheets=pu_body.n_sheets,
        l_spacer=pu_body.l_spacer,
        t_gap=pu_body.t_gap,
        eps_r_spacer=pu_body.eps_r_spacer,
        vt0=pu_body.vt0,
        transport=PMOS,
        temperature_k=pu_body.temperature_k,
    )
    return Bitcell(pull_down=pd, pass_gate=pg, pull_up=pu, vdd=vdd)


def high_density_cell(vdd: float = 0.70) -> Bitcell:
    """PU : PG : PD sheet widths 12 : 18 : 26 nm. Pull-down strongest, pull-up weakest."""
    template = Nanosheet(transport=NMOS, temperature_k=300.0)
    # 1 nA/μm. A cache is mostly idle, so the bitcell is a higher Vt than the logic device.
    return make_bitcell(template, w_pd=26e-9, w_pg=18e-9, w_pu=12e-9, vdd=vdd, ioff_per_width=0.001)
