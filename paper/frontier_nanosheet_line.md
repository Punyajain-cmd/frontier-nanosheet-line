# A first-principles nanosheet chip, EUV scanner, and quartz-to-die line

Punya Malaiya Jain
IIT Madras

## Abstract

This note designs one logic chip from electrostatics, then designs the printer and the factory that the computed dimensions require. The transistor is three silicon sheets, each 5 nm thick, with 0.90 nm electrical oxide and a 14 nm gate, operated at 0.70 V. The metal half-pitch is 11 nm. That pitch has no image on 193 nm immersion or on EUV at NA 0.33 with a conventional pupil. EUV at NA 0.55 prints it with contrast 0.78. The scanner needs 249 W at intermediate focus, a stage speed of 0.46 m/s, and a column at or below 11.3 Pa of air. The line starts at quartz and ends at a probed die, on 26 machines. Every number below is either computed in this project or named as an input.

## 1. What is being scored

Geometric scaling of the gate length is no longer the only useful score. The quantity that matters here is time: gate delay, bitline delay, wire delay, and the time to expose one field. The chip is thermally limited at the inverter clock that the delay itself allows. The SRAM minimum supply is limited by mismatch. The metal pitch is limited by the pupil.

A published multilayer scaling argument motivated the time scoreboard. Production claims in that document were not used as inputs.

## 2. Transistor

A wide nanosheet is treated as a symmetric double-gate MOSFET. The scale length comes from the first eigenvalue of the silicon and oxide stack. At 5 nm silicon and 0.90 nm electrical oxide the scale length is 9.50 nm, so L/lambda = 1.47. Sidewall wrap is omitted, which makes short-channel control slightly pessimistic. The perimeter used for current still includes the sidewalls.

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

Dose is 30 mJ/cm2. The field is 26 mm by 33 mm. The path has 11 multilayer reflections at 0.68 each, and no pellicle. Transmission is 0.0144. Wafer power during exposure is 1.07 W. Intermediate-focus power is 249 W. Photon rate is 1.69e19 per second. At a published 5 percent in-band conversion, the drive laser is 5.0 kW. That 5 percent is an input.

Air absorption is scaled from one published anchor: 30 percent of 13.5 nm light lost over 2 m at 10 mbar. Five metres of air then needs 11.3 Pa for 99 percent transmission. The STEP vessel has inner volume 0.885 m3. Ideal pump-down from atmosphere, with no outgassing, needs 13.4 L/s for 10 minutes or 4.5 L/s for 30 minutes.

Etendue accepted by the scanner is at most 3.3 mm2.sr. A 60 degree collector and that etendue fix the plasma radius at 0.67 mm. The collector is an ellipsoid: focus separation 500 mm, vertex standoff 120 mm, rim radius 130.3 mm. It reflects 0.68 of the in-band light, so it must reject 117 W. Water with a 5 K rise carries that heat at 0.34 L/min.

Scan speed is wafer power divided by slit length and dose: 0.46 m/s. One 33 mm field takes 72 ms.

The droplet, the nozzle, and the laser pulse are outside this optical design.

## 6. From quartz to the die

The wafer is 150 mm, which holds 10 fields. A 100 mm wafer holds only 2. Isolation is 25 nm of thermal oxide, grown at 1000 C for 65 min. The seed is bonded and the stack is grown: 5 nm silicon, 10 nm SiGe at 30 percent Ge. The gate dielectric is 0.4 nm chemical oxide plus hafnium oxide, 31 ALD cycles at 300 C, annealed at 550 C, landing at 0.90 nm electrical thickness. Threshold is a work function. Source and drain dopants are grown in. There is no well implant and no spike anneal.

Heat treatments do not share one furnace. The arc furnace runs near 2000 C, the Siemens rod at 1100 C, the melt at 1414 C, the oxide at 1000 C, the pre-epitaxy bake at 800 C, epitaxy at 550 C, SiGe release at 500 C, and copper at or below 400 C.

Raw silicon for a 7.91 kg crystal charge is 16.9 kg quartz and 6.8 kg carbon. The crystal body is 120 mm. The Siemens rod is 1.77 m at 50 mm and takes 103 h at the laboratory rate 3.4 um/min.

Fourteen masks run on the one NA 0.55 scanner. Machine 26 inspects the mask multilayer at 13.5 nm. Each machine has an editable STEP solid. Those solids are sized bodies, not shop drawings of every valve and fastener.

## 7. Limits

The electrostatics omit sidewall wrap. The imaging model is scalar. The 5 percent conversion is not derived. Overlay has a budget and no measured tool number. The air model is not a hydrogen column. The STEP files do not specify fasteners, seals, or control software. The droplet and the drive-laser pulse are not designed.

## References

1. Y. Taur, analytic solutions of charge and capacitance in symmetric and asymmetric double-gate MOSFETs, IEEE Transactions on Electron Devices, 2001.
2. M. Lundstrom and Z. Ren, essential physics of carrier transport in nanoscale MOSFETs.
3. V. Banine, EUV lithography: historical perspective and road ahead, 2014. Vacuum anchor: 30 percent loss over 2 m at 10 mbar.
4. B. E. Deal and A. S. Grove, general relationship for the thermal oxidation of silicon, 1965. Thin-oxide rates used here are the later correction, not the 1965 thick-oxide table.
5. M. J. M. Pelgrom, A. C. J. Duinmaijer, and A. P. G. Welbers, matching properties of MOS transistors, IEEE Journal of Solid-State Circuits, 1989.
6. A. F. Mayadas and M. Shatzkes, electrical-resistivity model for polycrystalline films, Physical Review B, 1970.
7. K. Fuchs, conduction electrons in thin metallic films, 1938; E. H. Sondheimer, mean free path in thin metallic films, 1952.
