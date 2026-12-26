"""Wide-nanosheet electrostatics from the symmetric double-gate scale length.

A wide sheet (sheet width much larger than body thickness) is a symmetric
double-gate body: the gate is on the top and bottom faces, and the sidewalls
are a small correction. This module solves that limit. Ignoring the sidewalls
makes short-channel control slightly worse than a real wrapped sheet, so the
swing and DIBL here are a conservative bound for a narrow sheet.

The eigenvalue problem is Taur's two-region scale length. In the undoped
subthreshold body both silicon and oxide satisfy Laplace's equation. Matching
the displacement field at the silicon/oxide interface gives

    tan(k t_ox) * tan(k t_si / 2) = eps_ox / eps_si

The generalized scale length is lambda = pi / k1, with k1 the smallest
positive root. Source and drain then disturb the barrier as exp(-k1 L / 2),
which is exp(-pi L / (2 lambda)).

The prefactor B that converts those boundary values into a barrier shift is
equation (5.36) of Taur's scale-length notes (the same closed form as
Liang & Taur). Swing is read from d(psi_min)/d(Vg). DIBL is the shift in the
gate voltage needed to hold the barrier fixed as Vds changes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

EPS0 = 8.854187817e-12  # F/m
Q_E = 1.602176634e-19  # C
K_B = 1.380649e-23  # J/K
EPS_SI = 11.7
EPS_OX = 3.9  # electrical oxide, because t_ox is an EOT
EG_SI = 1.12  # eV
VBI_INTRINSIC = EG_SI / 2.0  # V, abrupt-junction boundary used by the scale-length model


def thermal_voltage(temperature_k: float = 300.0) -> float:
    return K_B * temperature_k / Q_E


def scale_length(t_si: float, t_ox: float, eps_si: float = EPS_SI, eps_ox: float = EPS_OX) -> float:
    """Return the generalized scale length lambda (meters)."""
    k1 = lowest_wave_number(t_si, t_ox, eps_si, eps_ox)
    return math.pi / k1


def lowest_wave_number(t_si: float, t_ox: float, eps_si: float = EPS_SI, eps_ox: float = EPS_OX) -> float:
    """Smallest positive k satisfying the DG eigenvalue equation."""
    if t_si <= 0 or t_ox <= 0:
        raise ValueError("body and oxide thickness must be positive")
    ratio = eps_ox / eps_si
    # First pole of tan(k t_si / 2) or tan(k t_ox), whichever is closer.
    k_pole = min(math.pi / t_si, math.pi / (2.0 * t_ox))
    lo = 1e-6 / max(t_si, t_ox)
    hi = 0.999 * k_pole

    def residual(k: float) -> float:
        return math.tan(k * t_ox) * math.tan(k * t_si / 2.0) - ratio

    if residual(lo) * residual(hi) > 0:
        raise RuntimeError("scale-length root not bracketed; check thicknesses")
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if residual(lo) * residual(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def mode_prefactor(k: float, t_si: float, t_ox: float) -> float:
    """Dimensionless B in psi_min = Vg + 2 sqrt(b1 c1) exp(-k L / 2)."""
    sin_ox = math.sin(k * t_ox)
    if abs(sin_ox) < 1e-15:
        raise RuntimeError("mode prefactor hit a singular oxide eigenvalue")
    numerator = 2.0 * math.tan(k * t_ox) * math.sin(k * t_si / 2.0)
    denominator = (k ** 2) * t_ox * (
        t_si / 2.0 + t_ox * math.sin(k * t_si) / (sin_ox ** 2)
    )
    return numerator / denominator


def barrier_minimum(
    vgs: float,
    vds: float,
    length: float,
    k: float,
    prefactor: float,
    vbi: float = VBI_INTRINSIC,
) -> float:
    """Minimum channel potential (volts) along the center of the body.

    Gate voltage is referenced so that a long-channel undoped body sits at
    psi = Vgs. Source is at 0 V. Drain is at vds.
    """
    b1 = prefactor * (vbi - vgs)
    c1 = prefactor * (vds + vbi - vgs)
    # Sample the sinh solution. The barrier is a single minimum.
    steps = 400
    sinh_l = math.sinh(k * length)
    psi_min = float("inf")
    for i in range(steps + 1):
        y = length * i / steps
        psi = vgs + (b1 * math.sinh(k * (length - y)) + c1 * math.sinh(k * y)) / sinh_l
        if psi < psi_min:
            psi_min = psi
    return psi_min


def gate_coupling(vds: float, length: float, k: float, prefactor: float, vgs: float = 0.0) -> float:
    """d(psi_min)/d(Vgs) at the given bias. Long-channel value is 1."""
    # Analytical expression, Liang & Taur / Taur eq. (5.35). Used as the
    # primary result. A numerical derivative guards it in `integrity`.
    vbi = VBI_INTRINSIC
    bracket = 1.0
    denom = vbi + 0.5 * vds - vgs
    if abs(denom) > 1e-9:
        bracket = 1.0 + 0.125 * ((vds / denom) ** 2)
    return 1.0 - 2.0 * prefactor * bracket * math.exp(-0.5 * k * length)


def _gate_for_barrier(
    target: float,
    vds: float,
    length: float,
    k: float,
    prefactor: float,
) -> float:
    lo, hi = -0.4, 1.4
    for _ in range(70):
        mid = 0.5 * (lo + hi)
        psi = barrier_minimum(mid, vds, length, k, prefactor)
        if psi < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


@dataclass(frozen=True)
class Integrity:
    """Electrostatic integrity of one nanosheet body."""

    t_si: float
    t_ox: float
    length: float
    scale_length_m: float
    wave_number: float
    coupling: float  # d(psi)/d(Vg) at Vgs=0, Vds used for the swing
    swing_v_per_decade: float
    dibl_v_per_v: float
    temperature_k: float

    @property
    def swing_mv_per_decade(self) -> float:
        return 1000.0 * self.swing_v_per_decade

    @property
    def dibl_mv_per_v(self) -> float:
        return 1000.0 * self.dibl_v_per_v

    @property
    def length_over_scale(self) -> float:
        return self.length / self.scale_length_m

    @property
    def ideality(self) -> float:
        """Subthreshold ideality n = S / ((kT/q) ln 10). Equals 1 / coupling."""
        return 1.0 / self.coupling


def integrity(
    t_si: float,
    t_ox: float,
    length: float,
    vds: float = 0.70,
    temperature_k: float = 300.0,
) -> Integrity:
    """Swing at `vds` and DIBL between 50 mV and `vds`.

    Swing scales with temperature because kT does. The geometric coupling
    d(psi)/d(Vg) does not. DIBL here is the electrostatic threshold shift
    and is taken as temperature-independent.
    """
    k = lowest_wave_number(t_si, t_ox)
    lam = math.pi / k
    pref = mode_prefactor(k, t_si, t_ox)
    coupling = gate_coupling(vds, length, k, pref, vgs=0.0)

    # Numerical check of the same derivative. Fail loud if the closed form drifts.
    eps = 1e-4
    psi_hi = barrier_minimum(eps, vds, length, k, pref)
    psi_lo = barrier_minimum(-eps, vds, length, k, pref)
    coupling_num = (psi_hi - psi_lo) / (2.0 * eps)
    if abs(coupling_num - coupling) > 0.02:
        raise RuntimeError(
            f"analytical coupling {coupling:.4f} disagrees with numerical {coupling_num:.4f}"
        )
    if coupling <= 0.2 or coupling > 1.01:
        raise RuntimeError(f"unphysical gate coupling {coupling:.3f}; device is not a transistor")

    phi_t = thermal_voltage(temperature_k)
    swing = phi_t * math.log(10.0) / coupling

    # Hold the low-Vds barrier fixed and see how much Vgs must drop at high Vds.
    vds_low = 0.05
    target = barrier_minimum(0.25, vds_low, length, k, pref)
    vg_low = _gate_for_barrier(target, vds_low, length, k, pref)
    vg_high = _gate_for_barrier(target, vds, length, k, pref)
    dibl = (vg_low - vg_high) / (vds - vds_low)
    if dibl < -1e-4:
        raise RuntimeError("negative DIBL means the barrier solver ran backwards")

    return Integrity(
        t_si=t_si,
        t_ox=t_ox,
        length=length,
        scale_length_m=lam,
        wave_number=k,
        coupling=coupling,
        swing_v_per_decade=swing,
        dibl_v_per_v=max(0.0, dibl),
        temperature_k=temperature_k,
    )


def confinement_shift_ev(t_si: float, mass_ratio: float = 0.916) -> float:
    """Infinite-well ground state for a carrier confined across the sheet.

    The lowest ladder in a (100) silicon nanosheet uses the longitudinal mass
    (0.916 m0), so this shift is only tens of meV at 5 nm. It is an upper
    bound: real oxide barriers are finite and pull the level down. Reported,
    not forced into the threshold, so the electrical Vt stays a work-function choice.
    """
    h = 6.62607015e-34
    m = mass_ratio * 9.1093837e-31
    energy_j = (h ** 2) / (8.0 * m * t_si ** 2)
    return energy_j / Q_E
