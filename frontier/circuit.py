"""Inverter delay and a local copper wire.

Two delay estimates are reported on purpose.

The average-current estimate assumes a step input and a constant current
equal to the mean of I(Vds=Vdd) and I(Vds=Vdd/2). It is the CV/I number
from the hand design and it is cheap enough to sweep.

The transient estimate integrates C dV/dt = Ip - In with a finite input
ramp whose 20-80% time is iterated until it matches the gate's own output.
That is the delay a stage in a path actually sees.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from frontier.electrostatics import EPS0
from frontier.transistor import Nanosheet

RHO_CU_BULK = 1.68e-8  # ohm m
LAMBDA_CU = 39e-9  # m, room-temperature mean free path


@dataclass(frozen=True)
class Inverter:
    nmos: Nanosheet
    pmos: Nanosheet
    vdd: float = 0.70

    def input_capacitance(self) -> float:
        return self.nmos.gate_capacitance() + self.pmos.gate_capacitance()

    def self_load(self) -> float:
        """Diffusion + spacer on the output, both devices, plus one Miller Cgd.

        Average gain during the transition is about -1, so the gate-drain
        fringe is counted once more than the grounded-cap model.
        """
        extra_miller = self.nmos.spacer_capacitance_one_side() + self.pmos.spacer_capacitance_one_side()
        return (
            self.nmos.drain_parasitic_capacitance()
            + self.pmos.drain_parasitic_capacitance()
            + extra_miller
        )

    def load(self, fanout: float, wire: float = 0.0) -> float:
        return fanout * self.input_capacitance() + self.self_load() + wire

    def average_current_delay(self, capacitance: float) -> tuple[float, float, float]:
        """Step-input 50% delays (fall, rise, average) in seconds."""
        v = self.vdd
        i_n = 0.5 * (
            self.nmos.current(v, v) + self.nmos.current(v, 0.5 * v)
        )
        i_p = 0.5 * (
            self.pmos.current(v, v) + self.pmos.current(v, 0.5 * v)
        )
        if i_n <= 0 or i_p <= 0:
            raise RuntimeError("transistor current is zero at the delay bias")
        t_fall = (capacitance * v / 2.0) / i_n
        t_rise = (capacitance * v / 2.0) / i_p
        return t_fall, t_rise, 0.5 * (t_fall + t_rise)

    def energy_cv2(self, capacitance: float) -> float:
        """Energy drawn from the supply to charge `capacitance` (joules)."""
        return capacitance * self.vdd ** 2

    def transient_delay(self, capacitance: float, dt: float = 2e-15, window: float = 40e-12) -> dict:
        """Self-consistent ramp-input 50% delay.

        Returns fall, rise, average, the matched 20-80% input slew, and the
        supply energy of one low-to-high plus the short-circuit of one
        high-to-low (a full cycle, excluding the CV^2 already stored).
        """
        slew = 2e-12
        result = {}
        for _ in range(6):
            fall = _transition(
                self, capacitance, slew, falling=True, dt=dt, window=window
            )
            rise = _transition(
                self, capacitance, slew, falling=False, dt=dt, window=window
            )
            result = {
                "fall": fall["delay"],
                "rise": rise["delay"],
                "average": 0.5 * (fall["delay"] + rise["delay"]),
                "slew_20_80": 0.5 * (fall["slew_20_80"] + rise["slew_20_80"]),
                "energy_cycle": rise["energy_from_supply"] + fall["energy_from_supply"],
                "energy_cv2": self.energy_cv2(capacitance),
            }
            slew = max(result["slew_20_80"], dt)
        return result


def _transition(
    gate: Inverter,
    capacitance: float,
    input_slew_20_80: float,
    falling: bool,
    dt: float,
    window: float,
) -> dict:
    """Integrate one transition. Input slews 0-100% over 20-80% time / 0.6."""
    vdd = gate.vdd
    t_ramp = input_slew_20_80 / 0.6
    v_out = vdd if falling else 0.0
    t_in_cross = None
    t_out_cross = None
    t_20 = None
    t_80 = None
    energy = 0.0
    steps = int(window / dt)
    for step in range(steps):
        t = step * dt
        if t_ramp <= 0:
            v_in = vdd
        else:
            v_in = vdd * min(1.0, t / t_ramp)
        # Falling output watches a rising input. Rising output watches a falling input.
        if not falling:
            v_in = vdd - v_in
        i_n = gate.nmos.current(v_in, max(v_out, 0.0))
        i_p = gate.pmos.current(vdd - v_in, max(vdd - v_out, 0.0))
        # Supply current is whatever the PMOS pulls from the rail.
        energy += vdd * i_p * dt
        dv = (i_p - i_n) / capacitance * dt
        v_next = min(vdd, max(0.0, v_out + dv))
        if t_in_cross is None and v_in >= 0.5 * vdd:
            t_in_cross = t
        target_out = 0.5 * vdd
        crossed = (v_out >= target_out >= v_next) or (v_out <= target_out <= v_next)
        if t_out_cross is None and t_in_cross is not None and crossed:
            frac = 0.0
            if v_next != v_out:
                frac = (target_out - v_out) / (v_next - v_out)
            t_out_cross = t + frac * dt
        # 20/80 of the output swing, direction-aware.
        level_20 = 0.8 * vdd if falling else 0.2 * vdd
        level_80 = 0.2 * vdd if falling else 0.8 * vdd
        if t_20 is None and ((falling and v_next <= level_20) or (not falling and v_next >= level_20)):
            t_20 = t
        if t_80 is None and ((falling and v_next <= level_80) or (not falling and v_next >= level_80)):
            t_80 = t
        v_out = v_next
        if t_out_cross is not None and t_80 is not None and t > t_out_cross + 5e-12:
            break
    if t_in_cross is None or t_out_cross is None:
        raise RuntimeError("transition did not cross Vdd/2; increase the window or the drive")
    slew = dt if t_20 is None or t_80 is None else max(t_80 - t_20, dt)
    return {
        "delay": t_out_cross - t_in_cross,
        "slew_20_80": slew,
        "energy_from_supply": energy,
    }


def size_p_over_n(nmos: Nanosheet, vdd: float, fanout: float = 4.0) -> tuple[Inverter, float]:
    """Pick PMOS sheet width so FO4 rise and fall step-delays match.

    Returns the inverter and the width ratio Wp/Wn.
    """
    lo, hi = 0.6, 4.0
    best: tuple[Inverter, float] | None = None
    for _ in range(18):
        ratio = 0.5 * (lo + hi)
        gate = _inverter_with_ratio(nmos, ratio, vdd)
        fall, rise, _ = gate.average_current_delay(gate.load(fanout))
        best = (gate, ratio)
        if rise > fall:
            lo = ratio
        else:
            hi = ratio
    assert best is not None
    return best


def _inverter_with_ratio(nmos: Nanosheet, ratio: float, vdd: float) -> Inverter:
    from frontier.transistor import PMOS
    p_body = nmos.with_width(ratio * nmos.w_sheet).with_vt(nmos.vt0)
    pmos = Nanosheet(
        t_si=p_body.t_si,
        t_ox=p_body.t_ox,
        length=p_body.length,
        w_sheet=p_body.w_sheet,
        n_sheets=p_body.n_sheets,
        l_spacer=p_body.l_spacer,
        t_gap=p_body.t_gap,
        eps_r_spacer=p_body.eps_r_spacer,
        vt0=p_body.vt0,
        transport=PMOS,
        temperature_k=p_body.temperature_k,
    )
    return Inverter(nmos=nmos, pmos=pmos, vdd=vdd)


@dataclass(frozen=True)
class CopperWire:
    """One local signal wire. Resistivity includes surface and grain scattering."""

    length: float
    width: float = 12e-9
    height: float = 24e-9
    spacing: float = 12e-9
    vertical_gap: float = 12e-9
    eps_r: float = 2.7
    specularity: float = 0.5
    grain_reflectivity: float = 0.4

    def resistivity(self) -> float:
        # Fuchs-Sondheimer, thin-film approximation, plus Mayadas-Shatzkes
        # grain-boundary scattering with grain size equal to the width.
        w = self.width
        h = self.height
        lam = LAMBDA_CU
        surface = 1.0 + 0.75 * (1.0 - self.specularity) * lam * (1.0 / w + 1.0 / h)
        alpha = (lam / w) * self.grain_reflectivity / (1.0 - self.grain_reflectivity)
        # MS integral closed form for the resistivity ratio.
        if alpha < 1e-6:
            grain = 1.0
        else:
            denominator = 1.0 - 1.5 * alpha + 3.0 * alpha ** 2 - 3.0 * alpha ** 3 * math.log1p(1.0 / alpha)
            if denominator <= 0.05:
                raise RuntimeError("Mayadas-Shatzkes denominator collapsed; grain reflectivity is unphysical")
            grain = 1.0 / denominator
        return RHO_CU_BULK * surface * grain

    def resistance(self) -> float:
        return self.resistivity() * self.length / (self.width * self.height)

    def capacitance(self) -> float:
        """Sidewall pair plus one vertical plate, low-k dielectric."""
        eps = self.eps_r * EPS0
        per_length = eps * (2.0 * self.height / self.spacing + self.width / self.vertical_gap)
        return per_length * self.length

    def elmore_delay(self) -> float:
        """Distributed RC delay, 0.38 R C, driver resistance not included."""
        return 0.38 * self.resistance() * self.capacitance()


def logical_effort_units(delay_fo1: float, delay_fo4: float) -> tuple[float, float]:
    """Process delay unit and inverter parasitic delay from FO1 and FO4.

    With logical effort g = 1 for an inverter,
        d(h) = tau * (h + p)
        FO4 - FO1 = 3 tau
        p = FO1/tau - 1
    """
    tau = (delay_fo4 - delay_fo1) / 3.0
    if tau <= 0:
        raise RuntimeError("FO4 delay is not larger than FO1; capacitance model is inconsistent")
    p = delay_fo1 / tau - 1.0
    return tau, p
