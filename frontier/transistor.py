"""Nanosheet transistor: electrostatics from `electrostatics`, current from the virtual source.

The virtual-source picture (Lundstrom, Khakifirooz, Antoniadis) says the
on-current is the inversion charge at the top of the barrier times the
velocity at which carriers leave that point:

    I = W * Q_inv(Vgs_internal, Vds_internal) * v_inj * F_sat

Q_inv uses one expression from subthreshold through strong inversion,

    Q = C_inv * n * phi_t * ln(1 + exp((Vgs - Vt) / (n phi_t)))

so the off-current is the same device, not a separate diode formula.
Series resistance is solved self-consistently because at this gate length
the external drop is a large piece of Vdd.

Threshold at low Vds is a gate-work-function choice. Geometry, through
`Integrity`, sets the swing and the DIBL that lowers that threshold as Vds rises.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

from frontier.electrostatics import EPS0, EPS_OX, Integrity, integrity, thermal_voltage


@lru_cache(maxsize=128)
def _integrity_cached(t_si: float, t_ox: float, length: float, temperature_k: float, vds: float) -> Integrity:
    return integrity(t_si, t_ox, length, vds=vds, temperature_k=temperature_k)

# Inversion charge sits a fraction of a nanometer off the oxide interface
# (dark space + centroid). Added to EOT when computing C_inv.
CENTROID_M = 0.45e-9


def _ln1pexp(eta: float) -> float:
    """ln(1 + exp(eta)) without overflow."""
    if eta > 40.0:
        return eta
    if eta < -40.0:
        return math.exp(eta)
    return math.log1p(math.exp(eta))


@dataclass(frozen=True)
class Transport:
    """Carrier parameters. Width-normalized resistance is total source + drain."""

    v_inj: float  # m/s, injection velocity at the virtual source
    mobility: float  # m^2 / V / s, apparent mobility that sets Vdsat
    r_sd: float  # ohm * m, (R_source + R_drain) * W_eff
    beta: float = 1.8  # saturation smoothing exponent


# Public-literature magnitudes for a silicon nanosheet, not a fitted PDK.
NMOS = Transport(v_inj=1.15e5, mobility=0.020, r_sd=200e-6)
PMOS = Transport(v_inj=0.80e5, mobility=0.008, r_sd=250e-6)


@dataclass(frozen=True)
class Nanosheet:
    t_si: float = 5e-9
    t_ox: float = 0.9e-9  # EOT
    length: float = 14e-9
    w_sheet: float = 22e-9
    n_sheets: int = 3
    l_spacer: float = 5e-9
    t_gap: float = 10e-9  # vertical suspension gap replaced by the gate
    eps_r_spacer: float = 4.0
    vt0: float = 0.28  # low-Vds threshold, set by the metal work function
    transport: Transport = NMOS
    temperature_k: float = 300.0

    def electrostatics(self, vds: float = 0.70) -> Integrity:
        # Swing and DIBL are device constants, taken at 0.7 V. The threshold
        # still moves with the instantaneous drain voltage through Vt0 - DIBL*Vds.
        # Re-solving Poisson at every bias made the coefficient a moving secant
        # and dominated the runtime.
        del vds
        return _integrity_cached(self.t_si, self.t_ox, self.length, self.temperature_k, 0.70)

    @property
    def perimeter(self) -> float:
        """Gated perimeter of one sheet. Corners are not rounded."""
        return 2.0 * (self.w_sheet + self.t_si)

    @property
    def width_eff(self) -> float:
        return self.n_sheets * self.perimeter

    @property
    def c_inv(self) -> float:
        """Inversion capacitance per unit area (F/m^2)."""
        return EPS_OX * EPS0 / (self.t_ox + CENTROID_M)

    def with_width(self, w_sheet: float) -> "Nanosheet":
        return Nanosheet(
            t_si=self.t_si,
            t_ox=self.t_ox,
            length=self.length,
            w_sheet=w_sheet,
            n_sheets=self.n_sheets,
            l_spacer=self.l_spacer,
            t_gap=self.t_gap,
            eps_r_spacer=self.eps_r_spacer,
            vt0=self.vt0,
            transport=self.transport,
            temperature_k=self.temperature_k,
        )

    def with_vt(self, vt0: float) -> "Nanosheet":
        return Nanosheet(
            t_si=self.t_si,
            t_ox=self.t_ox,
            length=self.length,
            w_sheet=self.w_sheet,
            n_sheets=self.n_sheets,
            l_spacer=self.l_spacer,
            t_gap=self.t_gap,
            eps_r_spacer=self.eps_r_spacer,
            vt0=vt0,
            transport=self.transport,
            temperature_k=self.temperature_k,
        )

    def with_temperature(self, temperature_k: float) -> "Nanosheet":
        return Nanosheet(
            t_si=self.t_si,
            t_ox=self.t_ox,
            length=self.length,
            w_sheet=self.w_sheet,
            n_sheets=self.n_sheets,
            l_spacer=self.l_spacer,
            t_gap=self.t_gap,
            eps_r_spacer=self.eps_r_spacer,
            vt0=self.vt0,
            transport=self.transport,
            temperature_k=temperature_k,
        )

    def threshold(self, vds_internal: float, info: Integrity | None = None) -> float:
        info = info or self.electrostatics(max(vds_internal, 0.05))
        return self.vt0 - info.dibl_v_per_v * vds_internal

    def charge_density(self, vgs_internal: float, vds_internal: float, info: Integrity | None = None) -> float:
        """Mobile charge per unit area (C/m^2), positive."""
        info = info or self.electrostatics()
        phi = thermal_voltage(self.temperature_k)
        n = info.ideality
        vt = self.threshold(vds_internal, info)
        eta = (vgs_internal - vt) / (n * phi)
        return self.c_inv * n * phi * _ln1pexp(eta)

    def _resistances(self) -> tuple[float, float]:
        """Source and drain resistances (ohms), split equally."""
        r_total = self.transport.r_sd / self.width_eff
        return 0.5 * r_total, 0.5 * r_total

    def intrinsic_current(self, vgs_internal: float, vds_internal: float, info: Integrity | None = None) -> float:
        """Current before series resistance (amperes)."""
        if vds_internal <= 0:
            return 0.0
        info = info or self.electrostatics()
        q = self.charge_density(vgs_internal, vds_internal, info)
        vdsat = self.transport.v_inj * self.length / self.transport.mobility
        ratio = vds_internal / vdsat
        beta = self.transport.beta
        f_sat = ratio / (1.0 + ratio ** beta) ** (1.0 / beta)
        return self.width_eff * q * self.transport.v_inj * f_sat

    def current(self, vgs: float, vds: float) -> float:
        """Drain current (amperes) with source/drain resistance solved in the loop.

        Voltages are magnitudes. A PMOS is a separate `Nanosheet` with PMOS
        transport; the caller passes |Vgs| and |Vds|.
        """
        if vds <= 0:
            return 0.0
        rs, rd = self._resistances()
        info = self.electrostatics(vds)
        i = 0.0
        i_ceiling = 0.999 * vds / (rs + rd)
        for _ in range(50):
            vgsi = vgs - i * rs
            vdsi = vds - i * (rs + rd)
            if vdsi < 1e-6:
                vdsi = 1e-6
            inew = min(self.intrinsic_current(vgsi, vdsi, info), i_ceiling)
            i_next = 0.45 * i + 0.55 * inew
            if abs(i_next - i) <= 1e-15 + 1e-4 * max(i_next, 1e-18):
                return max(0.0, i_next)
            i = i_next
        return max(0.0, i)

    def current_per_width(self, vgs: float, vds: float) -> float:
        """A/m, which is numerically equal to uA/um."""
        return self.current(vgs, vds) / self.width_eff

    # --- capacitance, geometric, no fitted fringe coefficient ---

    def channel_capacitance(self) -> float:
        """Intrinsic gate-to-channel capacitance (F) at strong inversion."""
        return self.c_inv * self.width_eff * self.length

    def spacer_capacitance_one_side(self) -> float:
        """Gate-to-epi capacitance across one spacer (F).

        Parallel plate of the stacked-sheet sidewall, plus a conformal fringe
        along the gated perimeter. Low-k spacer dielectric.
        """
        eps = self.eps_r_spacer * EPS0
        height = self.n_sheets * self.t_si + (self.n_sheets - 1) * self.t_gap
        plate = eps * self.w_sheet * height / self.l_spacer
        # Conformal fringe ~ (eps * perimeter_total / pi) * ln(1 + spacer/EOT).
        fringe = (eps * self.width_eff / math.pi) * math.log1p(self.l_spacer / self.t_ox)
        return plate + fringe

    def drain_junction_capacitance(self) -> float:
        """Depletion capacitance of the drain epi into a 3 nm abrupt junction (F)."""
        eps_si = 11.7 * EPS0
        w_dep = 3e-9
        area = self.n_sheets * self.w_sheet * self.t_si
        return eps_si * area / w_dep

    def gate_capacitance(self) -> float:
        """Capacitance seen looking into the gate, output held (F).

        Channel plus both spacers. Used as the fanout load.
        """
        return self.channel_capacitance() + 2.0 * self.spacer_capacitance_one_side()

    def drain_parasitic_capacitance(self) -> float:
        """Capacitance on the drain node that does not go to a fanout gate (F)."""
        return self.spacer_capacitance_one_side() + self.drain_junction_capacitance()


def fit_vt_for_ioff(device: Nanosheet, ioff_per_width: float, vdd: float) -> Nanosheet:
    """Choose the low-Vds threshold so I(Vgs=0, Vds=Vdd)/W equals the target (A/m)."""
    lo, hi = 0.02, 0.70

    def leakage(vt: float) -> float:
        return device.with_vt(vt).current_per_width(0.0, vdd)

    if leakage(lo) < ioff_per_width or leakage(hi) > ioff_per_width:
        raise RuntimeError(
            f"Ioff target {ioff_per_width:.3e} A/m is outside the Vt sweep "
            f"({leakage(hi):.3e} .. {leakage(lo):.3e})"
        )
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        if leakage(mid) > ioff_per_width:
            lo = mid
        else:
            hi = mid
    return device.with_vt(0.5 * (lo + hi))
