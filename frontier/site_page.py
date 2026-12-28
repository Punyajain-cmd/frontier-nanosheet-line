"""Write the project website from the computed results.

    python -m frontier.site_page
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MPLBACKEND", "Agg")

from frontier import arithmetic, factory, interconnect, library, memory, optics, package, system
from frontier.expand import site_data

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
SITE = ROOT / "site"
IMAGES = ("device.png", "metal_image.png", "sram_butterfly.png", "machine.png", "system.png", "optics.png")


def table(headers: list[str], rows: list[list[str]]) -> str:
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "\n".join("      <tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f'    <div class="scroll"><table>\n      <tr>{head}</tr>\n{body}\n    </table></div>'


def page() -> str:
    cells = library.library()
    d = system.die()
    b = memory.bank()
    th = package.thermal_plan(d["power_w"])
    bumps = package.bump_plan(d["current"])
    period, peak = optics.best_period()
    window = optics.focus_window()
    data = json.dumps(site_data())

    closing = table(["Quantity", "Value"], [
        ["Fanout-of-4 delay", "1.90 ps"],
        ["Logic threshold", "270 mV"],
        ["SRAM read margin", "121 mV"],
        ["SRAM minimum supply", "0.60 V, mismatch limited"],
        ["NA 0.55 contrast at 11 nm", "0.78"],
        ["Intermediate-focus power", "259 W, after the hydrogen column"],
        ["Drive laser at 5 percent", "5.2 kW"],
        ["Collector heat", "122 W, 0.35 L/min water at 5 K"],
        ["Column", "5 Pa hydrogen over 5 m, transmission 0.962"],
        ["Scan", "0.46 m/s, 72 ms per field"],
        ["Wafer", "150 mm, 10 fields"],
        ["Machines", "26 for the wafer line and 5 for packaging"],
        ["Distillation", "37 stages, 11100 mm shell, 19.2 mm flood diameter"],
        ["Stack epitaxy", "30 min silicon at 0.5 nm/min, SiGe under 4 min"],
        ["Source and drain", "21 nm long, NMOS 22 nm wide, PMOS 34.66 nm wide"],
        ["Overlay allowance", "6.96 nm at 3 nm resist blur"],
        ["Compute die", f"{d['tops']:.0f} int8 TOPS in {d['power_w']:.1f} W"],
    ])
    cell_rows = table(["Cell", "Logical effort", "Parasitic", "FO4 delay", "Area"], [
        [c.name, f"{c.logical_effort:.2f}", f"{c.parasitic:.2f}",
         f"{c.delay(4 * c.input_capacitance) * 1e12:.2f} ps", f"{c.area * 1e12:.4f} um2"]
        for c in cells.values()
    ])
    adder_rows = table(["Bits", "Ripple", "Kogge-Stone"], [
        [str(n), f"{arithmetic.ripple_adder(n).delay * 1e12:.1f} ps", f"{arithmetic.prefix_adder(n).delay * 1e12:.1f} ps"]
        for n in (8, 16, 32, 64)
    ])
    metal_rows = table(["Level", "Pitch", "Resistance", "Role"], [
        [lv.name, f"{lv.pitch * 1e9:.0f} nm", f"{lv.wire(1e-6).resistance():.1f} ohm/um", lv.role]
        for lv in interconnect.STACK
    ])
    die_rows = table(["Quantity", "Value"], [
        ["Die", f"6 x 6 mm, {d['dies_per_wafer']} per wafer"],
        ["Multiply-accumulate cells", f"{d['macs']} at 4 GHz"],
        ["Throughput", f"{d['tops']:.0f} int8 TOPS, {d['tops_per_w']:.1f} TOPS/W"],
        ["SRAM", f"{d['memory']['bits'] / 8 / 2**20:.0f} MiB, {b['access'] * 1e12:.0f} ps bank access"],
        ["Transistors", f"{d['transistors'] / 1e9:.1f} billion"],
        ["Power", f"{d['power_w']:.1f} W, {d['current']:.0f} A"],
        ["M7 IR drop", f"{d['m7_drop'] * 1e3:.1f} mV per rail"],
    ])
    pkg_rows = table(["Quantity", "Value"], [
        ["Flip-chip bumps", f"{bumps['count']}, {bumps['current_per_bump'] * 1e3:.0f} mA per supply bump"],
        ["Corner mismatch on cooling", f"{bumps['mismatch_um']:.1f} um"],
        ["Reflow", f"{package.REFLOW_PEAK_C:.0f} C"],
        ["Junction to water", f"{th['r_total']:.2f} K/W"],
        ["Junction temperature", f"{th['junction_c']:.0f} C"],
        ["Coolant", f"{th['flow_l_min']:.2f} L/min"],
    ])
    fab_rows = table(["Tool", "Wafers per hour", "Basis"], [
        [r["tool"], f"{r['wph']:.1f}", r["basis"]] for r in factory.throughput()
    ])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Nanosheet chip, EUV scanner, and quartz-to-die line</title>
  <style>
    :root {{ color-scheme: light; }}
    body {{ margin: 0; font: 17px/1.5 "Palatino Linotype", Palatino, serif; color: #1c1c1c; background: #f6f4ef; }}
    main {{ max-width: 860px; margin: 0 auto; padding: 48px 24px 80px; }}
    h1 {{ font-size: 34px; line-height: 1.15; margin: 0 0 8px; }}
    h2 {{ font-size: 22px; margin: 36px 0 8px; }}
    p, li {{ max-width: 68ch; }}
    nav {{ display: flex; flex-wrap: wrap; gap: 6px 16px; margin: 16px 0 8px; font-size: 15px; }}
    .meta {{ color: #444; margin-bottom: 24px; }}
    .scroll {{ overflow-x: auto; }}
    table {{ border-collapse: collapse; width: 100%; margin: 12px 0 20px; background: #fff; }}
    th, td {{ border-bottom: 1px solid #ddd; text-align: left; padding: 8px 10px; }}
    th {{ font-weight: 600; }}
    img {{ width: 100%; height: auto; background: #fff; margin: 8px 0 4px; }}
    .caption {{ color: #444; font-size: 14px; margin-bottom: 20px; }}
    .tool {{ background: #fff; border: 1px solid #ddd; padding: 16px 18px; margin: 12px 0 20px; }}
    .tool label {{ display: block; margin-bottom: 12px; }}
    .tool input {{ width: 100%; max-width: 360px; display: block; }}
    .tool output {{ display: block; font-weight: 600; }}
    a {{ color: #1a3f7a; }}
    code {{ font-family: Consolas, monospace; font-size: 0.92em; }}
  </style>
</head>
<body>
  <main>
    <h1>A nanosheet chip, the scanner that prints it, and the line that builds it</h1>
    <p class="meta">Punya Malaiya Jain · IIT Madras · first-principles design note</p>
    <p>Three silicon sheets, each 5 nm thick, a 14 nm gate, 0.90 nm electrical oxide, 0.70 V. The metal half-pitch is 11 nm. That pitch needs EUV at NA 0.55. The line starts at quartz and ends at a packaged, cooled compute die.</p>
    <nav>
      <a href="#numbers">Numbers</a><a href="#transistor">Transistor</a><a href="#edge">Printed edge</a>
      <a href="#sram">SRAM</a><a href="#machine">Machine</a><a href="#optics">Mirror</a>
      <a href="#cells">Cells</a><a href="#die">Compute die</a><a href="#package">Package</a>
      <a href="#factory">Factory</a><a href="#explore">Explore</a>
    </nav>

    <h2 id="numbers">Closing numbers</h2>
{closing}

    <h2 id="transistor">Transistor</h2>
    <p>Scale length 9.50 nm. Swing 64.4 mV/dec at 25 C. DIBL 25.7 mV/V. NMOS on-current 992 uA/um at 10 nA/um off-current. The delay allows a 13 GHz inverter path. Heat does not: that path is 1048 W/cm2.</p>
    <img src="device.png" alt="NMOS current versus gate voltage, and swing and DIBL versus sheet thickness">
    <p class="caption">NMOS current, and swing and DIBL versus sheet thickness.</p>

    <h2 id="edge">Printed edge</h2>
    <p>193 nm immersion and EUV NA 0.33 with a conventional pupil have no image at 11 nm half-pitch. NA 0.55 prints it. Dipole photon noise leaves 7.55 nm of the space. A 3 nm resist blur on NA 0.55 leaves 6.96 nm for overlay.</p>
    <img src="metal_image.png" alt="Aerial image of an 11 nm line and space for three pupils">
    <p class="caption">Aerial image of an 11 nm line and space. A flat line is no image.</p>

    <h2 id="sram">SRAM</h2>
    <p>Hold margin 270 mV. Read margin 121 mV. Cell area 0.0137 um2. Bitline 10.3 ps. An 8 KiB bank is read in {b['access'] * 1e12:.0f} ps.</p>
    <img src="sram_butterfly.png" alt="Hold and read butterfly of the 6T SRAM cell">
    <p class="caption">Hold and read butterfly at 0.70 V.</p>

    <h2 id="machine">Machine</h2>
    <p>The scanner is drawn from the computed sizes: collector, vessel, and the 26-machine line that starts at quartz.</p>
    <img src="machine.png" alt="Air transmission over 5 m, and plasma radius versus collector angle">
    <p class="caption">Air transmission over 5 m, and plasma radius versus collector angle.</p>

    <h2 id="optics">Mirror and focus</h2>
    <p>A 40-pair Mo/Si mirror with a {period:.2f} nm period reflects {peak:.3f} with sharp interfaces. NILS at 11 nm half-pitch stays above 1.5 within {window['half_range'] * 1e9:.1f} nm of best focus.</p>
    <img src="optics.png" alt="Mo/Si reflectivity versus wavelength and NILS versus defocus">
    <p class="caption">Mirror reflectivity and the focus window.</p>

    <h2 id="cells">Standard cells and arithmetic</h2>
{cell_rows}
{adder_rows}
    <img src="system.png" alt="Adder delay versus width and repeated wire delay versus length">
    <p class="caption">Adder delay and repeated wire delay.</p>
{metal_rows}

    <h2 id="die">Compute die</h2>
{die_rows}

    <h2 id="package">Package and cooling</h2>
{pkg_rows}

    <h2 id="factory">Factory</h2>
    <p>The compute die uses {factory.mask_count()} masks. Throughput counts only the steps with a computed time.</p>
{fab_rows}

    <h2 id="explore">Explore</h2>
    <div class="tool">
      <label for="clock">Clock: <span id="clock-v"></span> GHz
        <input id="clock" type="range" min="1" max="8" step="0.5" value="4"></label>
      <output id="clock-out"></output>
      <label for="defects" style="margin-top:16px">Defects: <span id="defects-v"></span> per cm2
        <input id="defects" type="range" min="0" max="2" step="0.05" value="0.2"></label>
      <output id="defects-out"></output>
    </div>
    <p class="caption">Dynamic power scales with the clock. Leakage is held at its 85 C value. Yield uses the Murphy model.</p>

    <h2>Paper and files</h2>
    <p>The write-up is <a href="frontier_nanosheet_line.pdf">frontier_nanosheet_line.pdf</a>. The calculation archive is the <a href="https://huggingface.co/datasets/punyajain/frontier-nanosheet-line">Hugging Face dataset</a>. The droplet and the drive-laser pulse are outside the optical design. The 5 percent conversion stays an input.</p>
  </main>
  <script>
    const D = {data};
    const $ = (id) => document.getElementById(id);
    function update() {{
      const f = +$("clock").value;
      const power = D.dynamic_w * f / D.clock_ghz + D.leak_w;
      const tops = 2 * D.macs * f / 1000;
      const junction = D.water_c + power * D.r_total;
      $("clock-v").textContent = f.toFixed(1);
      $("clock-out").textContent = `${{tops.toFixed(0)}} TOPS, ${{power.toFixed(1)}} W, junction ${{junction.toFixed(0)}} C` + (junction > 85 ? " (above the 85 C limit)" : "");
      const d0 = +$("defects").value;
      const x = D.die_cm2 * d0;
      const y = x === 0 ? 1 : ((1 - Math.exp(-x)) / x) ** 2;
      $("defects-v").textContent = d0.toFixed(2);
      $("defects-out").textContent = `${{(100 * y).toFixed(1)}} percent yield, ${{Math.round(y * D.dies_per_wafer)}} good dies per wafer`;
    }}
    $("clock").addEventListener("input", update);
    $("defects").addEventListener("input", update);
    update();
  </script>
</body>
</html>
"""


def main() -> None:
    SITE.mkdir(exist_ok=True)
    for name in IMAGES:
        shutil.copyfile(OUTPUT / name, SITE / name)
    (SITE / "index.html").write_text(page(), encoding="utf-8")
    print(f"wrote {SITE / 'index.html'}")


if __name__ == "__main__":
    main()
