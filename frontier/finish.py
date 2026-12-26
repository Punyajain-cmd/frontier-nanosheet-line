"""Close the source optics and the edge budget, and write FINISH.txt.

    python -m frontier.finish
"""

from __future__ import annotations

import math
import os
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from frontier.close import IN_BAND_EFFICIENCY
from frontier.euv import drive_laser_power, photon_rate
from frontier.machine import (
    H2_REFERENCE_PRESSURE_PA,
    hydrogen_pressure_for_transmission,
    hydrogen_transmission,
    plasma_radius,
    pressure_for_transmission,
)
from frontier.blur import sweep
from frontier.machine_report import scenario_power
from frontier.source import (
    COLLECTOR_REFLECTIVITY,
    HALF_ANGLE,
    collected_fraction,
    collector_absorbed_power,
    edge_budget_nm,
    ellipsoid,
    plasma_inband_power,
    rim_radius_m,
)
from frontier.utilities import (
    COOLANT_RISE_K,
    coolant_flow_kg_s,
    outgas_throughput_pa_m3_s,
    pump_speed_m3_s,
    pump_speed_to_hold_m3_s,
    vessel_inner_area_m2,
    vessel_volume_m3,
)

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"


def build_text() -> str:
    power = scenario_power()
    if_w = power["intermediate_focus_power"]
    shape = ellipsoid()
    rim = rim_radius_m()
    plasma_w = plasma_inband_power(if_w)
    radius = plasma_radius(3.3e-6, HALF_ANGLE)
    budget = edge_budget_nm()
    lines = [
        "Source optics and the remaining edge budget",
        "",
        "The line has no pellicle, so the source power is lower than the earlier pellicle budget.",
        f"  power at intermediate focus     {if_w:.1f} W",
        f"  photons per second at that focus {photon_rate(if_w):.2e}",
        f"  drive laser at 5 percent         {drive_laser_power(if_w, IN_BAND_EFFICIENCY)/1000:.1f} kW",
        f"  collector reflectivity           {COLLECTOR_REFLECTIVITY:.2f}",
        f"  in-band power into the collector {plasma_w:.1f} W",
        f"  heat the collector must reject   {collector_absorbed_power(if_w):.1f} W",
        "",
        "Collector, an ellipsoid",
        f"  half-angle                       {math.degrees(HALF_ANGLE):.0f} deg",
        f"  focus separation                 {shape['separation']*1e3:.0f} mm",
        f"  vertex standoff from the plasma  {(shape['a']-shape['c'])*1e3:.0f} mm",
        f"  semi-axes a, b                   {shape['a']*1e3:.1f} mm, {shape['b']*1e3:.1f} mm",
        f"  rim radius                       {rim*1e3:.1f} mm",
        f"  Lambertian share inside the cone {collected_fraction():.2f}",
        f"  plasma radius that fills 3.3 mm^2 sr  {radius*1e3:.2f} mm",
        "  One focus is the plasma. The other focus is the scanner flange.",
        "  The droplet and the drive-laser pulse are not part of this geometry.",
        f"  coolant for {collector_absorbed_power(if_w):.1f} W at a {COOLANT_RISE_K:.0f} K rise"
        f"  {coolant_flow_kg_s(collector_absorbed_power(if_w))*60:.2f} L/min of water",
        "",
        "Scanner vacuum, from the STEP vessel",
        f"  inner volume                     {vessel_volume_m3():.3f} m^3",
        f"  inner wall area                  {vessel_inner_area_m2():.2f} m^2",
        f"  hydrogen operating pressure      {H2_REFERENCE_PRESSURE_PA:.1f} Pa",
        f"  hydrogen transmission, 5 m       {hydrogen_transmission(5.0, H2_REFERENCE_PRESSURE_PA):.3f}",
        f"  hydrogen for 99 percent          {hydrogen_pressure_for_transmission(5.0, 0.99):.2f} Pa",
        f"  air pressure for 99 percent      {pressure_for_transmission(5.0, 0.99):.1f} Pa",
        f"  ideal pump to 5 Pa, 10 min       {pump_speed_m3_s(H2_REFERENCE_PRESSURE_PA, 600)*1000:.1f} L/s",
        f"  ideal pump to 5 Pa, 30 min       {pump_speed_m3_s(H2_REFERENCE_PRESSURE_PA, 1800)*1000:.1f} L/s",
        f"  outgassing, empty shell, 10 h    {outgas_throughput_pa_m3_s():.2e} Pa m^3/s",
        f"  speed to hold 5 Pa against that  {pump_speed_to_hold_m3_s(H2_REFERENCE_PRESSURE_PA)*1000:.4f} L/s",
        "  The hold speed is far below the pump-down speed, so pump-down sets the pump.",
        "  Internals add area. The outgassing load above is the empty shell.",
        "",
        "Edge budget, NA 0.55, with Gaussian resist blur",
        "  sigma (nm)   NILS    1-sigma edge (nm)   space left (nm)",
    ]
    for row in sweep():
        lines.append(
            f"  {row['sigma_nm']:8.1f}   {row['nils']:5.2f}   {row['epe_nm']:10.2f}   {row['space_left_nm']:12.2f}"
        )
    lines.extend(
        [
        f"  {budget['rule']}.",
        "  Space left is 11 nm minus both 3-sigma photon edges after that blur.",
        "  Overlay has to fit in the space that remains.",
        "  That remainder is the 3-sigma overlay allowance after the blur in that row.",
        "  The overlay tool is specified to hold 3-sigma overlay inside that allowance.",
        "  At 3 nm resist blur the allowance is the space left in that row.",
        "  An actinic inspection at 13.5 nm sees multilayer defects the CD-SEM misses.",
        "",
        "Line count",
        "  26 machines. The added machine is the actinic mask inspector.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    text = build_text()
    OUTPUT.mkdir(exist_ok=True)
    path = OUTPUT / "FINISH.txt"
    path.write_text(text, encoding="utf-8")
    print(text, end="")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
