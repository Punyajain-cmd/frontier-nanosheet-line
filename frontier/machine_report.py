"""Numbers for the vacuum column, the etendue, and the stage.

    python -m frontier.machine_report
"""

from __future__ import annotations

import math
import os
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MPLBACKEND", "Agg")

from frontier.advance import SENSE
from frontier.circuit import CopperWire, size_p_over_n
from frontier.design import VDD, build_nmos
from frontier.euv import exposure_power
from frontier.machine import (
    ETENDUE_HVM_M2_SR,
    plasma_radius,
    pressure_for_transmission,
    pupil_etendue,
    radiance,
    scan_speed,
    slit_area_for_etendue,
    transmission,
)
from frontier.sense import latch
from frontier.sram import bitline, high_density_cell

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
PATH_M = 5.0  # illuminator plus projection, a column length we choose
NA = 0.33
NA_HIGH = 0.55
CROSS_SCAN_M = 26e-3
DOSE = 300.0  # J/m^2, 30 mJ/cm^2, same dose as the photon budget
FIELD_SCAN_M = 33e-3
COLLECTOR_HALF_ANGLE = math.radians(60.0)


def scenario_power() -> dict:
    """Same expose scenario as the photon budget: 150 wafers/hour, 30% duty."""
    return exposure_power(
        dose_j_per_m2=DOSE,
        field_area=CROSS_SCAN_M * FIELD_SCAN_M,
        fields_per_wafer=100,
        wafers_per_hour=150,
        reflectivity=0.68,
        projection_mirrors=6,
        illuminator_mirrors=4,
        pellicle_two_pass=1.0,  # the line has no pellicle
        duty_cycle=0.30,
    )


def time_ledger() -> dict:
    nmos = build_nmos()
    gate, _ratio = size_p_over_n(nmos, VDD)
    fall, rise, fo4 = gate.average_current_delay(gate.load(4.0))
    wire = CopperWire(length=1e-3, width=12e-9, height=24e-9, spacing=12e-9)
    cell = high_density_cell(VDD)
    column = bitline(cell, 256, SENSE)
    amp = latch(gate.nmos, gate.pmos, VDD, SENSE)
    del fall, rise
    return {
        "fo4": fo4,
        "bitline": column["delay"],
        "sense": amp["decide"],
        "wire_1mm": wire.elmore_delay(),
    }


def build_text() -> str:
    power = scenario_power()
    expose_w = power["wafer_power"] / 0.30
    speed = scan_speed(expose_w, CROSS_SCAN_M, DOSE)
    field_time = FIELD_SCAN_M / speed
    p_air = pressure_for_transmission(PATH_M, 0.99)
    g_lo, g_hi = ETENDUE_HVM_M2_SR
    area_hi = slit_area_for_etendue(g_hi, NA)
    slit_w = area_hi / CROSS_SCAN_M
    radius = plasma_radius(g_hi, COLLECTOR_HALF_ANGLE)
    radius_tight = plasma_radius(g_lo, COLLECTOR_HALF_ANGLE)
    bright = radiance(power["intermediate_focus_power"], g_hi)
    # High-NA: same etendue, so the slit area must shrink as NA^2 grows.
    area_ratio = (NA_HIGH / NA) ** 2
    times = time_ledger()
    lines = []
    w = lines.append
    w("Scanner column, etendue, and stage")
    w("")
    w("Vacuum, from the 10 mbar / 2 m / 30% loss anchor")
    w(f"  transmission, 1 atm, {PATH_M:.0f} m          {transmission(PATH_M, 101325.0):.2e}")
    w(f"  transmission, 10 mbar, 2 m        {transmission(2.0, 1000.0):.2f}    (the anchor)")
    w(f"  air pressure for 99% over {PATH_M:.0f} m   {p_air:.1f} Pa")
    w("  At atmospheric pressure the column is opaque. A few tens of pascals of air")
    w("  leave the light intact. The optical path is a vacuum system for that reason.")
    w("")
    w("Etendue the scanner can accept")
    w(f"  published HVM band             {g_lo*1e6:.1f} to {g_hi*1e6:.1f} mm^2 sr")
    w(f"  slit area at {g_hi*1e6:.1f} mm^2 sr, NA {NA:.2f}    {area_hi*1e6:.2f} mm^2")
    w(f"  so a {CROSS_SCAN_M*1e3:.0f} mm slit is              {slit_w*1e3:.2f} mm wide in the scan direction")
    w(f"  plasma radius, 60 deg collector, at the wide end of the band    {radius*1e3:.2f} mm")
    w(f"  plasma radius at the narrow end of the band                     {radius_tight*1e3:.2f} mm")
    w(f"  radiance of {power['intermediate_focus_power']:.0f} W in {g_hi*1e6:.1f} mm^2 sr          {bright/1e6:.1f} W/mm^2/sr")
    w("  The plasma is a sub-millimeter source. A larger plasma throws light")
    w("  outside the etendue, and that light never reaches the wafer.")
    w(f"  Raising NA from {NA:.2f} to {NA_HIGH:.2f} multiplies etendue by {area_ratio:.2f} at fixed slit area.")
    w(f"  Holding etendue fixed therefore shrinks the field by {area_ratio:.2f}x. A half field")
    w("  only gives 2x, which is why the high-NA tool also squeezes one axis of the pupil.")
    w("")
    w("Stage")
    w(f"  power on the wafer while exposing     {expose_w:.2f} W")
    w(f"  scan speed                            {speed:.2f} m/s")
    w(f"  time to cross the {FIELD_SCAN_M*1e3:.0f} mm field         {field_time*1e3:.0f} ms")
    w("  Speed is power divided by slit length and dose. Slit width cancels.")
    w("")
    w("Time, from the transistor up to one exposed field")
    w(f"  fanout-of-4 gate          {times['fo4']*1e12:.2f} ps")
    w(f"  256-cell bitline          {times['bitline']*1e12:.1f} ps")
    w(f"  sense latch, minimum      {times['sense']*1e12:.2f} ps")
    w(f"  1 mm wire, Elmore         {times['wire_1mm']*1e9:.1f} ns")
    w(f"  one field, this dose      {field_time*1e3:.0f} ms")
    w("  The gate is picoseconds. The wire is nanoseconds. The exposure of one")
    w("  field is a tenth of a second. Those are the same stack of times, measured")
    w("  in the same unit, which is the quantity the chip and the scanner both move.")
    return "\n".join(lines) + "\n"


def _plots(path: Path, if_power: float) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pressures = [10 ** (k / 20) for k in range(-20, 106)]  # 0.1 Pa to about 2 atm, log
    # 10^(-1) = 0.1, 10^(105/20)=10^5.25 ≈ 1.8e5 Pa
    trans = [transmission(PATH_M, p) for p in pressures]
    g_hi = ETENDUE_HVM_M2_SR[1]
    angles = [math.radians(a) for a in range(20, 80)]
    radii = [plasma_radius(g_hi, a) * 1e3 for a in angles]

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.0))
    axes[0].semilogx(pressures, trans, color="#1f4e79", lw=1.8)
    axes[0].axhline(0.99, color="gray", ls="--", lw=0.8)
    axes[0].set_xlabel("air pressure (Pa)")
    axes[0].set_ylabel(f"transmission over {PATH_M:.0f} m")
    axes[0].set_title("13.5 nm through air")
    axes[0].set_ylim(-0.05, 1.05)
    axes[0].grid(True, which="both", alpha=0.3)

    axes[1].plot([math.degrees(a) for a in angles], radii, color="#b85c38", lw=1.8)
    axes[1].set_xlabel("collector half-angle (degrees)")
    axes[1].set_ylabel("plasma radius (mm)")
    axes[1].set_title(f"Plasma that fills {g_hi*1e6:.1f} mm² sr")
    axes[1].grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)
    del if_power


def main() -> None:
    text = build_text()
    OUTPUT.mkdir(exist_ok=True)
    report = OUTPUT / "machine_report.txt"
    report.write_text(text, encoding="utf-8")
    power = scenario_power()
    _plots(OUTPUT / "machine.png", power["intermediate_focus_power"])
    print(text, end="")
    print(f"wrote {report}")
    print(f"wrote {OUTPUT / 'machine.png'}")


if __name__ == "__main__":
    main()
