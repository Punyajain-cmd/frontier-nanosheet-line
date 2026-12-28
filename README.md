# Nanosheet chip, EUV scanner, and quartz-to-die line

First-principles design of a 3-sheet nanosheet chip, the EUV scanner that prints its 11 nm metal, the 26-machine line from quartz to a probed die, and a packaged compute die built from those cells.

The paper is `paper/frontier_nanosheet_line.pdf`. The project site is `site/index.html`. Closing numbers are in `output/PROJECT.txt`.

## Reproduce

```
set OPENBLAS_NUM_THREADS=1
set MPLBACKEND=Agg
python -m frontier.test_physics
python -m frontier.test_expand
python -m frontier.design
python -m frontier.advance
python -m frontier.close
python -m frontier.machine_report
python -m frontier.manufacture
python -m frontier.finish
python -m frontier.expand
python -m frontier.site_page
python paper/build_paper.py
python -m frontier.project_pack
```

STEP files are rebuilt with FreeCAD:

```
"C:\Program Files\FreeCAD 1.0\bin\freecadcmd.exe" cad\freecad_build.py
"C:\Program Files\FreeCAD 1.0\bin\freecadcmd.exe" cad\verify_step.py
```

## What is computed

Electrostatics, virtual-source current, SRAM margins, scalar imaging, photon shot noise, scanner power, the hydrogen column, vacuum and outgassing, etendue, collector geometry, chlorosilane distillation, heat treatments, and machine sizes.

The expansion adds a standard-cell library, adders and multipliers, SRAM banks, a seven-level metal stack with repeaters, a clock tree, a power grid, a 6 mm compute die, flip-chip packaging and cooling, factory throughput and yield, and a Mo/Si multilayer mirror.

The 5 percent in-band conversion is an input. The hydrogen attenuation, 0.0078 /m at 5 Pa, is an input. Distillation is 37 stages in an 11100 mm shell, with a 19.2 mm flood diameter. Stack silicon takes 30 min. The droplet and the drive-laser pulse are outside the optical design.
