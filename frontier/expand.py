"""Write the system, packaging, factory, and optics reports.

    python -m frontier.expand
"""

from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MPLBACKEND", "Agg")

from frontier import arithmetic, factory, interconnect, library, memory, optics, package, system
from frontier.design import VDD
from frontier.machine_report import scenario_power
from frontier.manufacture import FIELD_Y_MM, SCAN_SPEED_M_S, fields_on_wafer

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"


def ps(seconds: float) -> str:
    return f"{seconds * 1e12:.1f} ps"


def system_text() -> str:
    lines: list[str] = []
    w = lines.append
    cells = library.library()
    w("From the inverter to a compute die")
    w("")
    w("Standard cells")
    w("  Each cell is widened with parallel fingers until its worst-case drive matches the inverter.")
    w("  cell    fingers N/P    effort   parasitic   FO4 delay   area um2")
    for cell in cells.values():
        fo = cell.delay(4.0 * cell.input_capacitance)
        w(
            f"  {cell.name:6}  {cell.n_fingers:4.2f}/{cell.p_fingers:4.2f}     {cell.logical_effort:5.2f}    "
            f"{cell.parasitic:5.2f}       {fo*1e12:5.2f} ps    {cell.area*1e12:.4f}"
        )
    dff = library.flip_flop()
    w(f"  D flip-flop: 8 inverter equivalents, clock-to-Q {ps(dff.delay)}, setup {ps(library.setup_time())}")
    w("")
    w("Adders")
    w("  bits   ripple delay   ripple devices   Kogge-Stone delay   Kogge-Stone devices")
    for bits in (8, 16, 32, 64):
        r, k = arithmetic.ripple_adder(bits), arithmetic.prefix_adder(bits)
        w(f"  {bits:4d}   {r.delay*1e12:8.1f} ps   {r.transistors:10d}       {k.delay*1e12:10.1f} ps      {k.transistors:12d}")
    w("  The Kogge-Stone path includes the wire capacitance of each prefix span.")
    w("")
    mult = arithmetic.multiplier(8)
    levels, compressors = arithmetic.wallace_levels(8)
    mac = arithmetic.mac_unit()
    w("Multiplier and multiply-accumulate cell")
    w(f"  8 x 8 Wallace multiplier      {ps(mult.delay)}, {mult.transistors} devices")
    w(f"  reduction                     {levels} levels, about {compressors} full adders")
    w(f"  MAC with 24-bit accumulator   {ps(mac.delay)}, {mac.transistors} devices, {mac.area*1e12:.1f} um2")
    w(f"  registers per MAC             {arithmetic.mac_registers()}")
    w("")
    b = memory.bank()
    w("SRAM bank, 256 x 256")
    w(f"  capacity                      {b['bits']//8//1024} KiB")
    w(f"  area with 25 percent periphery {b['area']*1e12:.0f} um2")
    w(f"  decoder                       {ps(b['decode'])}")
    w(f"  wordline driver, {b['driver_stages']} stages     {ps(b['driver'])}")
    w(f"  wordline RC on M4             {ps(b['wordline_rc'])}")
    w(f"  bitline                       {ps(b['bitline'])}")
    w(f"  sense latch                   {ps(b['sense'])}")
    w(f"  output driver                 {ps(b['output'])}")
    w(f"  access                        {ps(b['access'])}")
    w(f"  read energy                   {b['energy']*1e15:.0f} fJ per row, {b['energy_per_bit']*1e15:.2f} fJ per bit")
    w(f"  hold leakage at 25 C          {b['leakage']*1e6:.1f} uA")
    w("")
    w("Metal stack")
    w("  level  width nm  pitch nm  resistivity uohm.cm  R ohm/um   C fF/um   role")
    for level in interconnect.STACK:
        wire = level.wire(1e-6)
        w(
            f"  {level.name:4}   {wire.width*1e9:7.0f}   {level.pitch*1e9:7.0f}   {wire.resistivity()*1e8:12.2f}"
            f"         {wire.resistance():7.1f}   {wire.capacitance()*1e15:6.3f}   {level.role}"
        )
    w("  M4 to M7 are added because a die-wide wire on M1 is too slow.")
    w("  1 mm wire, with and without repeaters")
    for name in ("M1", "M4", "M6"):
        plan = interconnect.repeater_plan(interconnect.LEVELS[name], 1e-3)
        w(
            f"    {name}: {plan['segments']} segments of {plan['segment_length']*1e6:.1f} um, repeater x{plan['size']:.1f}, "
            f"{ps(plan['delay'])} against {plan['unbuffered']*1e9:.2f} ns unbuffered"
        )
    w("")
    d = system.die()
    cyc = system.cycle_budget()
    mem = d["memory"]
    tree = d["tree"]
    w("Compute die")
    w(f"  die                           {system.DIE_MM:.0f} x {system.DIE_MM:.0f} mm, {system.dies_per_field()} per field, {d['dies_per_wafer']} per wafer")
    w(f"  clock                         {system.CLOCK_HZ/1e9:.1f} GHz")
    w(f"  MAC cycle needed              {ps(cyc['needed'])} of {ps(cyc['period'])}")
    w(f"  systolic arrays               {d['arrays']} of {system.ARRAY_SIDE} x {system.ARRAY_SIDE}, {d['macs']} MACs")
    w(f"  arrays that fit the area      {d['by_area']}")
    w(f"  throughput                    {d['tops']:.0f} TOPS int8, {d['tops_per_w']:.1f} TOPS/W")
    w(f"  SRAM                          {mem['bits']/8/2**20:.0f} MiB in {mem['banks']} banks")
    w(f"  transistors                   {d['transistors']/1e9:.2f} billion")
    w(f"  energy per MAC at {system.MAC_ACTIVITY:.2f} activity {d['energy_per_mac']*1e15:.0f} fJ")
    w(f"  wire energy, 1.5 mm on M6     {d['wire_per_bit']*1e15:.0f} fJ per bit")
    w(f"  dynamic power                 {d['dynamic_w']:.1f} W")
    w(f"  clock power                   {d['clock_w']:.1f} W")
    w(f"  leakage at 85 C               {d['leak_w']:.1f} W")
    w(f"  total power                   {d['power_w']:.1f} W of a {d['budget_w']:.0f} W budget")
    w(f"  supply current                {d['current']:.1f} A")
    w(f"  clock tree                    {tree['depth']} H levels, {tree['wire_length']*1e3:.0f} mm of M6, insertion {ps(tree['insertion'])}")
    w(f"  across the die on M6          {ps(d['across']['delay'])} with {d['across']['segments']} repeaters")
    w(f"  across the die on M1          {d['local_across']['delay']*1e9:.2f} ns with {d['local_across']['segments']} repeaters")
    w(f"  M7 IR drop per rail           {d['m7_drop']*1e3:.1f} mV of a {d['rail_budget']*1e3:.1f} mV allowance")
    w("  The power budget sets the number of arrays. The area left over holds SRAM.")
    w("  SRAM capacity uses the rule-deck bitcell, which is smaller than a published cell.")
    w("  Die size, clock, activity, utilization, and the 100 W/cm2 budget are design choices.")
    w("  Delays are the step-input estimate, so the cycle slack is an upper bound.")
    return "\n".join(lines) + "\n"


def package_text() -> str:
    d = system.die()
    nx, ny = system.die_grid()
    cut = package.dicing_plan(nx, ny, fields_on_wafer())
    bumps = package.bump_plan(d["current"])
    th = package.thermal_plan(d["power_w"])
    lines: list[str] = []
    w = lines.append
    w("Packaging, from the probed wafer to a cooled part")
    w("")
    w("Steps")
    w("  P1. Plate copper pillars and solder caps on the pads. Machine: copper plating cell.")
    w("  P2. Dice the wafer. Machine: dicing saw.")
    w("  P3. Flip the die onto the substrate. Machine: flip-chip bonder.")
    w("  P4. Reflow the solder. Machine: reflow oven.")
    w("  P5. Underfill and cure. Machine: underfill dispenser.")
    w("  P6. Attach the copper lid over the interface material. Machine: flip-chip bonder.")
    w("  P7. Final test of the packaged part. Machine: final tester.")
    w("")
    w("Dicing")
    w(f"  blade                         {cut['blade_um']:.0f} um in a {cut['scribe_um']:.0f} um scribe")
    w(f"  margin each side              {cut['margin_um']:.0f} um")
    w(f"  cut length per wafer          {cut['cut_length_mm']/1000:.2f} m through {cut['depth_mm']*1000:.0f} um")
    w("")
    w("Flip-chip bumps")
    w(f"  bumps                         {bumps['count']} at {package.BUMP_PITCH_UM:.0f} um pitch")
    w(f"  bumps per supply rail         {bumps['supply']}")
    w(f"  current per supply bump       {bumps['current_per_bump']*1e3:.0f} mA")
    w(f"  current density               {bumps['current_density_a_cm2']:.0f} A/cm2")
    w(f"  corner distance from center   {bumps['dnp_mm']:.2f} mm")
    w(f"  expansion mismatch on cooling {bumps['mismatch_um']:.2f} um")
    w(f"  shear strain without underfill {bumps['shear_strain']*100:.1f} percent")
    w(f"  underfill volume              {bumps['underfill_mm3']:.2f} mm3")
    w(f"  reflow peak                   {package.REFLOW_PEAK_C:.0f} C, above the {package.SOLDER_LIQUIDUS_C:.0f} C SAC305 liquidus")
    w(f"  underfill cure                {package.UNDERFILL_CURE_C:.0f} C")
    w(f"  substrate                     {package.SUBSTRATE_MM:.0f} mm square, {package.ball_count()} balls at {package.BALL_PITCH_MM} mm")
    w("")
    w("Cooling")
    w(f"  silicon                       {th['r_si']:.3f} K/W")
    w(f"  interface material            {th['r_tim']:.3f} K/W")
    w(f"  copper lid and plate base     {th['r_cu']:.3f} K/W")
    w(f"  water channels                {th['r_conv']:.3f} K/W")
    w(f"  total                         {th['r_total']:.3f} K/W")
    w(f"  channel heat transfer         {th['h']:.0f} W/m2 K, laminar, Reynolds {th['reynolds']:.0f}")
    w(f"  water flow                    {th['flow_l_min']:.2f} L/min at a 5 K rise")
    w(f"  junction temperature          {th['junction_c']:.1f} C")
    w(f"  power at the 85 C limit       {th['max_power_w']:.0f} W")
    w("  Interface conductivity, bump size, and channel size are design choices.")
    return "\n".join(lines) + "\n"


def factory_text() -> str:
    d = system.die()
    area_cm2 = d["area"] * 1e4
    lines: list[str] = []
    w = lines.append
    w("Factory throughput, yield, and materials")
    w("")
    w(f"Masks                         {factory.mask_count()}")
    w(f"Wafers from one crystal body  {factory.wafers_in_body()}")
    w("")
    w("Throughput of one tool")
    rows = factory.throughput()
    for row in rows:
        w(f"  {row['tool']:22} {row['wph']:8.2f} wafers/h   {row['basis']}")
    slow = min(rows, key=lambda row: row["wph"])
    w(f"  The slowest timed step is the {slow['tool']}.")
    w("  Steps without a computed time are left out of this ledger.")
    w("")
    w(f"Die yield for a {area_cm2:.2f} cm2 die")
    w("  defects/cm2   Poisson   Murphy   negative binomial   good dies/wafer (Murphy)")
    for d0 in (0.05, 0.1, 0.2, 0.5, 1.0):
        m = factory.murphy_yield(area_cm2, d0)
        w(
            f"  {d0:8.2f}      {factory.poisson_yield(area_cm2, d0):6.3f}   {m:6.3f}   "
            f"{factory.negative_binomial_yield(area_cm2, d0):10.3f}          {m*d['dies_per_wafer']:8.0f}"
        )
    w("  Defect density is swept. No measured value is claimed.")
    w("")
    w("Copper plating, Faraday's law")
    for name in ("M1", "M4", "M6"):
        level = interconnect.LEVELS[name]
        p = factory.plating(24e-9 * level.scale)
        w(f"  {name}: {24*level.scale:.0f} nm in {p['seconds']:.1f} s at {p['current_a']:.2f} A")
    w("")
    w("Films on one wafer")
    for name, t, mg in factory.films():
        w(f"  {name:34} {t:7.1f} nm   {mg:7.2f} mg")
    e = factory.energy_per_wafer()
    w("")
    w("Raw-silicon energy per wafer")
    w(f"  arc furnace                   {e['furnace']:.1f} kWh")
    w(f"  Siemens rods                  {e['siemens']:.1f} kWh")
    w(f"  crystal puller                {e['puller']:.1f} kWh")
    w(f"  total                         {e['total']:.1f} kWh")
    return "\n".join(lines) + "\n"


def optics_text() -> str:
    period, peak = optics.best_period()
    rough = optics.roughness_for(0.68, period)
    window = optics.focus_window()
    motion = optics.stage_motion(SCAN_SPEED_M_S, FIELD_Y_MM * 1e-3)
    heats = optics.mirror_heat(scenario_power()["mirror_intermediate_focus_power"])
    si, mo = optics.index("Si"), optics.index("Mo")
    lines: list[str] = []
    w = lines.append
    w("Mirror, focus window, and stage motion")
    w("")
    w("Mo/Si multilayer, Parratt recursion on Henke scattering factors")
    w(f"  Si at 13.5 nm                 delta {1-si.real:.4f}, beta {si.imag:.4f}")
    w(f"  Mo at 13.5 nm                 delta {1-mo.real:.4f}, beta {mo.imag:.4f}")
    w(f"  best period                   {period:.2f} nm, Mo fraction {optics.GAMMA}")
    for pairs in (10, 20, 30, 40, 50):
        w(f"  {pairs:2d} pairs, sharp interfaces   {optics.reflectivity(period, pairs):.3f}")
    w(f"  bandwidth at half maximum     {optics.bandwidth(period):.2f} nm")
    w(f"  roughness that gives 0.68     {rough:.2f} nm rms")
    w("  The power budget keeps the measured 0.68. This stack shows where that number sits.")
    w(f"  ideal peak                    {peak:.3f}")
    w("")
    w("In-band heat on each mirror, from the 249 W that reaches the mirrors")
    w("  " + ", ".join(f"{h:.1f}" for h in heats) + " W")
    w("")
    w("Focus window at 11 nm half-pitch, NA 0.55")
    w("  defocus nm   contrast   NILS")
    for z, c, n in window["rows"][:9]:
        w(f"  {z*1e9:8.0f}     {c:7.2f}   {n:5.2f}")
    w(f"  NILS stays above {window['floor']} within +/- {window['half_range']*1e9:.1f} nm")
    w(f"  Rayleigh depth of focus       {window['rayleigh']*1e9:.1f} nm")
    w("")
    w("Stage motion at 30 percent duty")
    w(f"  expose per field              {motion['expose']*1e3:.0f} ms")
    w(f"  turnaround per field          {motion['idle']*1e3:.0f} ms")
    w(f"  wafer stage acceleration      {motion['accel']:.1f} m/s2")
    w(f"  overshoot                     {motion['overshoot']*1e3:.1f} mm")
    w(f"  reticle stage at 4x           {motion['reticle_speed']:.2f} m/s, {motion['reticle_accel']:.0f} m/s2")
    return "\n".join(lines) + "\n"


def plots() -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    bits = [4, 8, 16, 32, 64]
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.0))
    axes[0].plot(bits, [arithmetic.ripple_adder(b).delay * 1e12 for b in bits], "o-", color="#b85c38", label="ripple")
    axes[0].plot(bits, [arithmetic.prefix_adder(b).delay * 1e12 for b in bits], "o-", color="#1f4e79", label="Kogge-Stone")
    axes[0].set_xscale("log", base=2)
    axes[0].set_xticks(bits, [str(b) for b in bits])
    axes[0].set_xlabel("adder width (bits)")
    axes[0].set_ylabel("delay (ps)")
    axes[0].set_title("Adder delay")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend(frameon=False)

    lengths = [10 ** (e / 10) * 1e-6 for e in range(0, 41)]
    for name, color in (("M1", "#b85c38"), ("M4", "#6b7280"), ("M6", "#0f766e")):
        level = interconnect.LEVELS[name]
        axes[1].loglog([l * 1e6 for l in lengths], [interconnect.repeater_plan(level, l)["delay"] * 1e12 for l in lengths], color=color, label=name)
    axes[1].set_xlabel("wire length (um)")
    axes[1].set_ylabel("repeated delay (ps)")
    axes[1].set_title("Wire delay with repeaters")
    axes[1].grid(True, which="both", alpha=0.3)
    axes[1].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUTPUT / "system.png", dpi=140)
    plt.close(fig)

    period, _ = optics.best_period()
    rough = optics.roughness_for(0.68, period)
    wls = [12.8 + 0.02 * i for i in range(71)]
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.0))
    axes[0].plot(wls, [optics.reflectivity(period, 40, x) for x in wls], color="#1f4e79", label="sharp interfaces")
    axes[0].plot(wls, [optics.reflectivity(period, 40, x, roughness_nm=rough) for x in wls], color="#b85c38", label=f"{rough:.2f} nm roughness")
    axes[0].set_xlabel("wavelength (nm)")
    axes[0].set_ylabel("reflectivity")
    axes[0].set_title("40-pair Mo/Si mirror")
    axes[0].grid(True, alpha=0.3)
    axes[0].set_ylim(0, 0.95)
    axes[0].legend(frameon=False, loc="upper left", fontsize=8)
    window = optics.focus_window()
    rows = window["rows"][:9]
    axes[1].plot([z * 1e9 for z, _, _ in rows], [n for _, _, n in rows], "o-", color="#0f766e")
    axes[1].axhline(window["floor"], color="#b85c38", ls="--", lw=1)
    axes[1].set_xlabel("defocus (nm)")
    axes[1].set_ylabel("NILS")
    axes[1].set_title("Focus window, 11 nm half-pitch")
    axes[1].grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUTPUT / "optics.png", dpi=140)
    plt.close(fig)


def site_data() -> dict:
    d = system.die()
    th = package.thermal_plan(d["power_w"])
    return {
        "die_cm2": round(d["area"] * 1e4, 4),
        "dies_per_wafer": d["dies_per_wafer"],
        "macs": d["macs"],
        "clock_ghz": system.CLOCK_HZ / 1e9,
        "dynamic_w": round(d["dynamic_w"] + d["clock_w"], 3),
        "leak_w": round(d["leak_w"], 3),
        "r_total": round(th["r_total"], 4),
        "water_c": package.WATER_IN_C + package.WATER_RISE_K,
        "vdd": VDD,
        "fmax_ghz": round(system.cycle_budget()["fmax"] / 1e9, 2),
    }


def main() -> None:
    OUTPUT.mkdir(exist_ok=True)
    for name, text in (
        ("SYSTEM.txt", system_text()),
        ("PACKAGE.txt", package_text()),
        ("FACTORY.txt", factory_text()),
        ("OPTICS.txt", optics_text()),
    ):
        (OUTPUT / name).write_text(text, encoding="utf-8")
        print(text, end="")
        print(f"wrote {OUTPUT / name}\n")
    (OUTPUT / "site_data.json").write_text(json.dumps(site_data(), indent=2) + "\n", encoding="utf-8")
    plots()


if __name__ == "__main__":
    main()
