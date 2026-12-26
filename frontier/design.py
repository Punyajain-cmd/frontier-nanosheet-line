"""Design point: a 3-sheet inverter at 0.7 V, and the pitches it asks lithography to print.

Run from the workspace root:

    python -m frontier.design
"""

from __future__ import annotations

import math
import os
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MPLBACKEND", "Agg")

from frontier.circuit import CopperWire, Inverter, logical_effort_units, size_p_over_n
from frontier.electrostatics import confinement_shift_ev, integrity
from frontier.lithography import ARF_IMMERSION, EUV_033, EUV_055, Scanner, contrast, half_pitch_k1
from frontier.transistor import NMOS, Nanosheet, fit_vt_for_ioff

# High-performance leakage target. 10 nA/um = 0.01 A/m.
IOFF_TARGET = 0.01  # A/m
VDD = 0.70
CPP = 45e-9
TRACKS = 5
TRACK_PITCH = 24e-9
# IRDS-class minimum metal half-pitch this cell is allowed to use.
METAL_HALF_PITCH = 11e-9
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"


def build_nmos() -> Nanosheet:
    seed = Nanosheet(
        t_si=5e-9,
        t_ox=0.9e-9,
        length=14e-9,
        w_sheet=22e-9,
        n_sheets=3,
        transport=NMOS,
        temperature_k=300.0,
    )
    return fit_vt_for_ioff(seed, IOFF_TARGET, VDD)


def ps(seconds: float) -> str:
    return f"{seconds * 1e12:.2f} ps"


def fj(joules: float) -> str:
    return f"{joules * 1e15:.3f} fJ"


def ff(farads: float) -> str:
    return f"{farads * 1e15:.4f} fF"


def ua_per_um(amps_per_m: float) -> str:
    # 1 A/m = 1 uA/um
    return f"{amps_per_m:.1f} uA/um"


def build_report(gate: Inverter, ratio: float) -> str:
    n = gate.nmos
    p = gate.pmos
    info = n.electrostatics(VDD)
    info_hot = n.with_temperature(358.15).electrostatics(VDD)
    lines: list[str] = []
    w = lines.append
    w("Frontier inverter design point")
    w("Wide-sheet double-gate electrostatics (Taur scale length) + virtual-source current.")
    w("Sidewall wrap is omitted, so short-channel control is slightly pessimistic.")
    w("")
    w("Geometry")
    w(f"  sheets              {n.n_sheets}")
    w(f"  sheet thickness     {n.t_si*1e9:.2f} nm")
    w(f"  EOT                 {n.t_ox*1e9:.2f} nm")
    w(f"  gate length         {n.length*1e9:.2f} nm")
    w(f"  NMOS sheet width    {n.w_sheet*1e9:.2f} nm")
    w(f"  PMOS sheet width    {p.w_sheet*1e9:.2f} nm   (Wp/Wn = {ratio:.2f})")
    w(f"  NMOS Weff           {n.width_eff*1e9:.1f} nm")
    w(f"  scale length        {info.scale_length_m*1e9:.2f} nm")
    w(f"  L / lambda          {info.length_over_scale:.2f}    (rule of thumb: keep this above ~1.5)")
    w(f"  confinement E1      {confinement_shift_ev(n.t_si)*1e3:.1f} meV   (infinite well, m* = 0.916 m0, upper bound, not added to Vt)")
    w("")
    w("Electrostatics at Vds = 0.70 V")
    w(f"  coupling dpsi/dVg   {info.coupling:.3f}")
    w(f"  swing, 25 C         {info.swing_mv_per_decade:.1f} mV/dec")
    w(f"  swing, 85 C         {info_hot.swing_mv_per_decade:.1f} mV/dec")
    w(f"  DIBL                {info.dibl_mv_per_v:.1f} mV/V")
    w(f"  Vt0 (low Vds)       {n.vt0*1e3:.1f} mV    set so Ioff = 10 nA/um at 25 C")
    w("")
    ion_n = n.current_per_width(VDD, VDD)
    ioff_n = n.current_per_width(0.0, VDD)
    ion_p = p.current_per_width(VDD, VDD)
    ioff_p = p.current_per_width(0.0, VDD)
    n_hot = n.with_temperature(358.15).with_vt(n.vt0)
    # Rebuild hot device current with the same Vt0. electrostatics() uses temperature.
    # current() calls electrostatics() which uses self.temperature_k. Good.
    ioff_hot = n_hot.current_per_width(0.0, VDD)
    w("Current")
    w(f"  NMOS Ion            {ua_per_um(ion_n)}     ({ion_n/1e3:.2f} mA/um)")
    w(f"  NMOS Ioff 25 C      {ioff_n*1e3:.2f} nA/um")
    w(f"  NMOS Ioff 85 C      {ioff_hot*1e3:.2f} nA/um")
    w(f"  PMOS Ion            {ua_per_um(ion_p)}     ({ion_p/1e3:.2f} mA/um)")
    w(f"  PMOS Ioff 25 C      {ioff_p*1e3:.2f} nA/um")
    w(f"  Ion/Ioff NMOS       {ion_n/ioff_n:.0f}")
    w("")
    w("Capacitance")
    w(f"  NMOS channel        {ff(n.channel_capacitance())}")
    w(f"  NMOS gate           {ff(n.gate_capacitance())}")
    w(f"  PMOS gate           {ff(p.gate_capacitance())}")
    w(f"  inverter input      {ff(gate.input_capacitance())}")
    w(f"  inverter self-load  {ff(gate.self_load())}")
    w("")

    c_fo1 = gate.load(1.0)
    c_fo4 = gate.load(4.0)
    d1 = gate.average_current_delay(c_fo1)
    d4 = gate.average_current_delay(c_fo4)
    tau, parasitics = logical_effort_units(d1[2], d4[2])
    wire_local = CopperWire(length=2e-6, width=12e-9, height=24e-9, spacing=12e-9)
    wire_global = CopperWire(length=1e-3, width=12e-9, height=24e-9, spacing=12e-9)
    c_route = gate.load(4.0, wire=wire_local.capacitance())
    d_route = gate.average_current_delay(c_route)

    w("Delay, step input, average-current (CV/2)/Iavg")
    w(f"  FO1 fall/rise/avg   {ps(d1[0])} / {ps(d1[1])} / {ps(d1[2])}")
    w(f"  FO4 fall/rise/avg   {ps(d4[0])} / {ps(d4[1])} / {ps(d4[2])}")
    w(f"  logical-effort tau  {ps(tau)}")
    w(f"  inverter p          {parasitics:.2f}")
    w(f"  FO4 + 2 um wire     {ps(d_route[2])}    (wire C = {ff(wire_local.capacitance())})")
    w(f"  FO4 energy CV^2     {fj(gate.energy_cv2(c_fo4))}")
    w("")
    w("Local wire, 12 nm x 24 nm copper, 12 nm space, eps_r = 2.7")
    w(f"  resistivity         {wire_local.resistivity()*1e8:.2f} uohm.cm   (bulk copper is 1.68)")
    w(f"  R, C of 2 um        {wire_local.resistance():.0f} ohm, {ff(wire_local.capacitance())}")
    w(f"  Elmore of 2 um      {ps(wire_local.elmore_delay())}")
    w(f"  Elmore of 1 mm      {wire_global.elmore_delay()*1e9:.2f} ns")
    # Length where distributed wire delay equals one FO4.
    # Elmore = 0.38 * (R/L) * (C/L) * L^2 = FO4 => L = sqrt(FO4 / (0.38 rc))
    r_per = wire_local.resistance() / wire_local.length
    c_per = wire_local.capacitance() / wire_local.length
    l_eq = math.sqrt(d4[2] / (0.38 * r_per * c_per))
    w(f"  length where wire Elmore equals FO4    {l_eq*1e6:.0f} um")
    w("")

    cell_w = 3.0 * CPP
    cell_h = TRACKS * TRACK_PITCH
    area = cell_w * cell_h
    # Two transistors. Density uses the drawn cell, not a routed block.
    density_per_mm2 = 2.0 / area / 1e6  # per mm^2, since area is in m^2: 1/m^2 / 1e6 = 1/mm^2
    # 1/area is per m^2. per mm^2 = per m^2 / 1e6.
    w("Cell, before place-and-route inflation")
    w(f"  contacted gate pitch  {CPP*1e9:.0f} nm")
    w(f"  inverter footprint    3 CPP x {TRACKS} tracks = {cell_w*1e9:.0f} nm x {cell_h*1e9:.0f} nm")
    w(f"  area                  {area*1e12:.4f} um^2")
    w(f"  transistor density    {density_per_mm2/1e6:.0f} MTr/mm^2   (2 devices / cell, 100% utilization)")
    period = 40.0 * d4[2]
    activity = 0.05
    # One FO1 CV^2 per device per cycle, at 5% activity. This is a ceiling for
    # logic that is all minimum inverters, not a placed block.
    e_fo1 = gate.energy_cv2(c_fo1)
    power_per_mm2 = density_per_mm2 * activity * e_fo1 / period
    w(f"  period, 40 FO4 path   {period*1e12:.1f} ps   ({1.0/(period*1e9):.2f} GHz)")
    w(f"  power at that clock   {power_per_mm2:.2f} W/mm^2 = {power_per_mm2 * 100:.0f} W/cm^2")
    w("  (activity 0.05, every device pays FO1 CV^2)")
    # Same energy, pulled back to a clock and activity a handheld or a cooled
    # accelerator can actually sustain. Linear in frequency and activity.
    f_chip = 4e9
    activity_chip = 0.01
    power_chip = density_per_mm2 * activity_chip * e_fo1 * f_chip
    w(f"  power at 4 GHz, activity 0.01    {power_chip * 100:.0f} W/cm^2")
    w("")

    w("Lithography asked to print this cell")
    w("  Metal pitch is an equal line/space. Gate pitch is not: the gate is a")
    w(f"  {n.length*1e9:.0f} nm line on a {CPP*1e9:.0f} nm pitch, which is an easier image than")
    w("  equal lines and spaces at the gate length.")
    demands = [
        ("metal half-pitch", METAL_HALF_PITCH),
        ("half the gate pitch", CPP / 2.0),
    ]
    scanners: list[Scanner] = [ARF_IMMERSION, EUV_033, EUV_055]
    for label, hp in demands:
        w(f"  {label:18} {hp*1e9:.1f} nm")
        for scanner in scanners:
            k1 = half_pitch_k1(hp, scanner)
            image = contrast(2.0 * hp, scanner, defocus=0.0)
            w(f"    {scanner.name:18} k1={k1:.3f}   contrast={image:.2f}")
    w("")
    w("Single-exposure reading: k1 below ~0.25 has no image. Contrast near 0 means the")
    w("first orders missed a conventional sigma=0.7 pupil. Off-axis illumination and")
    w("multiple patterning are how a scanner prints past that cliff; they are not in this contrast yet.")
    return "\n".join(lines) + "\n"


def _write_plots(gate: Inverter, path_iv: Path, path_litho: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n = gate.nmos
    # Id-Vg
    vgs = [i * VDD / 80.0 for i in range(81)]
    ion = [n.current_per_width(v, VDD) for v in vgs]
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.0))
    axes[0].semilogy(vgs, [max(i, 1e-8) for i in ion], color="#1f4e79", lw=1.8)
    axes[0].set_xlabel("Vgs (V)")
    axes[0].set_ylabel("Id (uA/um)")
    axes[0].set_title("NMOS Id–Vg at Vds = 0.70 V")
    axes[0].grid(True, which="both", alpha=0.3)

    thicknesses = [i * 0.5e-9 for i in range(6, 17)]  # 3.0 to 8.0 nm
    swings = []
    dibls = []
    for t in thicknesses:
        info = integrity(t, n.t_ox, n.length, vds=VDD)
        swings.append(info.swing_mv_per_decade)
        dibls.append(info.dibl_mv_per_v)
    axes[1].plot([t * 1e9 for t in thicknesses], swings, color="#1f4e79", lw=1.8, label="swing")
    ax2 = axes[1].twinx()
    ax2.plot([t * 1e9 for t in thicknesses], dibls, color="#b85c38", lw=1.8, label="DIBL")
    axes[1].axvline(5.0, color="gray", ls="--", lw=0.8)
    axes[1].set_xlabel("sheet thickness (nm)")
    axes[1].set_ylabel("swing (mV/dec)", color="#1f4e79")
    ax2.set_ylabel("DIBL (mV/V)", color="#b85c38")
    axes[1].set_title("Swing and DIBL vs sheet thickness")
    axes[1].grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path_iv, dpi=140)
    plt.close(fig)

    # Contrast vs half-pitch
    hps = [i * 1.0e-9 for i in range(4, 91)]  # 4 nm to 90 nm, so 193 nm immersion is visible
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    colors = {"193 nm immersion": "#6b7280", "EUV NA 0.33": "#1f4e79", "EUV NA 0.55": "#0f766e"}
    for scanner in (ARF_IMMERSION, EUV_033, EUV_055):
        values = [contrast(2.0 * hp, scanner) for hp in hps]
        ax.plot([hp * 1e9 for hp in hps], values, color=colors[scanner.name], lw=1.8, label=scanner.name)
    ax.axvline(METAL_HALF_PITCH * 1e9, color="#b85c38", ls="--", lw=1.0, label="metal half-pitch 11 nm")
    ax.axvline((CPP / 2.0) * 1e9, color="#b85c38", ls=":", lw=1.0, label="half of 45 nm gate pitch")
    ax.set_xlim(4, 90)
    ax.set_ylim(-0.05, 1.05)
    ax.set_xlabel("half-pitch (nm)")
    ax.set_ylabel("image contrast")
    ax.set_title("Conventional illumination, σ = 0.7, best focus")
    ax.grid(True, alpha=0.3)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(path_litho, dpi=140)
    plt.close(fig)


def main() -> None:
    nmos = build_nmos()
    # PMOS gets the same work-function threshold. Hole transport is slower,
    # so the sheet is widened until rise matches fall.
    p_seed_transport = nmos
    gate, ratio = size_p_over_n(p_seed_transport, VDD, fanout=4.0)
    # size_p_over_n builds PMOS transport itself; the returned NMOS keeps NMOS transport.
    report = build_report(gate, ratio)
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / "design_report.txt").write_text(report, encoding="utf-8")
    _write_plots(gate, OUTPUT / "device.png", OUTPUT / "lithography_contrast.png")
    print(report, end="")
    print(f"wrote {OUTPUT / 'design_report.txt'}")
    print(f"wrote {OUTPUT / 'device.png'}")
    print(f"wrote {OUTPUT / 'lithography_contrast.png'}")


if __name__ == "__main__":
    main()
