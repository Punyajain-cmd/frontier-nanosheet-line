"""Close the chip and the scanner, and write one report.

Run from the workspace root:

    python -m frontier.close
"""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MPLBACKEND", "Agg")

from frontier.advance import METAL_PITCH, SENSE, build_report as sram_report
from frontier.advance import margins, vmin
from frontier.circuit import size_p_over_n
from frontier.design import VDD, build_nmos, build_report as logic_report
from frontier.electrostatics import integrity, scale_length
from frontier.machine import with_hydrogen_column
from frontier.euv import (
    bragg_period,
    drive_laser_power,
    exposure_power,
    photon_energy_ev,
    photon_rate,
    photons_in,
    relative_shot_noise,
)
from frontier.lithography import (
    EUV_033,
    EUV_055,
    aerial_intensity,
    contrast,
    dipole_for_pitch,
    edge_placement,
    image_slope,
)
from frontier.sense import latch, size_latch
from frontier.sram import high_density_cell

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
IN_BAND_EFFICIENCY = 0.05  # typical published tin-plasma figure, an input here


def gate_length_sweep() -> list[tuple[float, float, float]]:
    rows = []
    for length_nm in (10, 12, 14, 16, 18):
        info = integrity(5e-9, 0.9e-9, length_nm * 1e-9, vds=0.70)
        rows.append((length_nm, info.swing_mv_per_decade, info.dibl_mv_per_v))
    return rows


def closing_section(gate_ratio: float, sized: dict, nominal_latch: dict) -> str:
    dipole = dipole_for_pitch(METAL_PITCH, EUV_033)
    slope_plain = image_slope(METAL_PITCH, EUV_033)
    slope_dipole = image_slope(METAL_PITCH, EUV_033, source=dipole)
    slope_high = image_slope(METAL_PITCH, EUV_055)
    dose = 300.0
    edge_area = 11e-9 * 3e-9
    absorbed = photons_in(edge_area, dose, 0.15)
    noise = relative_shot_noise(absorbed)
    half = 0.5 * METAL_PITCH
    epe = {
        "conventional": edge_placement(half, slope_plain["nils"], noise),
        "dipole": edge_placement(half, slope_dipole["nils"], noise),
        "high_na": edge_placement(half, slope_high["nils"], noise),
    }
    power = exposure_power(
        dose_j_per_m2=dose,
        field_area=26e-3 * 33e-3,
        fields_per_wafer=100,
        wafers_per_hour=150,
        reflectivity=0.68,
        projection_mirrors=6,
        illuminator_mirrors=4,
        pellicle_two_pass=1.0,  # the line has no pellicle
        duty_cycle=0.30,
    )
    power = with_hydrogen_column(power)
    if_power = power["intermediate_focus_power"]
    rate = photon_rate(if_power)
    laser = drive_laser_power(if_power, IN_BAND_EFFICIENCY)
    lengths = gate_length_sweep()
    lines = []
    w = lines.append
    w("Closing the loop: sense latch, printed edge, gate length")
    w("")
    w("Sense latch, signal = 100 mV")
    w(f"  minimum-width offset, 1σ     {nominal_latch['sigma_offset']*1e3:.1f} mV")
    w(f"  minimum-width 6σ             {6*nominal_latch['sigma_offset']*1e3:.0f} mV")
    w(f"  sized sheet width, N / P     {sized['nmos_width']*1e9:.0f} / {sized['pmos_width']*1e9:.0f} nm")
    w(f"  sized offset, 1σ             {sized['sigma_offset']*1e3:.1f} mV")
    w(f"  sized 6σ                     {6*sized['sigma_offset']*1e3:.0f} mV")
    w(f"  clears 6σ at 100 mV          {sized['passes']}")
    w(f"  regeneration time constant   {sized['tau']*1e12:.2f} ps")
    w(f"  time to grow 100 mV to Vdd   {sized['decide']*1e12:.1f} ps")
    w(f"  Wp/Wn held at the inverter   {gate_ratio:.2f}")
    w("  A minimum latch's 6σ offset is larger than the 100 mV the bitline developed,")
    w("  so the latch devices are widened until the signal clears 6σ. Widening also")
    w("  raises capacitance, which is already inside the regeneration time above.")
    w("")
    w("Printed edge at 11 nm half-pitch, 30 mJ/cm^2, 15% of the photons absorbed")
    w(f"  photons in an 11 nm x 3 nm edge    {absorbed:.0f}")
    w(f"  relative shot noise                {noise:.3f}")
    w(f"  NILS, conventional 0.33            {slope_plain['nils']:.2f}")
    w(f"  NILS, dipole 0.33                  {slope_dipole['nils']:.2f}")
    w(f"  NILS, conventional 0.55            {slope_high['nils']:.2f}")
    w(f"  1σ edge placement, conventional    { _nm(epe['conventional']) }")
    w(f"  1σ edge placement, dipole          { _nm(epe['dipole']) }")
    w(f"  1σ edge placement, high-NA         { _nm(epe['high_na']) }")
    w(f"  contrast, dipole / high-NA         {contrast(METAL_PITCH, EUV_033, source=dipole):.2f} / {contrast(METAL_PITCH, EUV_055):.2f}")
    w("  Edge placement is half-pitch × (σI/I) / NILS. It is the optical photon floor.")
    if epe["dipole"] < float("inf"):
        w(f"  3σ dipole edge, one side           {3*epe['dipole']*1e9:.2f} nm")
        both = 6.0 * epe["dipole"]
        w(f"  both sides of one 11 nm space      {both*1e9:.2f} nm")
        w(f"  space remaining before the lines touch    {(half - both)*1e9:.2f} nm")
    w("  The photon floor fits. Resist blur and overlay share the space that remains.")
    w("  The blur sweep is in FINISH.txt. A conventional 0.33 pupil has no")
    w("  image here at all, so it has no edge to place.")
    w("  Both line directions need their own dipole exposure. That layer is printed")
    w("  twice, or the tool steps up to 0.55 NA and prints it once.")
    w("")
    w("What the source has to emit")
    w(f"  photon energy                  {photon_energy_ev():.1f} eV")
    w(f"  vacuum Bragg period            {bragg_period()*1e9:.2f} nm")
    w(f"  power on the wafer             {power['wafer_power']:.2f} W")
    w(f"  mirrors alone                  {power['mirror_intermediate_focus_power']:.0f} W")
    w(f"  hydrogen transmission          {power['hydrogen_transmission']:.3f}")
    w(f"  power into the illuminator     {if_power:.0f} W")
    w(f"  in-band photons per second     {rate:.2e}")
    w(f"  drive laser at {IN_BAND_EFFICIENCY:.0%} in-band     {laser/1e3:.1f} kW")
    w("  The 5% is a published conversion of drive-laser energy into collected in-band")
    w("  light, not a number this model derives. Collector geometry and the heat it")
    w("  must reject are in FINISH.txt. The droplet and the laser pulse are outside")
    w("  that optical design.")
    w("")
    w("Gate length, same 5 nm sheet, and why the printed edge matters")
    w("  L (nm)    swing (mV/dec)    DIBL (mV/V)")
    for length_nm, swing, dibl in lengths:
        w(f"  {length_nm:5.0f}     {swing:8.1f}         {dibl:8.1f}")
    by_length = {length: (swing, dibl) for length, swing, dibl in lengths}
    per_nm = (by_length[10][1] - by_length[14][1]) / 4.0
    w("  Swing only moves a few millivolts across this range. DIBL is the sensitive one:")
    w(f"  {by_length[14][1]:.0f} mV/V at 14 nm, {by_length[10][1]:.0f} mV/V at 10 nm, {per_nm:.1f} mV/V per nanometer.")
    lam_nm = scale_length(5e-9, 0.9e-9) * 1e9
    length_15 = 1.5 * lam_nm
    info_15 = integrity(5e-9, 0.9e-9, length_15 * 1e-9, vds=0.70)
    w(f"  L/lambda at 14 nm is {14.0/lam_nm:.2f}. The length where L/lambda = 1.50 is {length_15:.2f} nm.")
    w(f"  At that length DIBL is {info_15.dibl_mv_per_v:.1f} mV/V, against {by_length[14][1]:.1f} mV/V at 14 nm.")
    w("  The 14 nm gate stays. The electrostatics are the check, and the rule of thumb is not.")
    if epe["dipole"] < float("inf"):
        shift = 3.0 * epe["dipole"] * 1e9 * per_nm
        w(f"  A 3σ dipole edge of {3*epe['dipole']*1e9:.1f} nm, taken as a gate-length error,")
        w(f"  is about {shift:.0f} mV/V of DIBL. The printed edge and the transistor are the same number.")
    return "\n".join(lines) + "\n"


def _nm(meters: float) -> str:
    if meters == float("inf"):
        return "no image"
    return f"{meters*1e9:.2f} nm"


def _plots(path_image: Path, path_length: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    dipole = dipole_for_pitch(METAL_PITCH, EUV_033)
    xs = [METAL_PITCH * i / 200.0 for i in range(201)]
    curves = [
        ("conventional 0.33", [aerial_intensity(x, METAL_PITCH, EUV_033) for x in xs], "#1f4e79"),
        ("dipole 0.33", [aerial_intensity(x, METAL_PITCH, EUV_033, source=dipole) for x in xs], "#b85c38"),
        ("conventional 0.55", [aerial_intensity(x, METAL_PITCH, EUV_055) for x in xs], "#0f766e"),
    ]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    for label, values, color in curves:
        # Divide by the average so an unprinted image is a flat line at 1,
        # and a real image swings above and below that line.
        mean = sum(values) / len(values) or 1.0
        ax.plot([x * 1e9 for x in xs], [v / mean for v in values], color=color, lw=1.8, label=label)
    ax.axvline(METAL_PITCH * 0.25 * 1e9, color="gray", ls="--", lw=0.8)
    ax.set_xlabel("position across one 22 nm pitch (nm)")
    ax.set_ylabel("intensity / its own average (flat = no image)")
    ax.set_title("11 nm line / 11 nm space")
    ax.set_ylim(-0.05, 2.2)
    ax.grid(True, alpha=0.3)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(path_image, dpi=140)
    plt.close(fig)

    rows = gate_length_sweep()
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    ax.plot([r[0] for r in rows], [r[1] for r in rows], color="#1f4e79", lw=1.8, marker="o", label="swing")
    ax2 = ax.twinx()
    ax2.plot([r[0] for r in rows], [r[2] for r in rows], color="#b85c38", lw=1.8, marker="o", label="DIBL")
    ax.axvline(14, color="gray", ls="--", lw=0.8)
    ax.set_xlabel("gate length (nm)")
    ax.set_ylabel("swing (mV/dec)", color="#1f4e79")
    ax2.set_ylabel("DIBL (mV/V)", color="#b85c38")
    ax.set_title("5 nm sheet, swing and DIBL versus gate length")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path_length, dpi=140)
    plt.close(fig)


def main() -> None:
    nmos = build_nmos()
    gate, ratio = size_p_over_n(nmos, VDD)
    nominal_latch = latch(gate.nmos, gate.pmos, VDD, SENSE)
    sized = size_latch(gate.nmos, gate.pmos, VDD, SENSE, ratio)
    cell = high_density_cell(VDD)
    nominal = margins(cell)
    low_v, low_numbers = vmin(cell)
    text = []
    text.append("Frontier chip and the scanner that prints it\n")
    text.append("All numbers come from frontier/electrostatics.py through frontier/close.py.\n")
    text.append("Wide-sheet electrostatics, virtual-source current, scalar partially coherent imaging.\n")
    text.append("\n")
    text.append(logic_report(gate, ratio))
    text.append("\n")
    text.append(sram_report(cell, nominal, low_v, low_numbers))
    text.append("\n")
    text.append(closing_section(ratio, sized, nominal_latch))
    OUTPUT.mkdir(exist_ok=True)
    report_path = OUTPUT / "COMPLETE_REPORT.txt"
    report_path.write_text("".join(text), encoding="utf-8")
    _plots(OUTPUT / "metal_image.png", OUTPUT / "gate_length.png")
    print("".join(text), end="")
    print(f"wrote {report_path}")
    print(f"wrote {OUTPUT / 'metal_image.png'}")
    print(f"wrote {OUTPUT / 'gate_length.png'}")


if __name__ == "__main__":
    main()
