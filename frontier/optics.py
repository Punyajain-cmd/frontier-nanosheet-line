"""Mo/Si multilayer mirror, focus window, and stage motion.

The multilayer uses the Parratt recursion with optical constants computed
from the Henke atomic scattering factors. The ideal stack has sharp
interfaces. Interface roughness is applied with the Nevot-Croce factor.
The scanner power budget keeps its measured 0.68 reflectivity.
"""

from __future__ import annotations

import cmath
import math

from frontier.lithography import EUV_055, contrast, image_slope

R_E = 2.8179403262e-15
N_A = 6.02214076e23

# Henke, Gullikson, and Davis, Atomic Data and Nuclear Data Tables 54, 181 (1993).
# (wavelength nm, f1, f2), interpolated from the tabulated energies.
SI_F = (
    (12.8, -1.1982, 0.48815),
    (13.0, -0.6302, 0.47521),
    (13.2, -0.2207, 0.46371),
    (13.4, 0.1035, 0.45266),
    (13.5, 0.2449, 0.44729),
    (13.6, 0.3740, 0.44275),
    (13.8, 0.6057, 0.43530),
    (14.0, 0.8070, 0.42908),
    (14.2, 0.9846, 0.42304),
)
MO_F = (
    (12.8, 13.9266, 1.12655),
    (13.0, 14.1011, 1.14193),
    (13.2, 14.2752, 1.16779),
    (13.4, 14.4491, 1.20408),
    (13.5, 14.5339, 1.22740),
    (13.6, 14.6151, 1.24636),
    (13.8, 14.7941, 1.29008),
    (14.0, 14.9669, 1.34567),
    (14.2, 15.1465, 1.40190),
)
SI_ATOMS = 2330.0 / 0.0280855 * N_A
MO_ATOMS = 10220.0 / 0.09595 * N_A
# Molybdenum fraction of the bilayer. The usual Mo/Si design value.
GAMMA = 0.4


def _factors(table, wl_nm: float) -> tuple[float, float]:
    if wl_nm <= table[0][0]:
        return table[0][1], table[0][2]
    for (w0, a0, b0), (w1, a1, b1) in zip(table, table[1:]):
        if wl_nm <= w1:
            t = (wl_nm - w0) / (w1 - w0)
            return a0 + t * (a1 - a0), b0 + t * (b1 - b0)
    return table[-1][1], table[-1][2]


def index(material: str, wl_nm: float = 13.5) -> complex:
    table, atoms = (SI_F, SI_ATOMS) if material == "Si" else (MO_F, MO_ATOMS)
    f1, f2 = _factors(table, wl_nm)
    lam = wl_nm * 1e-9
    k = R_E * lam * lam / (2.0 * math.pi) * atoms
    return complex(1.0 - k * f1, k * f2)


def reflectivity(
    period_nm: float,
    pairs: int,
    wl_nm: float = 13.5,
    gamma: float = GAMMA,
    roughness_nm: float = 0.0,
    angle_deg: float = 0.0,
) -> float:
    """Parratt recursion for a Mo/Si stack on silicon, s polarization."""
    n_si, n_mo = index("Si", wl_nm), index("Mo", wl_nm)
    layers = [(complex(1.0), 0.0)]
    for _ in range(pairs):
        layers.append((n_si, (1.0 - gamma) * period_nm))
        layers.append((n_mo, gamma * period_nm))
    layers.append((n_si, 0.0))
    k0 = 2.0 * math.pi / wl_nm
    kx = k0 * math.sin(math.radians(angle_deg))
    kz = [cmath.sqrt((k0 * n) ** 2 - kx * kx) for n, _ in layers]
    r = 0j
    for i in range(len(layers) - 2, -1, -1):
        fresnel = (kz[i] - kz[i + 1]) / (kz[i] + kz[i + 1])
        if roughness_nm > 0:
            fresnel *= cmath.exp(-2.0 * kz[i] * kz[i + 1] * roughness_nm**2)
        r = (fresnel + r) / (1.0 + fresnel * r)
        if i > 0:
            r *= cmath.exp(2j * kz[i] * layers[i][1])
    return abs(r) ** 2


def best_period(pairs: int = 40, wl_nm: float = 13.5) -> tuple[float, float]:
    best = (0.0, 0.0)
    for i in range(0, 81):
        period = 6.70 + 0.005 * i
        value = reflectivity(period, pairs, wl_nm)
        if value > best[1]:
            best = (period, value)
    return best


def roughness_for(target: float, period_nm: float, pairs: int = 40) -> float:
    lo, hi = 0.0, 1.5
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        if reflectivity(period_nm, pairs, roughness_nm=mid) > target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def bandwidth(period_nm: float, pairs: int = 40) -> float:
    """Full width at half maximum of the reflectance peak, in nm."""
    grid = [12.8 + 0.01 * i for i in range(141)]
    values = [reflectivity(period_nm, pairs, w) for w in grid]
    half = 0.5 * max(values)
    inside = [w for w, v in zip(grid, values) if v >= half]
    return inside[-1] - inside[0]


def focus_window(half_pitch: float = 11e-9, nils_floor: float = 1.5) -> dict:
    """Defocus range over which NILS stays above `nils_floor`."""
    pitch = 2.0 * half_pitch
    rows = []
    for step in range(0, 13):
        z = step * 5e-9
        rows.append((z, contrast(pitch, EUV_055, defocus=z), image_slope(pitch, EUV_055, defocus=z)["nils"]))
    limit = 0.0
    for (z0, _, n0), (z1, _, n1) in zip(rows, rows[1:]):
        if n0 >= nils_floor > n1:
            limit = z0 + (z1 - z0) * (n0 - nils_floor) / (n0 - n1)
            break
        if n1 >= nils_floor:
            limit = z1
    return {"rows": rows, "half_range": limit, "floor": nils_floor, "rayleigh": EUV_055.depth_of_focus}


def stage_motion(speed: float, scan_length: float, duty: float = 0.30, reduction: float = 4.0) -> dict:
    """Acceleration needed to turn the stage around inside the idle time.

    The idle time per field is the expose time times (1-duty)/duty.
    A turnaround decelerates and reaccelerates, each over half that time.
    """
    expose = scan_length / speed
    idle = expose * (1.0 - duty) / duty
    accel = speed / (0.5 * idle)
    overshoot = 0.5 * speed * (0.5 * idle)
    return {
        "expose": expose,
        "idle": idle,
        "accel": accel,
        "overshoot": overshoot,
        "reticle_speed": reduction * speed,
        "reticle_accel": reduction * accel,
    }


def mirror_heat(if_power: float, reflectivity_each: float = 0.68, bounces: int = 11) -> list[float]:
    """In-band power absorbed by each successive mirror."""
    heats = []
    power = if_power
    for _ in range(bounces):
        heats.append(power * (1.0 - reflectivity_each))
        power *= reflectivity_each
    return heats
