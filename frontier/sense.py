"""Latch sense amplifier on the same nanosheet as the bitcell.

The bitline hands the latch a small differential. The cross-coupled pair
then regenerates it. Two numbers decide whether 100 mV is enough:

The offset is the mismatch of the two inverter trip points. Each trip moves
as the thresholds move, weighted by transconductance,

    σ_trip = sqrt(gm_n² σ_n² + gm_p² σ_p²) / (gm_n + gm_p)

and the latch sees two independent inverters, so σ_offset = √2 σ_trip.
Pelgrom's σ_Vt = A_vt / sqrt(W L) is the same 1 mV·μm used on the bitcell.

The regeneration time constant is the node capacitance divided by the
cross-coupled transconductance. The textbook growth from the sensed
differential up to the rail is τ ln(Vdd / V_sense). The last part of a
real swing is no longer exponential, so this time is a lower bound.
"""

from __future__ import annotations

import math

from frontier.sram import sigma_vt
from frontier.transistor import Nanosheet


def transconductance(device: Nanosheet, vgs: float, vds: float, step: float = 1e-3) -> float:
    """∂Id/∂Vgs in siemens, at fixed Vds."""
    high = device.current(vgs + step, vds)
    low = device.current(max(vgs - step, 0.0), vds)
    span = step if vgs - step < 0 else 2.0 * step
    return (high - low) / span


def node_capacitance(nmos: Nanosheet, pmos: Nanosheet) -> float:
    """Capacitance on one latch node: own drains plus the other inverter's gates."""
    return (
        nmos.drain_parasitic_capacitance()
        + pmos.drain_parasitic_capacitance()
        + nmos.gate_capacitance()
        + pmos.gate_capacitance()
    )


def latch(nmos: Nanosheet, pmos: Nanosheet, vdd: float, v_sense: float) -> dict:
    bias = 0.5 * vdd
    gm_n = transconductance(nmos, bias, bias)
    gm_p = transconductance(pmos, bias, bias)
    gm = gm_n + gm_p
    if gm <= 0:
        raise RuntimeError("latch transconductance is not positive at mid-rail")
    sigma_n = sigma_vt(nmos)
    sigma_p = sigma_vt(pmos)
    sigma_trip = math.sqrt((gm_n * sigma_n) ** 2 + (gm_p * sigma_p) ** 2) / gm
    sigma_offset = math.sqrt(2.0) * sigma_trip
    capacitance = node_capacitance(nmos, pmos)
    tau = capacitance / gm
    if v_sense <= 0 or v_sense > vdd:
        raise ValueError("sense voltage must lie between 0 and Vdd")
    decide = tau * math.log(vdd / v_sense)
    return {
        "gm": gm,
        "sigma_offset": sigma_offset,
        "capacitance": capacitance,
        "tau": tau,
        "decide": decide,
        "nmos_width": nmos.w_sheet,
        "pmos_width": pmos.w_sheet,
    }


def size_latch(
    nmos: Nanosheet,
    pmos: Nanosheet,
    vdd: float,
    v_sense: float,
    ratio: float,
    sigmas: float = 6.0,
) -> dict:
    """Widen both devices, keeping Wp/Wn, until the sense signal clears `sigmas`.

    The pass condition is V_sense > sigmas × σ_offset.
    """
    width = nmos.w_sheet
    built = None
    for _ in range(24):
        n_try = nmos.with_width(width)
        p_try = pmos.with_width(width * ratio)
        built = latch(n_try, p_try, vdd, v_sense)
        if v_sense > sigmas * built["sigma_offset"]:
            built["passes"] = True
            return built
        width *= 1.25
    if built is None:
        raise RuntimeError("latch sizing did not run")
    built["passes"] = False
    return built
