"""Write the closing project document and a zip of every project file.

    python -m frontier.project_pack
"""

from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
ZIP_PATH = ROOT / "output" / "Chips_project.zip"

REPORTS = [
    OUTPUT / "COMPLETE_REPORT.txt",
    OUTPUT / "machine_report.txt",
    OUTPUT / "CHIP_PROCESS.txt",
    OUTPUT / "MANUFACTURING.txt",
    OUTPUT / "FINISH.txt",
    OUTPUT / "design_report.txt",
    OUTPUT / "sram_euv_report.txt",
    OUTPUT / "SYSTEM.txt",
    OUTPUT / "PACKAGE.txt",
    OUTPUT / "FACTORY.txt",
    OUTPUT / "OPTICS.txt",
]


def project_files() -> list[Path]:
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if "__pycache__" in path.parts:
            continue
        if "tmp" in path.parts:
            continue
        if ".git" in path.parts:
            continue
        if path == ZIP_PATH:
            continue
        if path.name == "A Time Scaling Theory for Multi-Layer.pdf":
            continue
        files.append(path)
    return sorted(files)


def build_project_text(files: list[Path]) -> str:
    lines = [
        "Chips project, from the transistor to the die",
        "=============================================",
        "",
        "This document closes the work. The chip is a 3-sheet nanosheet at 0.70 V.",
        "The printer is one EUV scanner at NA 0.55. The line starts at quartz and",
        "ends at a probed die. 26 machines. Each machine has an editable STEP file.",
        "The same cells build a 6 mm compute die, and 5 packaging machines finish it.",
        "",
        "Closing numbers",
        "  gate length                 14 nm",
        "  sheet                       3 x 5 nm",
        "  electrical oxide            0.90 nm",
        "  logic threshold             270 mV",
        "  SRAM threshold              334 mV",
        "  fanout-of-4                 1.90 ps",
        "  metal half-pitch            11 nm, printed by NA 0.55, contrast 0.78",
        "  scanner                     259 W at intermediate focus, 0.46 m/s, 72 ms per field",
        "  column                      5 Pa hydrogen over 5 m, transmission 0.962",
        "  wafer                       150 mm, 10 fields",
        "  oxide                       25 nm, 1000 C, 65 min",
        "  hafnium oxide               31 cycles at 300 C, anneal 550 C, 0.90 nm electrical",
        "",
        "Expansion",
        "  compute die                 254 int8 TOPS at 4 GHz in 35.9 W",
        "  on-die SRAM                 209 MiB, 54 ps bank access",
        "  metal stack                 7 copper levels, 22 masks",
        "  package                     1600 bumps, junction 70 C on a water cold plate",
        "  mirror                      Mo/Si period 6.91 nm, ideal reflectivity 0.730",
        "  focus window                +/- 21.7 nm at NILS 1.5",
        "  STEP files                  34",
        "",
        "Closed in the wafer line",
        "  No pellicle. Mirrors alone need 249 W. Hydrogen at 5 Pa over 5 m transmits 0.962,",
        "  so intermediate focus is 259 W and the drive laser at 5 percent is 5.2 kW.",
        "  The collector is an ellipsoid: rim radius 130 mm, plasma radius 0.67 mm.",
        "  The collector absorbs about 122 W of in-band light and must reject that heat.",
        "  Empty-shell outgassing after 10 h needs 0.0004 L/s to hold 5 Pa.",
        "  Pump-down to 5 Pa needs 14.6 L/s for 10 minutes.",
        "  Distillation: relative volatility 2.44, 37 stages at reflux 1.24, 11100 mm shell.",
        "  Flood diameter 19.2 mm. Trichlorosilane fed at 25 percent Siemens yield: 152.5 kg.",
        "  Stack epitaxy: 30 min of silicon at 0.5 nm/min, SiGe under 4 min.",
        "  Source and drain: 21 nm long. NMOS width 22 nm. PMOS width 34.66 nm.",
        "  L/lambda is 1.47 at 14 nm. L/lambda = 1.50 at 14.25 nm, where DIBL is 24.7 mV/V.",
        "  Dipole photon noise leaves 7.55 nm of the 11 nm space. NA 0.55 with blur",
        "  is swept in FINISH.txt. Overlay has to fit in the space that remains.",
        "  Machine 26 is the actinic mask inspector.",
        "  The STEP models are the sized machine bodies. They are editable solids.",
        "  They are not shop drawings of every valve, fastener, and cable.",
        "  The droplet and the drive-laser pulse stay outside the optical design.",
        "  The 5 percent conversion stays an input.",
        "",
        "Files",
    ]
    for path in files:
        lines.append(f"  {path.relative_to(ROOT).as_posix()}")
    lines.append("")
    for report in REPORTS:
        lines.append("")
        lines.append("=" * 72)
        lines.append(report.name)
        lines.append("=" * 72)
        lines.append("")
        lines.append(report.read_text(encoding="utf-8").rstrip())
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> None:
    files = project_files()
    project = OUTPUT / "PROJECT.txt"
    project.write_text(build_project_text(files), encoding="utf-8")
    files = project_files()
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
    print(f"wrote {project}")
    print(f"wrote {ZIP_PATH}")
    print(f"{len(files)} files")


if __name__ == "__main__":
    main()
