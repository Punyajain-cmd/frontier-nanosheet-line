"""SRAM cell, dipole illuminator, and the 13.5 nm photon budget.

Run from the workspace root:

    python -m frontier.advance
"""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MPLBACKEND", "Agg")

from frontier.machine import with_hydrogen_column
from frontier.euv import (
    WAVELENGTH,
    bragg_period,
    drive_laser_power,
    exposure_power,
    photon_energy_ev,
    photons_in,
    relative_shot_noise,
)
from frontier.lithography import EUV_033, EUV_055, contrast, dipole_for_pitch
from frontier.sram import bitline, geometry, high_density_cell, noise_margin, sigma_vt

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
METAL_PITCH = 22e-9  # 11 nm half-pitch, equal lines and spaces
SENSE = 0.10
COLUMN = 256


def _cell_at(cell, vdd: float):
    from frontier.sram import Bitcell
    return Bitcell(cell.pull_down, cell.pass_gate, cell.pull_up, vdd)


def margins(cell) -> dict:
    hold = cell.transfer(samples=41, wordline_on=False)
    read = cell.transfer(samples=41, wordline_on=True)
    trip = cell.trip(wordline_on=False)
    bump = cell.read_bump()
    written = cell.write_level()
    return {
        "hold_snm": noise_margin(hold),
        "read_snm": noise_margin(read),
        "trip": trip,
        "bump": bump,
        "read_margin": trip - bump,
        "write_level": written,
        "write_margin": trip - written,
        "hold_curve": hold,
        "read_curve": read,
    }


def vmin(cell, floor: float = 0.020) -> tuple[float, dict]:
    """Lowest supply, in 25 mV steps, that still reads and writes.

    Read fails when the bump passes the trip, or the read noise margin
    drops below `floor`. Write fails when the pulled-down '1' stays above
    the trip.
    """
    last_good = None
    last_numbers = None
    v = cell.vdd
    while v >= 0.40 - 1e-9:
        trial = _cell_at(cell, v)
        numbers = margins(trial)
        good = (
            numbers["read_margin"] > 0
            and numbers["write_margin"] > 0
            and numbers["read_snm"] >= floor
        )
        if good:
            last_good = v
            last_numbers = numbers
            v = round(v - 0.025, 5)
            continue
        break
    if last_good is None:
        raise RuntimeError("cell fails at its nominal supply")
    return last_good, last_numbers


def build_report(cell, nominal: dict, low_v: float, low_numbers: dict) -> str:
    geo = geometry(cell)
    column = bitline(cell, COLUMN, SENSE)
    n = cell.pull_down
    lines = []
    w = lines.append
    w("6T SRAM, dipole illuminator, 13.5 nm photon budget")
    w("")
    w("Bitcell devices, 3 nanosheets, Ioff target 1 nA/um")
    w(f"  Vt0                 {n.vt0*1e3:.1f} mV")
    w(f"  PU : PG : PD width  {cell.pull_up.w_sheet*1e9:.0f} : {cell.pass_gate.w_sheet*1e9:.0f} : {cell.pull_down.w_sheet*1e9:.0f} nm")
    w(f"  supply              {cell.vdd:.2f} V")
    w("")
    w("Margins at 0.70 V")
    w(f"  inverter trip       {nominal['trip']*1e3:.0f} mV")
    w(f"  read bump           {nominal['bump']*1e3:.0f} mV")
    w(f"  read margin         {nominal['read_margin']*1e3:.0f} mV    (trip minus bump)")
    w(f"  write level         {nominal['write_level']*1e3:.0f} mV")
    w(f"  write margin        {nominal['write_margin']*1e3:.0f} mV    (trip minus the level the '1' is pulled to)")
    w(f"  hold SNM            {nominal['hold_snm']*1e3:.0f} mV")
    w(f"  read SNM            {nominal['read_snm']*1e3:.0f} mV")
    w(f"  still good down to  {low_v:.2f} V")
    w(f"    at that supply, read margin {low_numbers['read_margin']*1e3:.0f} mV, write margin {low_numbers['write_margin']*1e3:.0f} mV, read SNM {low_numbers['read_snm']*1e3:.0f} mV")
    w("")
    w("Pelgrom mismatch, A_vt = 1 mV·um")
    for name, device in (
        ("pull-down", cell.pull_down),
        ("pass-gate", cell.pass_gate),
        ("pull-up", cell.pull_up),
    ):
        w(f"  σ Vt {name:12} {sigma_vt(device)*1e3:.1f} mV")
    guard = (sigma_vt(cell.pull_down) ** 2 + sigma_vt(cell.pass_gate) ** 2) ** 0.5
    w(f"  6σ of PD and PG     {6*guard*1e3:.0f} mV    (root-sum-square, the read-bump corner)")
    w(f"  read margin / 6σ    {nominal['read_margin']/(6*guard):.2f}")
    covered = cell.vdd
    v = cell.vdd
    while v >= 0.40:
        trial = _cell_at(cell, v)
        if trial.trip() - trial.read_bump() < 6 * guard:
            break
        covered = v
        v = round(v - 0.025, 5)
    w(f"  supply where read margin still covers 6σ    {covered:.2f} V")
    w("  The butterfly is still bistable below that. Mismatch is what runs out first.")
    w("")
    w("Layout rule deck")
    w(f"  width               {geo.width*1e9:.1f} nm    (2 gate pitches plus a shared gate cut)")
    w(f"  NMOS ribbon         {geo.nmos_active*1e9:.1f} nm")
    w(f"  PMOS ribbon         {geo.pmos_active*1e9:.1f} nm")
    w(f"  well gap            {geo.well_gap*1e9:.1f} nm")
    w(f"  shared rail         {geo.rail*1e9:.1f} nm")
    w(f"  epi extension       {geo.epi*1e9:.1f} nm")
    w(f"  height              {geo.height*1e9:.1f} nm")
    w(f"  area                {geo.area*1e12:.4f} um^2")
    w(f"  array density       {1e-6/geo.area/1e6:.1f} Mb/mm^2")
    w("  A published high-density 6T at this generation is about 0.021 um^2.")
    w("  The difference is contact enclosure and gate-cut detail this deck does not draw.")
    w("")
    w(f"Bitline, {COLUMN} cells, {SENSE*1e3:.0f} mV sense")
    w(f"  capacitance         {column['capacitance']*1e15:.2f} fF")
    w(f"  read current        {column['current']*1e6:.1f} uA")
    w(f"  develop time        {column['delay']*1e12:.1f} ps")
    w("  Capacitance is the pass-gate drain plus one cell of bitline wire. A real column adds contacts and neighbor coupling, so this time is a lower bound.")
    w("")

    dipole = dipole_for_pitch(METAL_PITCH, EUV_033)
    plain = contrast(METAL_PITCH, EUV_033)
    aimed = contrast(METAL_PITCH, EUV_033, source=dipole)
    aimed_defocus = contrast(METAL_PITCH, EUV_033, defocus=40e-9, source=dipole)
    high = contrast(METAL_PITCH, EUV_055)
    # Same dipole, the orthogonal pitch (we only shift along one axis), so a
    # crossed grating at this pitch sees the conventional fill. Reported as
    # the on-axis conventional number above.
    w("Illuminator at the 11 nm metal half-pitch")
    w(f"  conventional σ=0.7          contrast {plain:.2f}")
    w(f"  dipole σ_center={dipole.sigma_center:.2f}  pole radius {dipole.sigma_radius:.2f}")
    w(f"    best focus                contrast {aimed:.2f}")
    w(f"    40 nm defocus             contrast {aimed_defocus:.2f}")
    w(f"  EUV NA 0.55, conventional   contrast {high:.2f}")
    w("  The dipole puts the 0 and +1 orders on opposite sides of the pupil, at nearly equal radius,")
    w("  so a few tens of nanometers of defocus barely moves the contrast. What it spends is")
    w("  orientation: a line running the other way still sees the conventional source and has no image.")
    w("")

    dose = 300.0  # J/m^2 = 30 mJ/cm^2
    # Volume that decides an edge: one half-pitch of length, a 3 nm blur, 20 nm of resist.
    edge_area = 11e-9 * 3e-9
    # A chemically amplified resist absorbs a few percent per 20 nm at 13.5 nm.
    absorbed = 0.15
    n_edge = photons_in(edge_area, dose, absorbed)
    # One pitch square, for scale.
    square = photons_in(METAL_PITCH ** 2, dose, absorbed)
    power = exposure_power(
        dose_j_per_m2=dose,
        field_area=26e-3 * 33e-3,
        fields_per_wafer=100,
        wafers_per_hour=150,
        reflectivity=0.68,
        projection_mirrors=6,
        illuminator_mirrors=4,
        pellicle_two_pass=1.0,
        duty_cycle=0.30,
    )
    power = with_hydrogen_column(power)
    w("13.5 nm photons")
    w(f"  photon energy        {photon_energy_ev():.1f} eV")
    w(f"  vacuum Bragg period  {bragg_period()*1e9:.2f} nm    (Mo/Si pairs are built near this)")
    w(f"  dose                 30 mJ/cm^2")
    w(f"  absorbed in one pitch square, 15% absorption    {square:.0f} photons")
    w(f"  absorbed in an 11 nm x 3 nm edge                {n_edge:.0f} photons")
    w(f"  shot noise at that edge, σ/N                    {relative_shot_noise(n_edge):.3f}")
    w("")
    w("Power, 26 mm x 33 mm field, 100 fields, 150 wafers/hour, 30% expose duty")
    w(f"  mirrors in the path   {power['bounces']}    (6 projection + 4 illuminator + the mask)")
    w(f"  transmission          {power['transmission']:.4f}    (0.68 per mirror, no pellicle)")
    w(f"  power at the wafer    {power['wafer_power']:.2f} W")
    w(f"  mirrors alone, before the hydrogen column            {power['mirror_intermediate_focus_power']:.0f} W")
    w(f"  hydrogen transmission, 5 Pa, 5 m                     {power['hydrogen_transmission']:.3f}")
    w(f"  power the source must deliver before those mirrors    {power['intermediate_focus_power']:.0f} W")
    laser_kw = drive_laser_power(power["intermediate_focus_power"], 0.05) / 1000.0
    w(f"  At 5 percent in-band conversion the drive laser is {laser_kw:.1f} kW. The collector")
    w("  geometry and the heat it rejects are in FINISH.txt.")
    return "\n".join(lines) + "\n"


def _plots(nominal: dict, path_butterfly: Path, path_dipole: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    hold = nominal["hold_curve"]
    read = nominal["read_curve"]
    fig, ax = plt.subplots(figsize=(5.2, 5.0))
    vx = [p[0] for p in hold]
    ax.plot(vx, [p[1] for p in hold], color="#1f4e79", lw=1.8, label="hold")
    ax.plot([p[1] for p in hold], vx, color="#1f4e79", lw=1.8)
    ax.plot(vx, [p[1] for p in read], color="#b85c38", lw=1.8, label="read")
    ax.plot([p[1] for p in read], vx, color="#b85c38", lw=1.8)
    ax.plot([0, 0.7], [0, 0.7], color="gray", lw=0.8, ls="--")
    ax.set_xlim(0, 0.7)
    ax.set_ylim(0, 0.7)
    ax.set_xlabel("V1 (V)")
    ax.set_ylabel("V2 (V)")
    ax.set_title("6T butterfly")
    ax.set_aspect("equal")
    ax.legend(frameon=False)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path_butterfly, dpi=140)
    plt.close(fig)

    hps = [i * 1e-9 for i in range(8, 41)]
    plain = [contrast(2 * hp, EUV_033) for hp in hps]
    aimed = [contrast(2 * hp, EUV_033, source=dipole_for_pitch(2 * hp, EUV_033)) for hp in hps]
    high = [contrast(2 * hp, EUV_055) for hp in hps]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    xs = [hp * 1e9 for hp in hps]
    ax.plot(xs, plain, color="#1f4e79", lw=1.8, label="EUV 0.33 conventional")
    ax.plot(xs, aimed, color="#b85c38", lw=1.8, label="EUV 0.33 dipole, aimed per pitch")
    ax.plot(xs, high, color="#0f766e", lw=1.8, label="EUV 0.55 conventional")
    ax.axvline(11.0, color="gray", ls="--", lw=0.9)
    ax.set_xlim(8, 40)
    ax.set_ylim(-0.05, 1.05)
    ax.set_xlabel("half-pitch (nm)")
    ax.set_ylabel("image contrast")
    ax.set_title("Dipole versus a larger pupil")
    ax.grid(True, alpha=0.3)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(path_dipole, dpi=140)
    plt.close(fig)


def main() -> None:
    cell = high_density_cell(0.70)
    nominal = margins(cell)
    low_v, low_numbers = vmin(cell)
    report = build_report(cell, nominal, low_v, low_numbers)
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / "sram_euv_report.txt").write_text(report, encoding="utf-8")
    _plots(nominal, OUTPUT / "sram_butterfly.png", OUTPUT / "dipole_contrast.png")
    print(report, end="")
    print(f"wrote {OUTPUT / 'sram_euv_report.txt'}")
    print(f"wrote {OUTPUT / 'sram_butterfly.png'}")
    print(f"wrote {OUTPUT / 'dipole_contrast.png'}")


if __name__ == "__main__":
    main()
