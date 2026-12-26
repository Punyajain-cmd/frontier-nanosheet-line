"""Why the light is 13.5 nm, and how many photons a dose actually contains.

The wavelength is fixed by the mirror, not by a convenient laser line.
A Mo/Si multilayer reflects by Bragg interference. At near-normal incidence
the vacuum period that peaks at λ is λ/2. Real stacks sit close to that,
near 6.9 nm per pair, because the index of the layers pulls the peak.
Tin ions (roughly Sn⁸⁺ to Sn¹²⁺) have a dense band of emission there, which
is why the plasma is tin. This module does not design the droplet or the
drive laser. It counts photons, mirror bounces, and the power those bounces
force the source to deliver.

Reflectivity per mirror is an input, a typical measured Mo/Si peak near 0.68,
not a multilayer calculation. Optical constants would be required for that.
"""

from __future__ import annotations

import math

H_PLANCK = 6.62607015e-34  # J s
C_LIGHT = 2.99792458e8  # m/s
Q_E = 1.602176634e-19  # C
WAVELENGTH = 13.5e-9  # m


def photon_energy_j(wavelength: float = WAVELENGTH) -> float:
    return H_PLANCK * C_LIGHT / wavelength


def photon_energy_ev(wavelength: float = WAVELENGTH) -> float:
    return photon_energy_j(wavelength) / Q_E


def bragg_period(wavelength: float = WAVELENGTH) -> float:
    """Bilayer period for a first-order peak at normal incidence, vacuum Bragg law.

    m λ = 2 d sin θ, with m = 1 and θ = 90°, so d = λ/2.
    Refraction in Mo and Si shortens the period that actually peaks at 13.5 nm
    by a few percent relative to this vacuum value.
    """
    return wavelength / 2.0


def photons_in(area: float, dose_j_per_m2: float, absorbed_fraction: float, wavelength: float = WAVELENGTH) -> float:
    """Absorbed photons in `area` (m²) at a given incident dose."""
    if absorbed_fraction < 0 or absorbed_fraction > 1:
        raise ValueError("absorbed fraction must lie between 0 and 1")
    incident = dose_j_per_m2 * area / photon_energy_j(wavelength)
    return incident * absorbed_fraction


def photon_rate(power_w: float, wavelength: float = WAVELENGTH) -> float:
    """Photons per second carried by `power_w` of in-band light."""
    if power_w < 0:
        raise ValueError("power must be non-negative")
    return power_w / photon_energy_j(wavelength)


def drive_laser_power(intermediate_focus_power: float, in_band_efficiency: float) -> float:
    """Laser power implied by an in-band conversion efficiency.

    The efficiency is an input. Published tin laser-produced-plasma sources
    convert a few percent of the drive-laser energy into the collector's
    in-band light. This function does not compute that efficiency.
    """
    if not 0 < in_band_efficiency <= 1:
        raise ValueError("in-band efficiency must be in (0, 1]")
    return intermediate_focus_power / in_band_efficiency


def relative_shot_noise(photons: float) -> float:
    """σ_N / N for Poisson arrival. This is the floor under line-edge roughness."""
    if photons <= 0:
        raise ValueError("need at least one photon")
    return 1.0 / math.sqrt(photons)


def mirror_transmission(reflectivity: float, bounces: int) -> float:
    if not 0 < reflectivity <= 1:
        raise ValueError("reflectivity must be in (0, 1]")
    if bounces < 0:
        raise ValueError("bounces must be non-negative")
    return reflectivity ** bounces


def exposure_power(
    dose_j_per_m2: float,
    field_area: float,
    fields_per_wafer: int,
    wafers_per_hour: float,
    reflectivity: float,
    projection_mirrors: int,
    illuminator_mirrors: int,
    pellicle_two_pass: float,
    duty_cycle: float,
) -> dict:
    """Power at the wafer and at intermediate focus.

    Intermediate focus is after the collector and before the illuminator.
    From there the light hits the illuminator mirrors, the mask (one more
    multilayer), and the projection mirrors, and it crosses the pellicle
    twice. `duty_cycle` is the fraction of time the slit is actually exposing;
    stage turnaround takes the rest.
    """
    if not 0 < duty_cycle <= 1:
        raise ValueError("duty cycle must be in (0, 1]")
    if not 0 < pellicle_two_pass <= 1:
        raise ValueError("pellicle transmission must be in (0, 1]")
    energy_per_wafer = dose_j_per_m2 * field_area * fields_per_wafer
    wafer_power = energy_per_wafer * (wafers_per_hour / 3600.0)
    # Mask is a mirror too.
    bounces = projection_mirrors + illuminator_mirrors + 1
    transmission = mirror_transmission(reflectivity, bounces) * pellicle_two_pass
    # The source must cover the idle part of the scan cycle as well.
    source_power = wafer_power / transmission / duty_cycle
    return {
        "energy_per_wafer": energy_per_wafer,
        "wafer_power": wafer_power,
        "bounces": bounces,
        "transmission": transmission,
        "intermediate_focus_power": source_power,
    }
