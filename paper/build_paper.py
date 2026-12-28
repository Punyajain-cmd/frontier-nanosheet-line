"""Write the project paper as Markdown and PDF.

    python paper/build_paper.py
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib import colors

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
PAPER = ROOT / "paper"
OUTPUT = ROOT / "output"
PDF = PAPER / "frontier_nanosheet_line.pdf"
MD = PAPER / "frontier_nanosheet_line.md"

MARKDOWN = """# A first-principles nanosheet chip, EUV scanner, and quartz-to-die line

Punya Malaiya Jain
IIT Madras

## Abstract

This note designs one logic chip from electrostatics, then designs the printer and the factory that the computed dimensions require. The transistor is three silicon sheets, each 5 nm thick, with 0.90 nm electrical oxide and a 14 nm gate, operated at 0.70 V. The metal half-pitch is 11 nm. That pitch has no image on 193 nm immersion or on EUV at NA 0.33 with a conventional pupil. EUV at NA 0.55 prints it with contrast 0.78. The scanner needs 259 W at intermediate focus, a stage speed of 0.46 m/s, and a hydrogen column at 5 Pa. The line starts at quartz and ends at a probed die, on 26 machines. The same cells then build a 6 mm compute die, which five packaging machines turn into a cooled part. Every number below is either computed in this project or named as an input.

## 1. What is being scored

Geometric scaling of the gate length is no longer the only useful score. The quantity that matters here is time: gate delay, bitline delay, wire delay, and the time to expose one field. The chip is thermally limited at the inverter clock that the delay itself allows. The SRAM minimum supply is limited by mismatch. The metal pitch is limited by the pupil.

A published multilayer scaling argument motivated the time scoreboard. Production claims in that document were not used as inputs.

## 2. Transistor

A wide nanosheet is treated as a symmetric double-gate MOSFET. The scale length comes from the first eigenvalue of the silicon and oxide stack. At 5 nm silicon and 0.90 nm electrical oxide the scale length is 9.50 nm, so L/lambda = 1.47. L/lambda reaches 1.50 at 14.25 nm, where DIBL is 24.7 mV/V against 25.7 mV/V at 14 nm. The 14 nm gate stays, because the electrostatics are the check. Sidewall wrap is omitted, which makes short-channel control slightly pessimistic. The perimeter used for current still includes the sidewalls.

Current is the virtual-source model. Threshold is set by the off-current target, not by a channel implant. Logic off-current is 10 nA/um. SRAM off-current is 1 nA/um.

| Quantity | Value |
| --- | --- |
| Scale length | 9.50 nm |
| Swing, 25 C / 85 C | 64.4 / 76.8 mV/dec |
| DIBL | 25.7 mV/V |
| Logic threshold | 270 mV |
| NMOS on-current | 992 uA/um |
| PMOS on-current | 0.70 mA/um at Wp/Wn = 1.58 |
| Fanout-of-4 delay | 1.90 ps |
| Logical-effort tau | 0.43 ps |

Copper at 12 nm by 24 nm has resistivity 18.73 uohm.cm after sidewall and grain-boundary scattering. A 1 mm wire has Elmore delay 29.5 ns. Wire delay equals the fanout-of-4 delay at about 8 um.

At the clock set by a 40-stage fanout-of-4 path, 13.2 GHz, the inverter power density is 1048 W/cm2. At 4 GHz and activity 0.01 it is 64 W/cm2. The delay allows the higher clock. Heat does not.

## 3. SRAM and the sense latch

The 6T cell uses the same sheets, with a higher threshold. Hold static noise margin is 270 mV. Read margin is 121 mV. The cell drawn by the rule deck is 0.0137 um2. A 256-cell bitline develops 100 mV in 10.3 ps. Pelgrom mismatch, with A_vt = 1 mV.um, limits the supply to 0.60 V. The cell is still bistable below that.

A minimum-width sense latch has a 6-sigma offset of 116 mV, larger than the 100 mV signal. The latch sheets are widened to 34 nm and 54 nm until the offset falls to 95 mV.

## 4. Printing the 11 nm half-pitch

Half-pitch = k1 lambda / NA. At 11 nm, 193 nm immersion and EUV NA 0.33 with a conventional pupil both have contrast zero: the first orders miss the pupil. A dipole on NA 0.33 restores contrast 0.61, and only for one line direction. EUV NA 0.55 with a conventional pupil has contrast 0.78 and prints both directions in one exposure.

Photon shot noise is counted in an 11 nm by 3 nm edge at 30 mJ/cm2 with 15 percent absorption: 101 photons, relative noise 0.100. On the dipole image the 1-sigma edge is 0.57 nm. Both sides of one 11 nm space then consume 3.45 nm, leaving 7.55 nm.

On NA 0.55 the aerial image was blurred by a Gaussian. Space left is 11 nm minus both 3-sigma photon edges after that blur. Overlay has to fit in the remainder.

| Blur sigma | NILS | Space left |
| --- | --- | --- |
| 0 nm | 2.51 | 8.37 nm |
| 2 nm | 2.11 | 7.87 nm |
| 3 nm | 1.63 | 6.96 nm |
| 5 nm | 0.82 | 2.97 nm |

No resist-blur sigma was invented. The table is the budget.

## 5. Scanner, vacuum, and collector

Dose is 30 mJ/cm2. The field is 26 mm by 33 mm. The path has 11 multilayer reflections at 0.68 each, and no pellicle. Mirror transmission is 0.0144. Wafer power during exposure is 1.07 W. Mirrors alone need 249 W at intermediate focus. Hydrogen at 5 Pa over 5 m transmits 0.962, so the flange must deliver 259 W and the photon rate is 1.76e19 per second. At a published 5 percent in-band conversion, the drive laser is 5.2 kW. That 5 percent is an input. The hydrogen attenuation, 0.0078 /m at 5 Pa, is also an input.

Air absorption is scaled from one published anchor: 30 percent of 13.5 nm light lost over 2 m at 10 mbar. Five metres of air then needs 11.3 Pa for 99 percent transmission. The operating gas is hydrogen, held at 5 Pa. The air anchor and the hydrogen coefficient are separate published inputs. The STEP vessel has inner volume 0.885 m3 and inner wall area 5.88 m2. Ideal pump-down from atmosphere to 5 Pa needs 14.6 L/s for 10 minutes or 4.9 L/s for 30 minutes. Unbaked stainless steel outgasses at 3e-10 mbar L/s/cm2 after 10 h. The empty shell then needs 0.0004 L/s to hold 5 Pa, far below the pump-down speed.

Etendue accepted by the scanner is at most 3.3 mm2.sr. A 60 degree collector and that etendue fix the plasma radius at 0.67 mm. The collector is an ellipsoid: focus separation 500 mm, vertex standoff 120 mm, rim radius 130.3 mm. It reflects 0.68 of the in-band light, so it must reject 122 W. Water with a 5 K rise carries that heat at 0.35 L/min.

Scan speed is wafer power divided by slit length and dose: 0.46 m/s. One 33 mm field takes 72 ms. The 150 mm wafer holds 10 fields, 0.72 s of exposure and 2.40 s at 30 percent duty, inside the 24 s slot of 150 wafers per hour. The 259 W source is sized for the 100-field case.

The droplet, the nozzle, and the laser pulse are outside this optical design.

## 6. From quartz to the die

The wafer is 150 mm, which holds 10 fields. A 100 mm wafer holds only 2. Isolation is 25 nm of thermal oxide, grown at 1000 C for 65 min. The seed is bonded and the stack is grown: 5 nm silicon, 10 nm SiGe at 30 percent Ge. The stack is 35 nm tall, 15 nm of silicon and 20 nm of SiGe. Silicon grows at 550 C with silane, about 0.5 nm/min, so 30 min. SiGe grows at 500 C. The published rate is above 5 nm/min, so 4 min is an upper bound. The gate dielectric is 0.4 nm chemical oxide plus hafnium oxide, 31 ALD cycles at 300 C, annealed at 550 C, landing at 0.90 nm electrical thickness. Threshold is a work function. Source and drain length is 21 nm: the 45 nm pitch minus the 14 nm gate minus two 5 nm spacers. NMOS width is 22 nm and PMOS width is 34.66 nm. The 200 ohm-um and 250 ohm-um resistances set the doping. There is no well implant and no spike anneal.

Heat treatments do not share one furnace. The arc furnace runs near 2000 C, the Siemens rod at 1100 C, the melt at 1414 C, the oxide at 1000 C, the pre-epitaxy bake at 800 C, silicon epitaxy at 550 C, SiGe epitaxy and release at 500 C, and copper at or below 400 C.

Raw silicon for a 7.91 kg crystal charge is 16.9 kg quartz and 6.8 kg carbon. The crystal body is 120 mm. The Siemens rod is 1.77 m at 50 mm and takes 103 h at the laboratory rate 3.4 um/min. Stoichiometric trichlorosilane for that charge is 38.1 kg. A pilot Siemens yield of 25 to 30 percent means the rod is fed more than that. At 25 percent, the heavier end, the feed is 152.5 kg. Antoine vapor pressures give relative volatility 2.44 at 304.8 K. Fenske needs 15.5 stages for a 99.9 percent split. Underwood minimum reflux is 1.03. At 1.2 times that reflux, the Gilliland count is 37 stages. At 300 mm tray spacing the shell is 11100 mm. The Souders-Brown flood diameter is 19.2 mm.

Fourteen masks run on the one NA 0.55 scanner. Machine 26 inspects the mask multilayer at 13.5 nm. Each machine has an editable STEP solid. Those solids are sized bodies, not shop drawings of every valve and fastener.

{EXPANSION}

## 10. Limits

The electrostatics omit sidewall wrap. The imaging model is scalar. The 5 percent conversion is not derived. The hydrogen attenuation is not derived. Overlay is specified by the space left after resist blur: 6.96 nm at 3 nm blur. No measured overlay-tool number is claimed. The Siemens yield is a published pilot input. Source and drain length is closed from the pitch. The raised thickness is not fixed by the current model, and the published blanket rates are not a lateral fill rate. The STEP files do not specify fasteners, seals, or control software. The compute die is estimated from cell counts and has no placed layout. The droplet and the drive-laser pulse are not designed.

## References

1. Y. Taur, analytic solutions of charge and capacitance in symmetric and asymmetric double-gate MOSFETs, IEEE Transactions on Electron Devices, 2001.
2. M. Lundstrom and Z. Ren, essential physics of carrier transport in nanoscale MOSFETs.
3. V. Banine, EUV lithography: historical perspective and road ahead, 2014. Vacuum anchor: 30 percent loss over 2 m at 10 mbar.
4. B. E. Deal and A. S. Grove, general relationship for the thermal oxidation of silicon, 1965. Thin-oxide rates used here are the later correction, not the 1965 thick-oxide table.
5. M. J. M. Pelgrom, A. C. J. Duinmaijer, and A. P. G. Welbers, matching properties of MOS transistors, IEEE Journal of Solid-State Circuits, 1989.
6. A. F. Mayadas and M. Shatzkes, electrical-resistivity model for polycrystalline films, Physical Review B, 1970.
7. K. Fuchs, conduction electrons in thin metallic films, 1938; E. H. Sondheimer, mean free path in thin metallic films, 1952.
8. M. van de Kerkhof, A. Yakunin, V. Kvon, et al., plasma-assisted discharges and charging in EUV-induced plasma, arXiv:2012.03027. Hydrogen attenuation 0.0078 /m at 5 Pa.
9. V. Baglin, outgassing properties of vacuum materials for particle accelerators, arXiv:2006.07124. Unbaked stainless steel, 3e-10 mbar L/s/cm2 after 10 h.
10. A. C. Jenkins and G. F. Chambers, vapor pressures of silicon compounds, Industrial and Engineering Chemistry, 1954. Antoine coefficients as compiled by NIST.
11. K. Hata and M. Akiyama, pilot Siemens deposition of silicon rods, 1971. Silicon yield from trichlorosilane, 25 to 30 percent.
12. K. Hata, production of polycrystalline high-purity silicon, Bulletin of the Japan Institute of Metals, 1981. About 25 percent of the feed becomes silicon, 25 percent silicon tetrachloride, and 50 percent remains trichlorosilane.
13. European Patent EP0259759. Silane at 550 C grows epitaxial silicon at approximately 0.5 nm/min.
14. H. E. Eduljee, equations replace Gilliland's plot, Hydrocarbon Processing, 1975.
15. B. L. Henke, E. M. Gullikson, and J. C. Davis, X-ray interactions, Atomic Data and Nuclear Data Tables, 1993.
16. L. G. Parratt, surface studies of solids by total reflection of X-rays, Physical Review, 1954.
17. I. Sutherland, B. Sproull, and D. Harris, Logical Effort, 1999.
18. H. B. Bakoglu, Circuits, Interconnections, and Packaging for VLSI, 1990.
19. B. T. Murphy, cost-size optima of monolithic integrated circuits, Proceedings of the IEEE, 1964.
"""


def expansion_sections() -> list[tuple[str, str]]:
    from frontier import arithmetic, factory, interconnect, library, memory, optics, package, system

    cells = library.library()
    d = system.die()
    b = memory.bank()
    th = package.thermal_plan(d["power_w"])
    bumps = package.bump_plan(d["current"])
    period, peak = optics.best_period()
    window = optics.focus_window()
    m1 = interconnect.repeater_plan(interconnect.LEVELS["M1"], 1e-3)
    m6 = interconnect.repeater_plan(interconnect.LEVELS["M6"], 1e-3)
    slow = min(factory.throughput(), key=lambda row: row["wph"])
    return [
        (
            "7. Cells, arithmetic, and the compute die",
            f"Series stacks solved from the transistor current give a NAND2 logical effort of {cells['NAND2'].logical_effort:.2f} "
            f"and a NOR2 effort of {cells['NOR2'].logical_effort:.2f}. A 32-bit Kogge-Stone adder takes "
            f"{arithmetic.prefix_adder(32).delay*1e12:.1f} ps against {arithmetic.ripple_adder(32).delay*1e12:.1f} ps for a ripple adder. "
            f"An 8-bit multiply-accumulate cell takes {d['mac'].delay*1e12:.1f} ps and {d['mac'].transistors} devices. "
            f"An 8 KiB SRAM bank is read in {b['access']*1e12:.0f} ps. Four wider copper levels carry die-wide signals: "
            f"1 mm on M6 takes {m6['delay']*1e12:.0f} ps with repeaters, against {m1['delay']*1e12:.0f} ps on M1. "
            f"The 6 mm die runs {d['macs']} multiply-accumulate cells at 4 GHz for {d['tops']:.0f} int8 TOPS in {d['power_w']:.1f} W, "
            f"with {d['memory']['bits']/8/2**20:.0f} MiB of SRAM. The 100 W/cm2 power budget sets the number of cells.",
        ),
        (
            "8. Packaging and the factory",
            f"The die sits on {bumps['count']} flip-chip bumps. Each supply bump carries {bumps['current_per_bump']*1e3:.0f} mA. "
            f"Cooling from the solder liquidus moves the corner bump {bumps['mismatch_um']:.1f} um, so the gap is underfilled. "
            f"A water cold plate holds the junction at {th['junction_c']:.0f} C through {th['r_total']:.2f} K/W. "
            f"The die uses {factory.mask_count()} masks and {d['dies_per_wafer']} dies fit on a wafer. "
            f"At 0.2 defects/cm2 the Murphy yield is {factory.murphy_yield(d['area']*1e4, 0.2):.2f}. "
            f"The slowest timed tool is the {slow['tool']} at {slow['wph']:.1f} wafers per hour.",
        ),
        (
            "9. Mirror and focus window",
            f"Henke scattering factors and the Parratt recursion give a Mo/Si period of {period:.2f} nm and an ideal "
            f"reflectivity of {peak:.3f} at 40 pairs. An interface roughness of {optics.roughness_for(0.68, period):.2f} nm rms "
            f"brings that to the 0.68 used in the power budget. NILS at 11 nm half-pitch stays above 1.5 within "
            f"{window['half_range']*1e9:.1f} nm of best focus.",
        ),
    ]


def styles():
    base = getSampleStyleSheet()
    base.add(ParagraphStyle(name="CoverTitle", fontName="Times-Bold", fontSize=16, leading=20, spaceAfter=8))
    base.add(ParagraphStyle(name="Author", fontName="Times-Italic", fontSize=11, leading=14, spaceAfter=2))
    base.add(ParagraphStyle(name="SectionHead", fontName="Times-Bold", fontSize=13, leading=16, spaceBefore=12, spaceAfter=6, keepWithNext=True))
    base.add(ParagraphStyle(name="Body", fontName="Times-Roman", fontSize=10.5, leading=14, spaceAfter=8))
    base.add(ParagraphStyle(name="Caption", fontName="Times-Italic", fontSize=9, leading=12, spaceBefore=2, spaceAfter=10))
    base.add(ParagraphStyle(name="PaperBullet", fontName="Times-Roman", fontSize=10.5, leading=14, leftIndent=12))
    return base


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Times-Roman", 9)
    canvas.drawString(22 * mm, 12 * mm, "Nanosheet chip, EUV scanner, and quartz-to-die line")
    canvas.drawRightString(A4[0] - 22 * mm, 12 * mm, str(doc.page))
    canvas.restoreState()


def figure(path: Path, caption: str, width_mm: float = 160):
    with PILImage.open(path) as source:
        aspect = source.height / source.width
    img = Image(str(path), width=width_mm * mm, height=width_mm * mm * aspect)
    img.hAlign = "CENTER"
    return [img, Paragraph(caption, styles()["Caption"])]


def build_pdf() -> None:
    PAPER.mkdir(exist_ok=True)
    style = styles()
    story = [
        Paragraph("A first-principles nanosheet chip, EUV scanner, and quartz-to-die line", style["CoverTitle"]),
        Paragraph("Punya Malaiya Jain", style["Author"]),
        Paragraph("IIT Madras", style["Author"]),
        Spacer(1, 8),
        Paragraph("Abstract", style["SectionHead"]),
        Paragraph(
            "This note designs one logic chip from electrostatics, then designs the printer and the factory that the computed dimensions require. The transistor is three silicon sheets, each 5 nm thick, with 0.90 nm electrical oxide and a 14 nm gate, operated at 0.70 V. The metal half-pitch is 11 nm. That pitch has no image on 193 nm immersion or on EUV at NA 0.33 with a conventional pupil. EUV at NA 0.55 prints it with contrast 0.78. The scanner needs 259 W at intermediate focus. The line starts at quartz and ends at a probed die, on 26 machines. The same cells then build a 6 mm compute die, which five packaging machines turn into a cooled part.",
            style["Body"],
        ),
        Paragraph("1. What is being scored", style["SectionHead"]),
        Paragraph(
            "The quantity that matters here is time: gate delay, bitline delay, wire delay, and the time to expose one field. The chip is thermally limited at the inverter clock that the delay itself allows. The SRAM minimum supply is limited by mismatch. The metal pitch is limited by the pupil. A published multilayer scaling argument motivated the time scoreboard. Production claims in that document were not used as inputs.",
            style["Body"],
        ),
        Paragraph("2. Transistor", style["SectionHead"]),
        Paragraph(
            "A wide nanosheet is treated as a symmetric double-gate MOSFET. At 5 nm silicon and 0.90 nm electrical oxide the scale length is 9.50 nm, so L/lambda = 1.47. L/lambda reaches 1.50 at 14.25 nm, where DIBL is 24.7 mV/V. The 14 nm gate stays. Sidewall wrap is omitted in the electrostatics. Current is the virtual-source model. Threshold is set by the off-current target. Logic off-current is 10 nA/um.",
            style["Body"],
        ),
    ]
    data = [
        ["Quantity", "Value"],
        ["Scale length", "9.50 nm"],
        ["Swing, 25 C / 85 C", "64.4 / 76.8 mV/dec"],
        ["DIBL", "25.7 mV/V"],
        ["Logic threshold", "270 mV"],
        ["NMOS on-current", "992 uA/um"],
        ["Fanout-of-4 delay", "1.90 ps"],
        ["1 mm copper Elmore", "29.5 ns"],
    ]
    table = Table(data, colWidths=[80 * mm, 70 * mm])
    table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), "Times-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Times-Roman"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("BACKGROUND", (0, 0), (-1, 0), colors.Color(0.92, 0.92, 0.92)),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.Color(0.6, 0.6, 0.6)),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            "At the clock set by a 40-stage fanout-of-4 path, 13.2 GHz, the inverter power density is 1048 W/cm2. At 4 GHz and activity 0.01 it is 64 W/cm2. The delay allows the higher clock. Heat does not.",
            style["Body"],
        )
    )
    story.extend(figure(OUTPUT / "device.png", "Figure 1. NMOS current, and swing and DIBL versus sheet thickness."))
    story.append(Paragraph("3. SRAM and the sense latch", style["SectionHead"]))
    story.append(
        Paragraph(
            "Hold static noise margin is 270 mV. Read margin is 121 mV. The cell is 0.0137 um2. A 256-cell bitline develops 100 mV in 10.3 ps. Mismatch limits the supply to 0.60 V. The sense latch is widened until its 6-sigma offset, 95 mV, sits under that signal.",
            style["Body"],
        )
    )
    story.extend(figure(OUTPUT / "sram_butterfly.png", "Figure 2. Hold and read butterfly of the 6T cell at 0.70 V.", 120))
    story.append(Paragraph("4. Printing the 11 nm half-pitch", style["SectionHead"]))
    story.append(
        Paragraph(
            "At 11 nm half-pitch, 193 nm immersion and EUV NA 0.33 with a conventional pupil both have contrast zero. A dipole on NA 0.33 restores contrast 0.61 for one line direction. EUV NA 0.55 has contrast 0.78 and prints both directions once. Dipole photon noise leaves 7.55 nm of the 11 nm space. On NA 0.55, a 3 nm Gaussian blur leaves 6.96 nm. Overlay has to fit in the remainder. No resist-blur sigma was invented.",
            style["Body"],
        )
    )
    story.extend(figure(OUTPUT / "metal_image.png", "Figure 3. Aerial image of an 11 nm line and space. A flat line is no image."))
    story.append(Paragraph("5. Scanner, vacuum, and collector", style["SectionHead"]))
    story.append(
        Paragraph(
            "With no pellicle, mirrors alone need 249 W. Hydrogen at 5 Pa over 5 m transmits 0.962, so intermediate focus is 259 W and the drive laser at 5 percent is 5.2 kW. Five metres of air needs 11.3 Pa for 99 percent transmission. The operating column is 5 Pa hydrogen. Those two anchors are separate published inputs. The STEP vessel volume is 0.885 m3. Ideal pump-down to 5 Pa needs 14.6 L/s for 10 minutes. Empty-shell outgassing needs 0.0004 L/s to hold that pressure. The collector rim radius is 130.3 mm, the plasma radius is 0.67 mm, and the collector must reject 122 W, which 0.35 L/min of water carries at a 5 K rise. Scan speed is 0.46 m/s. One field takes 72 ms. Ten fields on the 150 mm wafer fit in the 24 s wafer slot. The droplet and the laser pulse are outside this optical design.",
            style["Body"],
        )
    )
    story.extend(figure(OUTPUT / "machine.png", "Figure 4. Air transmission over 5 m, and plasma radius versus collector angle."))
    story.append(Paragraph("6. From quartz to the die", style["SectionHead"]))
    story.append(
        Paragraph(
            "The wafer is 150 mm and holds 10 fields. Isolation is 25 nm of oxide grown at 1000 C for 65 min. Hafnium oxide takes 31 cycles at 300 C and a 550 C anneal. Threshold is a work function. There is no well implant. The stack is 15 nm of silicon and 20 nm of SiGe. Silicon grows in 30 min at the published silane rate of about 0.5 nm/min at 550 C. SiGe grows at 500 C, and 4 min is an upper bound at 5 nm/min. Source and drain length is 21 nm, from the 45 nm pitch minus the 14 nm gate minus two 5 nm spacers. NMOS width is 22 nm and PMOS width is 34.66 nm. A Siemens pilot yield of 25 percent feeds 152.5 kg of trichlorosilane. Distillation uses relative volatility 2.44, reflux 1.24, and 37 stages, in an 11100 mm shell. The flood diameter is 19.2 mm. Fourteen masks run on one NA 0.55 scanner. Twenty-six machines take quartz to a probed die. The STEP files are editable sized bodies.",
            style["Body"],
        )
    )
    figures = {
        0: ("system.png", "Figure 5. Adder delay and repeated wire delay."),
        2: ("optics.png", "Figure 6. Mo/Si reflectivity and the focus window."),
    }
    for index, (title, body) in enumerate(expansion_sections()):
        story.append(Paragraph(title, style["SectionHead"]))
        story.append(Paragraph(body, style["Body"]))
        if index in figures:
            name, caption = figures[index]
            story.extend(figure(OUTPUT / name, caption))
    story.append(Paragraph("10. Limits", style["SectionHead"]))
    story.append(
        Paragraph(
            "The electrostatics omit sidewall wrap. The imaging model is scalar. The 5 percent conversion is not derived. The hydrogen attenuation is not derived. Overlay is specified by the space left after resist blur: 6.96 nm at 3 nm blur. No measured overlay-tool number is claimed. The Siemens yield is a published pilot input. Source and drain length is closed from the pitch. The raised thickness is not fixed by the current model. The STEP files do not specify fasteners, seals, or control software. The compute die is estimated from cell counts and has no placed layout. The droplet and the drive-laser pulse are not designed.",
            style["Body"],
        )
    )
    story.append(Paragraph("References", style["SectionHead"]))
    refs = [
        "Y. Taur, IEEE Transactions on Electron Devices, 2001, double-gate electrostatics.",
        "M. Lundstrom and Z. Ren, essential physics of carrier transport in nanoscale MOSFETs.",
        "V. Banine, EUV lithography: historical perspective and road ahead, 2014.",
        "B. E. Deal and A. S. Grove, Journal of Applied Physics, 1965. Thin-oxide rates used here are the later correction.",
        "M. J. M. Pelgrom, A. C. J. Duinmaijer, and A. P. G. Welbers, IEEE Journal of Solid-State Circuits, 1989.",
        "A. F. Mayadas and M. Shatzkes, Physical Review B, 1970.",
        "K. Fuchs, 1938; E. H. Sondheimer, 1952.",
        "M. van de Kerkhof et al., arXiv:2012.03027. Hydrogen attenuation 0.0078 /m at 5 Pa.",
        "V. Baglin, arXiv:2006.07124. Unbaked stainless outgassing after 10 h.",
        "A. C. Jenkins and G. F. Chambers, Industrial and Engineering Chemistry, 1954.",
        "K. Hata and M. Akiyama, pilot Siemens deposition, 1971. Silicon yield 25 to 30 percent.",
        "K. Hata, Bulletin of the Japan Institute of Metals, 1981. Split about 25 percent silicon, 25 percent silicon tetrachloride, 50 percent unreacted trichlorosilane.",
        "EP0259759. Silane at 550 C grows silicon at approximately 0.5 nm/min.",
        "H. E. Eduljee, equations replace Gilliland's plot, Hydrocarbon Processing, 1975.",
        "B. L. Henke, E. M. Gullikson, and J. C. Davis, Atomic Data and Nuclear Data Tables, 1993.",
        "L. G. Parratt, Physical Review, 1954.",
        "I. Sutherland, B. Sproull, and D. Harris, Logical Effort, 1999.",
        "H. B. Bakoglu, Circuits, Interconnections, and Packaging for VLSI, 1990.",
        "B. T. Murphy, Proceedings of the IEEE, 1964.",
    ]
    story.append(
        ListFlowable(
            [ListItem(Paragraph(item, style["PaperBullet"])) for item in refs],
            bulletType="1",
            start="1",
            leftIndent=16,
        )
    )
    doc = SimpleDocTemplate(
        str(PDF),
        pagesize=A4,
        leftMargin=22 * mm,
        rightMargin=22 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="A first-principles nanosheet chip, EUV scanner, and quartz-to-die line",
        author="Punya Malaiya Jain",
    )
    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)


def main() -> None:
    PAPER.mkdir(exist_ok=True)
    expansion = "\n\n".join(f"## {title}\n\n{body}" for title, body in expansion_sections())
    MD.write_text(MARKDOWN.replace("{EXPANSION}", expansion), encoding="utf-8")
    build_pdf()
    shutil.copyfile(PDF, ROOT / "site" / PDF.name)
    print(f"wrote {MD}")
    print(f"wrote {PDF}")


if __name__ == "__main__":
    main()
