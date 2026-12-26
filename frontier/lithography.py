"""What pitch a projection scanner can print, from the pupil and a grating.

The Rayleigh half-pitch is

    hp = k1 * wavelength / NA

k1 = 0.5 is the cutoff for coherent on-axis light and an equal line/space
grating: the first diffraction orders sit on the edge of the pupil and then
fall out. Dipole and other off-axis sources push useful patterning toward
k1 ≈ 0.25. Below that, a single exposure has no image.

The aerial image here is a 1D scalar, partially coherent calculation. A
circular source of partial coherence sigma is sampled along its diameter.
Each source point shifts the grating orders, a pupil of radius NA/lambda
keeps the orders that land inside it, and defocus adds the optical-path
phase (2 pi / lambda) * n * z * (1 - cos theta). Intensities add. This is
not a resist model and not a full Hopkins tensor; it is the interference
that sets the contrast the resist later has to live on.
"""

from __future__ import annotations

import cmath
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Source:
    """Illuminator fill in the pupil.

    `conventional` is a disk of radius `sigma` (in units of NA).
    `dipole` is two disks on the axis that resolves the grating, centered at
    ±`sigma_center` with radius `sigma_radius`. A dipole aimed halfway between
    the 0 and +1 diffraction orders is what lets a scanner print below the
    conventional cutoff. It only helps one pitch and one orientation.
    """

    kind: str = "conventional"
    sigma: float = 0.7
    sigma_center: float = 0.85
    sigma_radius: float = 0.12

    def __post_init__(self) -> None:
        if self.kind not in ("conventional", "dipole"):
            raise ValueError(f"unknown source {self.kind}")


def dipole_for_pitch(pitch: float, scanner: "Scanner", pole_radius: float = 0.12) -> Source:
    """Place the poles so the 0 and +1 orders sit symmetrically in the pupil."""
    f_cutoff = scanner.na / scanner.wavelength
    sigma_center = (0.5 / pitch) / f_cutoff
    # Keep the whole pole inside the illuminator pupil.
    sigma_center = min(max(sigma_center, pole_radius), 1.0 - pole_radius)
    return Source("dipole", sigma_center=sigma_center, sigma_radius=pole_radius)


@dataclass(frozen=True)
class Scanner:
    name: str
    wavelength: float  # m, vacuum
    na: float
    n_image: float  # refractive index on the wafer side of the lens
    sigma: float = 0.7  # conventional partial coherence

    @property
    def cutoff_half_pitch(self) -> float:
        """Coherent cutoff, k1 = 0.5."""
        return 0.5 * self.wavelength / self.na

    @property
    def depth_of_focus(self) -> float:
        """Rayleigh DOF, k2 = 1: lambda / NA^2, in the image medium roughly lambda/(n NA^2) is not used.

        The usual scanner rule of thumb is lambda / NA^2 with the vacuum wavelength.
        """
        return self.wavelength / (self.na ** 2)


ARF_IMMERSION = Scanner("193 nm immersion", wavelength=193e-9, na=1.35, n_image=1.44, sigma=0.7)
EUV_033 = Scanner("EUV NA 0.33", wavelength=13.5e-9, na=0.33, n_image=1.0, sigma=0.7)
EUV_055 = Scanner("EUV NA 0.55", wavelength=13.5e-9, na=0.55, n_image=1.0, sigma=0.7)


def half_pitch_k1(half_pitch: float, scanner: Scanner) -> float:
    return half_pitch * scanner.na / scanner.wavelength


def grating_coefficient(order: int, duty: float = 0.5) -> float:
    """Kirchhoff Fourier coefficient of a binary amplitude grating."""
    if order == 0:
        return duty
    return math.sin(math.pi * order * duty) / (math.pi * order)


def _disk_samples(center: float, radius: float, n_source: int) -> list[tuple[float, float]]:
    """1D samples of a circular source disk, weighted by the chord length."""
    if radius <= 0:
        return [(center, 1.0)]
    samples = []
    for i in range(n_source):
        fs = center - radius + (2.0 * radius) * (i + 0.5) / n_source
        chord = radius ** 2 - (fs - center) ** 2
        if chord > 0:
            samples.append((fs, math.sqrt(chord)))
    return samples


def source_samples(scanner: Scanner, source: Source | None, n_source: int) -> list[tuple[float, float]]:
    f_cutoff = scanner.na / scanner.wavelength
    fill = source or Source("conventional", sigma=scanner.sigma)
    if fill.kind == "conventional":
        return _disk_samples(0.0, fill.sigma * f_cutoff, n_source)
    pole = fill.sigma_radius * f_cutoff
    center = fill.sigma_center * f_cutoff
    return _disk_samples(-center, pole, n_source) + _disk_samples(center, pole, n_source)


def aerial_intensity(
    x: float,
    pitch: float,
    scanner: Scanner,
    defocus: float = 0.0,
    duty: float = 0.5,
    n_orders: int = 7,
    n_source: int = 21,
    source: Source | None = None,
) -> float:
    """Normalized image intensity at position x for an equal (or duty-cycle) line/space."""
    f_cutoff = scanner.na / scanner.wavelength
    samples = source_samples(scanner, source, n_source)
    acc = 0.0
    wsum = 0.0
    for fs, weight in samples:
        field = 0j
        for m in range(-n_orders, n_orders + 1):
            coeff = grating_coefficient(m, duty)
            if coeff == 0.0:
                continue
            f = fs + m / pitch
            if abs(f) > f_cutoff:
                continue
            direction = (scanner.wavelength / scanner.n_image) * f
            if abs(direction) >= 0.999:
                continue
            cos_theta = math.sqrt(1.0 - direction ** 2)
            phase = (2.0 * math.pi / scanner.wavelength) * scanner.n_image * defocus * (1.0 - cos_theta)
            field += coeff * cmath.exp(1j * phase) * cmath.exp(2j * math.pi * f * x)
        acc += weight * (abs(field) ** 2)
        wsum += weight
    if wsum == 0.0:
        return 0.0
    return acc / wsum


def contrast(
    pitch: float,
    scanner: Scanner,
    defocus: float = 0.0,
    duty: float = 0.5,
    source: Source | None = None,
) -> float:
    """Michelson contrast of a line/space image. Zero means the orders missed the pupil."""
    i_line = aerial_intensity(0.0, pitch, scanner, defocus=defocus, duty=duty, source=source)
    i_space = aerial_intensity(0.5 * pitch, pitch, scanner, defocus=defocus, duty=duty, source=source)
    total = i_line + i_space
    if total <= 0:
        return 0.0
    return (i_line - i_space) / total


def image_slope(
    pitch: float,
    scanner: Scanner,
    source: Source | None = None,
    defocus: float = 0.0,
) -> dict:
    """Slope of the aerial image at the geometric line edge.

    The edge of a 50% grating is at pitch/4. NILS is that logarithmic slope
    times the half-pitch. A flat image, orders missing the pupil, has NILS of 0.
    """
    edge = 0.25 * pitch
    dx = pitch / 500.0
    center = aerial_intensity(edge, pitch, scanner, defocus=defocus, source=source)
    right = aerial_intensity(edge + dx, pitch, scanner, defocus=defocus, source=source)
    left = aerial_intensity(edge - dx, pitch, scanner, defocus=defocus, source=source)
    if center <= 0:
        return {"intensity": 0.0, "ils_per_m": 0.0, "nils": 0.0}
    derivative = (right - left) / (2.0 * dx)
    ils = abs(derivative) / center
    half_pitch = 0.5 * pitch
    return {"intensity": center, "ils_per_m": ils, "nils": ils * half_pitch}


def edge_placement(half_pitch: float, nils: float, relative_noise: float) -> float:
    """Poisson edge placement from the optical slope.

    σ_x = (σ_I / I) / ILS, and NILS = ILS × half-pitch, so
    σ_x = half_pitch × (σ_I / I) / NILS.
    This is the photon floor. Resist blur adds to it.
    """
    if nils < 0.05:
        return float("inf")
    if relative_noise < 0:
        raise ValueError("relative noise must be non-negative")
    return half_pitch * relative_noise / nils


def pitches_for_contrast(
    scanner: Scanner,
    half_pitches: list[float],
    defocus: float = 0.0,
) -> list[tuple[float, float, float]]:
    """Return (half_pitch, k1, contrast) rows."""
    rows = []
    for hp in half_pitches:
        pitch = 2.0 * hp
        rows.append((hp, half_pitch_k1(hp, scanner), contrast(pitch, scanner, defocus=defocus)))
    return rows
