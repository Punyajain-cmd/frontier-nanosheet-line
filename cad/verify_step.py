"""Reimport every STEP file and require a nonzero solid volume."""

from pathlib import Path

import FreeCAD
import Import

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / "output" / "cad"


def main():
    files = sorted(CAD.glob("*.step"))
    if len(files) != 27:
        raise SystemExit(f"expected 27 STEP files, found {len(files)}")
    for path in files:
        doc = FreeCAD.newDocument("check")
        Import.insert(str(path), doc.Name)
        solids = [obj for obj in doc.Objects if hasattr(obj, "Shape")]
        volume = sum(obj.Shape.Volume for obj in solids)
        print(f"{path.name}: {len(solids)} objects, volume {volume:.1f} mm^3")
        if not solids or volume <= 0:
            raise SystemExit(f"{path.name} imported empty")
        FreeCAD.closeDocument(doc.Name)
    print("all STEP files imported")


main()
