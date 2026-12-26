"""Resist blur on the NA 0.55 aerial image, and what space it leaves for overlay.

The aerial image is the same scalar model used for the 11 nm half-pitch.
A Gaussian blur is applied to that image. NILS is recomputed on the blurred
edge. Photon noise is the same 0.100 already counted for an 11 nm by 3 nm edge.
"""

from __future__ import annotations

import math

from frontier.lithography import EUV_055, aerial_intensity, edge_placement

PITCH = 22e-9
HALF = 11e-9
NOISE = 0.100
SAMPLES = 221


def aerial_samples() -> tuple[list[float], list[float]]:
    xs = [2.0 * PITCH * i / (SAMPLES - 1) for i in range(SAMPLES)]
    ys = [aerial_intensity(x, PITCH, EUV_055) for x in xs]
    return xs, ys


def gaussian_blur(xs: list[float], ys: list[float], sigma_m: float) -> list[float]:
    if sigma_m <= 0:
        return list(ys)
    dx = xs[1] - xs[0]
    radius = max(1, int(math.ceil(4.0 * sigma_m / dx)))
    out = []
    for i in range(len(xs)):
        acc = 0.0
        weight = 0.0
        for k in range(-radius, radius + 1):
            j = i + k
            if j < 0 or j >= len(xs):
                continue
            g = math.exp(-0.5 * (k * dx / sigma_m) ** 2)
            acc += g * ys[j]
            weight += g
        out.append(acc / weight)
    return out


def nils_of(xs: list[float], ys: list[float]) -> float:
    edge = 0.25 * PITCH
    dx = xs[1] - xs[0]
    index = min(range(len(xs)), key=lambda i: abs(xs[i] - edge))
    if index <= 0 or index >= len(xs) - 1 or ys[index] <= 0:
        return 0.0
    derivative = (ys[index + 1] - ys[index - 1]) / (2.0 * dx)
    return abs(derivative) / ys[index] * HALF


def blur_row(sigma_nm: float, xs: list[float], ys: list[float]) -> dict:
    blurred = gaussian_blur(xs, ys, sigma_nm * 1e-9)
    nils = nils_of(xs, blurred)
    epe = edge_placement(HALF, nils, NOISE)
    if epe == float("inf"):
        left = float("-inf")
    else:
        left = (HALF - 6.0 * epe) * 1e9
    return {"sigma_nm": sigma_nm, "nils": nils, "epe_nm": epe * 1e9, "space_left_nm": left}


def sweep(sigmas_nm: tuple[float, ...] = (0.0, 1.0, 2.0, 3.0, 4.0, 5.0)) -> list[dict]:
    xs, ys = aerial_samples()
    return [blur_row(sigma, xs, ys) for sigma in sigmas_nm]
