"""The source as an optical system, from the power and the etendue already fixed.

The collector is an ellipsoid. One focus is the plasma. The other focus is
the intermediate-focus flange of the scanner. A ray that leaves the plasma
and hits the collector arrives at that flange.

The collector half-angle is 60 degrees, the same angle used for the plasma
radius. A Lambertian source sends a fraction sin(alpha)^2 of one hemisphere
into that cone.

This module does not size a droplet, a nozzle, or a drive-laser pulse.
The 5 percent conversion from drive-laser power to collected in-band light
stays an input. The collector reflectivity is the same 0.68 used for the
other multilayer mirrors.
"""

from __future__ import annotations

import math

HALF_ANGLE = math.radians(60.0)
# Design choices that set the size of the collector. The foci and the
# half-angle then fix the rim.
FOCUS_SEPARATION_M = 0.50
VERTEX_STANDOFF_M = 0.12
COLLECTOR_REFLECTIVITY = 0.68
ETENDUE_M2_SR = 3.3e-6


def ellipsoid() -> dict:
    """Semi-axes of the collector, in metres."""
    c = FOCUS_SEPARATION_M / 2.0
    a = c + VERTEX_STANDOFF_M
    b = math.sqrt(a * a - c * c)
    return {"a": a, "b": b, "c": c, "separation": FOCUS_SEPARATION_M}


def rim_radius_m(half_angle: float = HALF_ANGLE) -> float:
    """Radius of the collector rim, measured from the optical axis.

    Plasma focus at z = 0. Intermediate focus at z = separation.
    A ray at `half_angle` from the backward axis hits the ellipsoid.
    """
    shape = ellipsoid()
    a = shape["a"]
    c = shape["c"]
    separation = shape["separation"]
    # Point at distance t from the plasma, direction (sin alpha, 0, -cos alpha).
    # t + distance to the far focus = 2a.
    alpha = half_angle
    # Solve by scanning t. The near intersection is the collector.
    best = None
    t = 0.01
    while t < 2.0:
        x = t * math.sin(alpha)
        z = -t * math.cos(alpha)
        far = math.sqrt(x * x + (z - separation) ** 2)
        err = abs(t + far - 2.0 * a)
        if best is None or err < best[0]:
            best = (err, t, x)
        t += 0.0002
    if best is None or best[0] > 0.002:
        raise RuntimeError("collector rim did not land on the ellipsoid")
    return best[2]


def collected_fraction(half_angle: float = HALF_ANGLE) -> float:
    """Share of one Lambertian hemisphere that falls inside the collector cone."""
    return math.sin(half_angle) ** 2


def collector_absorbed_power(intermediate_focus_w: float) -> float:
    """In-band power the collector absorbs and must reject as heat."""
    incident = plasma_inband_power(intermediate_focus_w)
    return incident * (1.0 - COLLECTOR_REFLECTIVITY)


def plasma_inband_power(intermediate_focus_w: float) -> float:
    """In-band power the plasma must emit into the collector.

    Intermediate focus is after one collector reflection.
    """
    return intermediate_focus_w / COLLECTOR_REFLECTIVITY


def edge_budget_nm(space_left_nm: float = 7.55) -> dict:
    """What overlay and resist blur may still consume.

    Photon noise already used part of the 11 nm space. 7.55 nm is what
    remains before facing edges touch. Overlay and blur share that remainder.
    """
    return {
        "space_left_nm": space_left_nm,
        "rule": "3-sigma overlay plus resist blur must stay inside this remainder",
    }
