"""Write a faceted STEP assembly that a CAD system can open and edit.

Each named solid is its own body. Coordinates are millimetres.
The file is ISO-10303-21, schema AUTOMOTIVE_DESIGN, with FACETED_BREP solids.
"""

from __future__ import annotations

import math
from pathlib import Path


class StepAssembly:
    def __init__(self, name: str):
        self.name = name
        self._n = 0
        self._lines: list[str] = []
        self._solids: list[tuple[str, int]] = []

    def _id(self) -> int:
        self._n += 1
        return self._n

    def _emit(self, text: str) -> int:
        i = self._id()
        self._lines.append(f"#{i} = {text};")
        return i

    def _point(self, x: float, y: float, z: float) -> int:
        return self._emit(f"CARTESIAN_POINT('',({x:.4f},{y:.4f},{z:.4f}))")

    def _plane(self, loop: list[tuple[float, float, float]]) -> int:
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = loop[0], loop[1], loop[2]
        ux, uy, uz = x1 - x0, y1 - y0, z1 - z0
        vx, vy, vz = x2 - x0, y2 - y0, z2 - z0
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        norm = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        nx, ny, nz = nx / norm, ny / norm, nz / norm
        # A reference direction perpendicular to the normal.
        if abs(nz) < 0.9:
            rx, ry, rz = -ny, nx, 0.0
        else:
            rx, ry, rz = 1.0, 0.0, 0.0
        rnorm = math.sqrt(rx * rx + ry * ry + rz * rz) or 1.0
        origin = self._point(x0, y0, z0)
        axis = self._emit(f"DIRECTION('',({nx:.6f},{ny:.6f},{nz:.6f}))")
        ref = self._emit(f"DIRECTION('',({rx / rnorm:.6f},{ry / rnorm:.6f},{rz / rnorm:.6f}))")
        place = self._emit(f"AXIS2_PLACEMENT_3D('',#{origin},#{axis},#{ref})")
        return self._emit(f"PLANE('',#{place})")

    def _solid_from_faces(self, name: str, faces: list[list[tuple[float, float, float]]]) -> None:
        face_ids = []
        for loop in faces:
            pts = [self._point(*p) for p in loop]
            poly = self._emit("POLY_LOOP('',(" + ",".join(f"#{p}" for p in pts) + "))")
            bound = self._emit(f"FACE_OUTER_BOUND('',#{poly},.T.)")
            plane = self._plane(loop)
            face_ids.append(self._emit(f"FACE_SURFACE('',(#{bound}),#{plane},.T.)"))
        shell = self._emit("CLOSED_SHELL('',(" + ",".join(f"#{f}" for f in face_ids) + "))")
        brep = self._emit(f"FACETED_BREP('{name}',#{shell})")
        self._solids.append((name, brep))

    def box(self, name: str, origin: tuple[float, float, float], size: tuple[float, float, float]) -> None:
        x, y, z = origin
        dx, dy, dz = size
        p = [
            (x, y, z),
            (x + dx, y, z),
            (x + dx, y + dy, z),
            (x, y + dy, z),
            (x, y, z + dz),
            (x + dx, y, z + dz),
            (x + dx, y + dy, z + dz),
            (x, y + dy, z + dz),
        ]
        faces = [
            [p[0], p[1], p[2], p[3]],
            [p[4], p[7], p[6], p[5]],
            [p[0], p[4], p[5], p[1]],
            [p[1], p[5], p[6], p[2]],
            [p[2], p[6], p[7], p[3]],
            [p[3], p[7], p[4], p[0]],
        ]
        self._solid_from_faces(name, faces)

    def cylinder(
        self,
        name: str,
        origin: tuple[float, float, float],
        radius: float,
        height: float,
        axis: str = "z",
        segments: int = 28,
    ) -> None:
        """Solid cylinder. `origin` is the center of the base."""
        ox, oy, oz = origin
        ring_a = []
        ring_b = []
        for i in range(segments):
            ang = 2.0 * math.pi * i / segments
            c, s = math.cos(ang), math.sin(ang)
            if axis == "z":
                ring_a.append((ox + radius * c, oy + radius * s, oz))
                ring_b.append((ox + radius * c, oy + radius * s, oz + height))
            elif axis == "y":
                ring_a.append((ox + radius * c, oy, oz + radius * s))
                ring_b.append((ox + radius * c, oy + height, oz + radius * s))
            else:
                ring_a.append((ox, oy + radius * c, oz + radius * s))
                ring_b.append((ox + height, oy + radius * c, oz + radius * s))
        faces = [list(reversed(ring_a)), ring_b]
        for i in range(segments):
            j = (i + 1) % segments
            faces.append([ring_a[i], ring_a[j], ring_b[j], ring_b[i]])
        self._solid_from_faces(name, faces)

    def tube(
        self,
        name: str,
        origin: tuple[float, float, float],
        r_outer: float,
        r_inner: float,
        height: float,
        segments: int = 28,
    ) -> None:
        """Vertical tube, axis Z. Built as the outer cylinder; the bore is a second solid subtracted only visually by naming.

        A faceted STEP writer without a kernel cannot boolean-cut. The bore is
        exported as its own named cylinder so the CAD user can subtract it.
        """
        self.cylinder(name, origin, r_outer, height, "z", segments)
        self.cylinder(name + "_bore_to_subtract", origin, r_inner, height, "z", segments)

    def write(self, path: Path) -> None:
        # Geometric context.
        length = self._emit("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))")
        angle = self._emit("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))")
        solid_angle = self._emit("(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())")
        unc = self._emit(
            f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(0.01),#{length},'distance_accuracy_value','')"
        )
        context = self._emit(
            "(GEOMETRIC_REPRESENTATION_CONTEXT(3)"
            f"GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#{unc}))"
            f"GLOBAL_UNIT_ASSIGNED_CONTEXT((#{length},#{angle},#{solid_angle}))"
            "REPRESENTATION_CONTEXT('ID','3D'))"
        )
        axis = self._emit(
            "AXIS2_PLACEMENT_3D('',#"
            + str(self._point(0, 0, 0))
            + ",#"
            + str(self._emit("DIRECTION('',(0.,0.,1.))"))
            + ",#"
            + str(self._emit("DIRECTION('',(1.,0.,0.))"))
            + ")"
        )
        shape_ids = []
        for name, brep in self._solids:
            shape_ids.append(
                self._emit(
                    f"SHAPE_REPRESENTATION('{name}',(#{axis},#{brep}),#{context})"
                )
            )
        # One product per solid, collected under the assembly name.
        app = self._emit("APPLICATION_CONTEXT('automotive design')")
        self._emit(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,#{app})")
        prod_ctx = self._emit(f"PRODUCT_CONTEXT('',#{app},'mechanical')")
        def_ctx = self._emit(f"PRODUCT_DEFINITION_CONTEXT('part definition',#{app},'design')")
        products = []
        for (name, _brep), shape in zip(self._solids, shape_ids):
            product = self._emit(f"PRODUCT('{name}','{name}','',(#{prod_ctx}))")
            formation = self._emit(f"PRODUCT_DEFINITION_FORMATION('', '', #{product})")
            definition = self._emit(f"PRODUCT_DEFINITION('design','',#{formation},#{def_ctx})")
            pds = self._emit(f"PRODUCT_DEFINITION_SHAPE('','',#{definition})")
            self._emit(f"SHAPE_DEFINITION_REPRESENTATION(#{pds},#{shape})")
            products.append(definition)
        assembly = self._emit(f"PRODUCT('{self.name}','{self.name}','',(#{prod_ctx}))")
        formation = self._emit(f"PRODUCT_DEFINITION_FORMATION('','',#{assembly})")
        asm_def = self._emit(f"PRODUCT_DEFINITION('design','',#{formation},#{def_ctx})")
        for definition in products:
            self._emit(
                f"NEXT_ASSEMBLY_USAGE_OCCURRENCE('{self.name}','','',#{asm_def},#{definition},$)"
            )

        path.parent.mkdir(parents=True, exist_ok=True)
        header = "\n".join(
            [
                "ISO-10303-21;",
                "HEADER;",
                "FILE_DESCRIPTION(('faceted machine model'),'2;1');",
                f"FILE_NAME('{path.name}','2026-12-19T00:00:00',(''),(''),'','','');",
                "FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));",
                "ENDSEC;",
                "DATA;",
            ]
        )
        path.write_text(header + "\n" + "\n".join(self._lines) + "\nENDSEC;\nEND-ISO-10303-21;\n", encoding="utf-8")
