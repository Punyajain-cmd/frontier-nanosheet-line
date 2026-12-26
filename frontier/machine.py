"""The scanner as an optical and mechanical system, from the numbers we already have.

Three constraints close the machine.

Vacuum. 13.5 nm light is absorbed by air. The anchor is a published path:
at 10 mbar, 30% of the light is gone after 2 m (Banine, EUV lithography:
historical perspective and road ahead, 2014). Absorption scales with
pressure. The coefficient below is that measurement, not a cross-section
calculation. Production tools use a few pascals of hydrogen rather than air;
hydrogen is more transparent and is not what this coefficient describes.

Etendue. A scanner can accept only
    G = A_slit * pi * NA^2
of phase space. Power outside that etendue never reaches the wafer. A
Lambertian plasma of area A seen by a collector of half-angle alpha fills
    G = A * pi * sin(alpha)^2
so the plasma has a maximum diameter once G and the collector angle are chosen.
The 1 to 3.3 mm^2 sr band is the acceptance quoted for high-volume scanners.

Scan. Dose, cross-scan slit length, and power on the wafer fix the stage
speed. The slit width in the scan direction cancels: a wider slit is dimmer
by the same factor that a point spends longer inside it.
"""

from __future__ import annotations

import math

# Banine: 30% lost over 2 m at 10 mbar.
REFERENCE_PRESSURE_PA = 10.0 * 100.0  # 10 mbar
REFERENCE_LENGTH_M = 2.0
REFERENCE_TRANSMISSION = 0.70
MU_AT_REFERENCE = -math.log(REFERENCE_TRANSMISSION) / REFERENCE_LENGTH_M

# Acceptance quoted for HVM scanners, mm^2 converted at the call site.
ETENDUE_HVM_M2_SR = (1.0e-6, 3.3e-6)


def absorption_per_meter(pressure_pa: float) -> float:
    """Linear absorption coefficient of air at 13.5 nm, scaled from the anchor."""
    if pressure_pa < 0:
        raise ValueError("pressure must be non-negative")
    return MU_AT_REFERENCE * (pressure_pa / REFERENCE_PRESSURE_PA)


def transmission(length_m: float, pressure_pa: float) -> float:
    """Fraction of 13.5 nm light left after `length_m` of air at `pressure_pa`."""
    if length_m < 0:
        raise ValueError("length must be non-negative")
    return math.exp(-absorption_per_meter(pressure_pa) * length_m)


def pressure_for_transmission(length_m: float, wanted: float) -> float:
    """Air pressure that leaves a fraction `wanted` of the light over `length_m`."""
    if length_m <= 0:
        raise ValueError("length must be positive")
    if not 0 < wanted < 1:
        raise ValueError("transmission must lie between 0 and 1")
    mu = -math.log(wanted) / length_m
    return REFERENCE_PRESSURE_PA * mu / MU_AT_REFERENCE


def pupil_etendue(slit_area_m2: float, na: float, sigma: float = 1.0) -> float:
    """Etendue of a slit filling a pupil of numerical aperture NA to partial coherence sigma.

    G = A * pi * (sigma * NA)^2. Sigma of 1 is the whole pupil.
    """
    if slit_area_m2 <= 0 or na <= 0:
        raise ValueError("slit area and NA must be positive")
    if not 0 < sigma <= 1:
        raise ValueError("sigma must lie in (0, 1]")
    return slit_area_m2 * math.pi * (sigma * na) ** 2


def slit_area_for_etendue(etendue: float, na: float, sigma: float = 1.0) -> float:
    if etendue <= 0:
        raise ValueError("etendue must be positive")
    return etendue / (math.pi * (sigma * na) ** 2)


def plasma_area(etendue: float, half_angle_rad: float) -> float:
    """Area of a Lambertian source that exactly fills `etendue` into a collector cone.

    G = A * pi * sin(alpha)^2, so A = G / (pi sin^2 alpha).
    """
    if etendue <= 0:
        raise ValueError("etendue must be positive")
    if not 0 < half_angle_rad < math.pi / 2:
        raise ValueError("collector half-angle must lie between 0 and 90 degrees")
    s = math.sin(half_angle_rad)
    return etendue / (math.pi * s * s)


def plasma_radius(etendue: float, half_angle_rad: float) -> float:
    """Radius of a circular plasma with that area."""
    return math.sqrt(plasma_area(etendue, half_angle_rad) / math.pi)


def radiance(power_w: float, etendue: float) -> float:
    """W / m^2 / sr that `power_w` represents inside `etendue`."""
    if power_w < 0 or etendue <= 0:
        raise ValueError("power must be non-negative and etendue positive")
    return power_w / etendue


def scan_speed(expose_power_w: float, cross_scan_length_m: float, dose_j_per_m2: float) -> float:
    """Stage speed that delivers `dose` at `expose_power_w` through a slit of length `cross_scan_length_m`.

    The slit width along the scan cancels. A wider slit spreads the same power
    over more area and a point spends proportionally longer in the beam.
    """
    if expose_power_w <= 0 or cross_scan_length_m <= 0 or dose_j_per_m2 <= 0:
        raise ValueError("power, slit length, and dose must be positive")
    return expose_power_w / (cross_scan_length_m * dose_j_per_m2)
