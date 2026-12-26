import {
  Callout,
  Divider,
  Grid,
  H1,
  H2,
  H3,
  Stack,
  Stat,
  Table,
  Text,
} from "cursor/canvas";

export default function ChipProcess() {
  return (
    <Stack gap={24}>
      <Stack gap={8}>
        <H1>Making this chip</H1>
        <Text>
          A step stays only when a dimension we already computed requires it,
          or when a physical law those dimensions rely on requires it. The
          transistor is three silicon sheets, each 5 nm thick, under a gate
          14 nm long with 0.9 nm electrical oxide thickness. The wire is copper,
          12 by 24 nm, in a dielectric of relative permittivity 2.7, printed at
          11 nm half-pitch. Threshold is a work function, not a channel implant.
        </Text>
      </Stack>

      <Grid columns={4} gap={16}>
        <Stat value="42" label="Processes that stay" />
        <Stat value="26" label="Machines to build" />
        <Stat value="14" label="Masks on one scanner" />
        <Stat value="3" label="Copper levels" />
      </Grid>
      <Text size="small" tone="tertiary">
        Source: the nanosheet, wire, lithography, and scanner models in this
        project. Film identities that the electrical model does not compute
        are marked as process choices in the tables.
      </Text>

      <Callout tone="info" title="What the end product is">
        One die: logic inverters and the 6T SRAM cell, three suspended silicon
        sheets per device, contacts, three copper levels, and aluminum probe
        pads. The sacrificial SiGe is gone by the time the chip is finished.
      </Callout>

      <H2>Stepwise process</H2>
      <Text>
        Wafer first, then the crystal stack, then the gate, then the wires.
        Lithography always means coat, bake, expose on the NA 0.55 scanner,
        and develop. Region masks use that same scanner. A second optical
        tool is not added for coarse levels.
      </Text>

      <H3>Wafer</H3>
      <Table
        stickyHeader
        striped
        headers={["Step", "Process", "Why it stays", "Machine"]}
        rows={[
          [
            "1",
            "Pull a 150 mm crystal from the polysilicon made from quartz",
            "The 5 nm sheet has to be one crystal. Grain boundaries wreck the mobility the current model uses.",
            "Crystal puller",
          ],
          [
            "2",
            "Saw and lap the boule into wafers",
            "Epitaxy needs a flat single-crystal surface.",
            "Wire saw",
          ],
          [
            "3",
            "Grow 25 nm of thermal oxide on the handle",
            "This oxide is the isolation. At 0.7 V the field in 25 nm of oxide is far below oxide breakdown, so a doped well is unnecessary. Thickness is a process choice.",
            "Furnace",
          ],
          [
            "4",
            "Bond the seed wafer to the handle",
            "Puts the crystal seed on the isolating oxide.",
            "Bonder",
          ],
          [
            "5",
            "Grind the seed back",
            "Removes the bulk of the seed wafer.",
            "Grinder",
          ],
          [
            "6",
            "Polish the seed to a continuous crystal surface",
            "The channel thickness is the later epitaxy, not this polish. The seed only has to be crystal and thin enough that the ribbon etch can reach the oxide.",
            "Polisher",
          ],
        ]}
      />

      <H3>Channel</H3>
      <Table
        stickyHeader
        striped
        headers={["Step", "Process", "Why it stays", "Machine"]}
        rows={[
          [
            "7",
            "Clean and leave the silicon hydrogen-terminated",
            "A native oxide makes the epitaxy polycrystalline. The scale-length solution assumes crystal silicon.",
            "Wet bench",
          ],
          [
            "8",
            "Grow Si 5 nm, SiGe 10 nm, three times, silicon on top",
            "Sheet thickness is the 5 nm in the electrostatics. The 10 nm SiGe is the suspension gap the gate later fills. SiGe exists so it can be removed and the silicon left behind.",
            "Epitaxy reactor",
          ],
          [
            "9",
            "Deposit a hardmask",
            "Transfers the ribbon width through a stack 35 nm tall.",
            "Dielectric CVD",
          ],
          [
            "10",
            "Expose the ribbons. NMOS width 22 nm, PMOS wider by the inverter ratio 1.58, on the same mask",
            "Sheet width is the gated perimeter in the current.",
            "Resist track, EUV scanner",
          ],
          [
            "11",
            "Etch the stack and stop on the buried oxide. Strip the resist",
            "Defines the sheet width and separates neighboring devices. The oxide is the stop.",
            "Plasma etch, wet bench",
          ],
          [
            "12",
            "Fill between ribbons with oxide",
            "The next gate exposure needs a surface inside the focus budget.",
            "Dielectric CVD",
          ],
          [
            "13",
            "Polish flat",
            "Depth of focus at 13.5 nm and NA 0.55 is λ/NA² ≈ 45 nm. The surface has to be flatter than that.",
            "Polisher",
          ],
        ]}
      />

      <H3>Gate</H3>
      <Table
        stickyHeader
        striped
        headers={["Step", "Process", "Why it stays", "Machine"]}
        rows={[
          [
            "14",
            "Deposit sacrificial amorphous silicon, about 80 nm",
            "Holds the gate length until the real metal exists. Height is a polish margin over the 35 nm stack, a process choice.",
            "Dielectric CVD",
          ],
          [
            "15",
            "Expose the gate: a 14 nm line on a 45 nm contacted pitch",
            "Gate length is the 14 nm in the scale-length and DIBL results.",
            "Resist track, EUV scanner",
          ],
          [
            "16",
            "Etch the sacrificial gate and strip",
            "This etch is the gate length. A 1.7 nm edge, read as a length error, is about 10 mV/V of DIBL.",
            "Plasma etch",
          ],
          [
            "17",
            "Deposit 5 nm of dielectric with relative permittivity near 4 and etch it back off the horizontal surfaces",
            "This is the outer spacer. Its length is the 5 nm spacer in the capacitance model.",
            "ALD, plasma etch",
          ],
          [
            "18",
            "Recess the SiGe about 5 nm in from the spacer edge",
            "Opens the pocket the inner spacer will plug.",
            "Plasma etch",
          ],
          [
            "19",
            "Deposit the same dielectric and etch it back, leaving it only in those pockets",
            "Stops the source and drain epitaxy from filling the 10 nm gaps under the gate, and holds the sheets after the SiGe is removed. Only a self-limiting film coats a 10 nm cavity.",
            "ALD, plasma etch",
          ],
          [
            "20",
            "Open the NMOS regions",
            "NMOS and PMOS source and drain are different crystals.",
            "Resist track, EUV scanner",
          ],
          [
            "21",
            "Grow in-situ doped n-type silicon on the sheet ends",
            "Provides the 200 Ω·µm source-plus-drain resistance. Doping level is set to hit that resistance. It is an input, not a result.",
            "Epitaxy reactor",
          ],
          [
            "22",
            "Open the PMOS regions",
            "Same reason as the NMOS mask, opposite devices.",
            "Resist track, EUV scanner",
          ],
          [
            "23",
            "Grow in-situ doped p-type SiGe on the PMOS sheet ends",
            "Provides the 250 Ω·µm PMOS resistance. SiGe is the usual p-type source material. The PMOS mobility in the model is an input this material has to be consistent with.",
            "Epitaxy reactor",
          ],
          [
            "24",
            "Fill with oxide",
            "Supports the polish that uncovers the sacrificial gate.",
            "Dielectric CVD",
          ],
          [
            "25",
            "Polish until the sacrificial gate is exposed",
            "The real gate replaces it. The surface has to stay inside the focus budget.",
            "Polisher",
          ],
          [
            "26",
            "Remove the sacrificial silicon",
            "Opens the gate cavity down to the sheet stack.",
            "Plasma etch",
          ],
          [
            "27",
            "Remove the remaining SiGe",
            "Releases three suspended 5 nm sheets with 10 nm gaps. The sheets stay anchored by the inner spacers and the source and drain.",
            "Plasma etch",
          ],
          [
            "28",
            "Form 0.4 nm of chemical oxide, then 2.6 nm of hafnium oxide",
            "Electrical thickness: 0.4 + 2.6 × 3.9/20 = 0.91 nm, the 0.9 nm EOT. Hafnium oxide permittivity 20 is a process value for this arithmetic. A directional deposit would miss the underside of each sheet.",
            "Wet bench, ALD",
          ],
          [
            "29",
            "Anneal to densify the hafnium oxide",
            "Holds the electrical thickness. This is the last hot step. Copper and the low-k dielectric come later and stay cold.",
            "Furnace",
          ],
          [
            "30",
            "Deposit the NMOS work-function metal on the oxide",
            "Sets the low-drain threshold. Logic is fitted to 270 mV. The metal is the one whose work function sits near the silicon conduction band. Identity is a process choice that has to land on that voltage.",
            "ALD",
          ],
          [
            "31",
            "Mask the NMOS, etch that metal off the PMOS, deposit the PMOS work-function metal",
            "The metal touching the oxide sets the threshold. On the NMOS the PMOS metal sits on top of the NMOS metal and does not change the interface. One mask.",
            "Resist track, EUV scanner, plasma etch, ALD",
          ],
          [
            "32",
            "On SRAM devices only, add a dipole so the threshold is 334 mV",
            "The SRAM cell was fitted to 1 nA/µm, the logic device to 10 nA/µm. Same geometry, different work function.",
            "Resist track, EUV scanner, ALD",
          ],
          [
            "33",
            "Fill the gate with metal and polish it back",
            "The work-function films are too thin to carry the gate current. The fill makes the gate a conductor.",
            "Metal CVD, polisher",
          ],
        ]}
      />

      <H3>Contacts and copper</H3>
      <Table
        stickyHeader
        striped
        headers={["Step", "Process", "Why it stays", "Machine"]}
        rows={[
          [
            "34",
            "Deposit the contact dielectric",
            "Separates the gate from the contact metal.",
            "Dielectric CVD",
          ],
          [
            "35",
            "Expose and etch contact holes to the source, drain, and gate",
            "Pitch follows the 45 nm contacted gate pitch.",
            "Resist track, EUV scanner, plasma etch",
          ],
          [
            "36",
            "Line the hole with titanium and fill it with tungsten. Polish",
            "Copper in contact with silicon forms a silicide and eats the junction. Titanium is the barrier. The hole is too deep for a directional deposit to fill. No nickel silicide: it would consume the thin epitaxy the resistance depends on.",
            "ALD, metal CVD, polisher",
          ],
          [
            "37",
            "M1. Deposit low-k dielectric (relative permittivity 2.7). Expose the via, expose the trench, etch both, deposit a barrier near 0.5 nm, sputter a copper seed, plate, polish, cap",
            "The wire model treats the whole 12 by 24 nm as copper and the space around it as permittivity 2.7. A thick barrier would shrink that copper and raise the resistance we computed, so the barrier is a sub-nanometer film. The cap stops copper diffusing and sits inside the 12 nm vertical gap.",
            "Dielectric CVD, track, scanner, etch, ALD, sputter tool, plating cell, polisher",
          ],
          [
            "38",
            "M2. The same loop, wires orthogonal to M1",
            "A net has to be able to turn. One direction cannot finish the inverter or the SRAM wordline and bitline.",
            "Same as M1",
          ],
          [
            "39",
            "M3. The same loop",
            "Power and the 1 mm wire. That wire's Elmore delay is 29.5 ns in this cross-section. A fourth level is for a larger product than the circuits closed here.",
            "Same as M1",
          ],
          [
            "40",
            "Deposit aluminum",
            "The probe pad. Copper oxidizes. Aluminum is the surface a probe can land on.",
            "Sputter tool",
          ],
          [
            "41",
            "Expose and etch the pads",
            "Pads are large. They still use the one scanner, so no extra lithography machine is built.",
            "Resist track, EUV scanner, plasma etch",
          ],
          [
            "42",
            "Probe",
            "Confirms the current, the thresholds, and the SRAM margins against the model.",
            "Probe station",
          ],
        ]}
      />

      <H2>Finished stack, bottom to top</H2>
      <Text>
        These are the materials still in the die. Sacrificial films are in
        the consumables table.
      </Text>
      <Table
        striped
        headers={["Layer", "Material", "Dimension from the model", "Role"]}
        rows={[
          ["Handle", "Silicon", "Wafer thickness, mechanical", "Carries the die"],
          ["Isolation", "Thermal SiO2", "25 nm, a process choice", "Replaces wells"],
          ["Sheets", "Crystal silicon", "3 × 5 nm, width 22 nm NMOS", "The channel"],
          ["Anchors at the sheet ends", "Inner spacer, permittivity near 4", "5 nm", "Holds the sheets, blocks the gap"],
          ["Gate dielectric", "Chemical SiO2 + HfO2", "0.4 nm + 2.6 nm → 0.9 nm EOT", "The oxide in the scale length"],
          ["NMOS gate interface", "Low work-function metal", "Thin, set to 270 mV logic", "Threshold"],
          ["PMOS gate interface", "Higher work-function metal", "Thin, same |Vt| method", "Threshold"],
          ["SRAM dipole", "Dipole on the oxide, SRAM only", "Shifts 270 mV to 334 mV", "The tighter off-current"],
          ["Gate fill", "Tungsten", "Fills the cavity", "Conducts along the gate"],
          ["NMOS source and drain", "Phosphorus-doped silicon", "Resistance 200 Ω·µm", "The external resistance"],
          ["PMOS source and drain", "Boron-doped SiGe", "Resistance 250 Ω·µm", "The external resistance"],
          ["Contact", "Titanium liner, tungsten fill", "On the 45 nm pitch", "Reaches source, drain, and gate"],
          ["Around the copper", "SiCOH-class dielectric", "Permittivity 2.7, 12 nm gaps", "The wire capacitance"],
          ["Copper barrier and cap", "Sub-nm barrier, thin SiCN cap", "Inside the 12 nm copper cross-section and the 12 nm gap", "Stops copper diffusion"],
          ["Wires", "Copper", "12 × 24 nm, three levels", "The wire whose delay we computed"],
          ["Pads", "Aluminum", "Large enough to probe", "The terminal of the die"],
        ]}
      />

      <H2>Consumables, raw feedstock to waste</H2>
      <Table
        striped
        headers={["Material", "Where it is used", "Where it ends"]}
        rows={[
          ["Electronic-grade silicon", "Crystal pull, and the silane or dichlorosilane for epitaxy", "Handle, seed, sheets, NMOS source and drain"],
          ["Oxygen", "Thermal oxide and the chemical oxide", "Buried oxide and the interfacial oxide"],
          ["Germane", "Sacrificial SiGe and the PMOS source and drain", "PMOS source and drain. The gaps are emptied"],
          ["Phosphine, diborane", "In-situ doping of the two epis", "Inside the source and drain crystals"],
          ["Hydrogen chloride", "Selective removal of SiGe and epi chamber clean", "Exhaust"],
          ["Hafnium precursor and an oxidant", "The 2.6 nm hafnium oxide", "Gate dielectric"],
          ["Work-function metal precursors", "The two gate interfaces and the SRAM dipole", "The gate stack"],
          ["Tungsten precursor", "Gate fill and contacts", "Gates and contacts"],
          ["Titanium precursor", "Contact liner", "Contacts"],
          ["Organosilicon precursor", "Low-k dielectric of permittivity 2.7, plus oxide and nitride films", "Isolation, fill, and the dielectric around copper"],
          ["Copper target and copper plating bath", "Seed and the plated wire", "The three wire levels"],
          ["Aluminum target", "Pads", "Pads"],
          ["EUV photoresist and developer", "Every mask", "Stripped. Not in the die"],
          ["Molybdenum and silicon sputter targets", "Mask multilayer, period 6.75 nm", "On the mask, not on the wafer"],
          ["Mask absorber", "The pattern on the multilayer mirror", "On the mask"],
          ["Low-expansion mask substrate", "Holds the mirror so absorbed EUV does not move the pattern", "The mask"],
          ["Dilute hydrofluoric acid, oxidizing clean, deionized water", "The pre-epi clean and resist strips", "Waste"],
          ["Halogen etch gases", "Silicon, oxide, nitride, and metal etches, each gas matched to the film", "Exhaust"],
          ["Argon, nitrogen", "Sputter plasma and vent", "Exhaust"],
        ]}
      />
      <Text size="small" tone="tertiary">
        Feedstock starts at quartz and carbon. Four machines turn that into
        the polysilicon the crystal puller melts. The line is 26 machines.
      </Text>

      <H2>Machines to build</H2>
      <Text>
        Twenty-six machines. A vacuum pump is a part of each vacuum process
        tool. The scanner's light source is a module of
        the scanner, specified by the numbers we already have: 13.5 nm, 249 W
        delivered into at most 3.3 mm²·sr, column pressure low enough that 5 m
        of air still transmits 99 percent (11.3 Pa in the air model).
      </Text>
      <Table
        stickyHeader
        striped
        headers={["Machine", "Group", "What it has to do", "Comes from"]}
        rows={[
          ["Arc furnace", "Raw silicon", "Quartz and carbon to silicon, electrode zone near 2000 C", "The line starts at quartz"],
          ["Trichlorosilane reactor", "Raw silicon", "Silicon and hydrogen chloride at 300 C", "The purification feed"],
          ["Distillation column", "Raw silicon", "Separate the chlorosilanes", "Electronic-grade feed for the rods"],
          ["Siemens reactor", "Raw silicon", "Polysilicon rods at 1100 C", "The crystal-puller charge"],
          ["Crystal puller", "Wafer", "One 150 mm silicon crystal from a melt", "The sheet must be single crystal"],
          ["Wire saw", "Wafer", "Cut the boule into wafers", "Epitaxy needs a wafer"],
          ["Furnace", "Wafer and gate", "25 nm oxide, bond anneal, hafnium-oxide densify. No millisecond spike", "Isolation oxide and EOT stability"],
          ["Bonder", "Wafer", "Seed crystal onto the oxidized handle", "Oxide isolation"],
          ["Grinder", "Wafer", "Remove the seed wafer bulk", "Thin the seed"],
          ["Polisher", "Wafer and chip", "Seed surface, isolation, dummy-gate uncover, contacts, each copper level", "Focus budget of about 45 nm"],
          ["Wet bench", "Chip", "Pre-epi clean, strips", "Crystal epitaxy"],
          ["Epitaxy reactor", "Chip", "5 nm Si and 10 nm SiGe, then doped source and drain, selective to oxide and nitride", "Sheet thickness and series resistance"],
          ["Dielectric CVD", "Chip", "Hardmask, isolation oxide, low-k at permittivity 2.7, caps", "Wire capacitance and planar surfaces"],
          ["ALD", "Chip", "Spacer, hafnium oxide, both work-function metals, liners, the sub-nm copper barrier", "Films inside a 10 nm gap and a 12 nm trench"],
          ["Plasma etch", "Chip", "Silicon, SiGe, oxide, nitride, sacrificial gate, copper-level dielectric, aluminum. Chemistries change. Front-end chambers stay free of copper", "Every patterned film"],
          ["EUV scanner, NA 0.55", "Pattern", "13.5 nm, vacuum column, stage at 0.46 m/s, field time 72 ms. One tool for every mask, including pads", "11 nm half-pitch contrast of 0.78"],
          ["Resist track", "Pattern", "Coat, bake, develop, attached to the scanner", "Every exposure"],
          ["Metal CVD", "Chip", "Tungsten gate fill and contact fill", "High-aspect holes"],
          ["Sputter tool", "Chip and mask", "Copper seed, aluminum pads, and the Mo/Si mask multilayer at period 6.75 nm", "Plating needs a seed. The mask is a mirror"],
          ["Copper plating cell", "Chip", "Fill the three wire levels", "The copper cross-section"],
          ["Ellipsometer", "Measure", "Read the 0.9 nm electrical thickness and the 5 nm sheets", "Those thicknesses are the device"],
          ["CD-SEM", "Measure", "Measure the 14 nm gate and the 11 nm lines. Also inspect mask absorber defects", "The DIBL sensitivity to edge error"],
          ["Overlay tool", "Measure", "Placement inside the space left after photon noise and resist blur", "The edge-placement result"],
          ["E-beam mask writer", "Mask", "Write the absorber at 4×, so an 11 nm wafer line is 44 nm on the mask", "The scanner is a mask projector"],
          ["Probe station", "Test", "Land on the aluminum pads and read current, threshold, and SRAM margins", "Close the electrical model"],
          ["Actinic mask inspector", "Mask", "Look at the multilayer with 13.5 nm light", "The CD-SEM cannot see buried multilayer defects"],
        ]}
      />
      <Text size="small" tone="tertiary">
        The sputter tool is one machine with several targets. The furnace is
        one tube used for oxidation and for the densify anneal. The polisher
        is one machine used on the wafer and on every chip polish.
      </Text>

      <Divider />

      <H2>Build order</H2>
      <Table
        headers={["Order", "Machines", "Why this order"]}
        rows={[
          [
            "1",
            "Furnace, puller, saw, bonder, grinder, polisher",
            "Nothing else has a wafer to run on.",
          ],
          [
            "2",
            "Wet bench, epitaxy, dielectric CVD, ALD, plasma etch, metal CVD",
            "These grow and cut the films whose thicknesses are already numbers.",
          ],
          [
            "3",
            "Sputter tool, e-beam writer, scanner, resist track",
            "The mask multilayer period, the etendue, the vacuum pressure, and the stage speed are already computed.",
          ],
          [
            "4",
            "Plating cell, then ellipsometer, CD-SEM, overlay tool, probe",
            "Copper is last. Measurement checks the dimensions the models are sensitive to.",
          ],
        ]}
      />

      <H2>Removed</H2>
      <Table
        striped
        rowTone={[
          "warning",
          "warning",
          "warning",
          "warning",
          "warning",
          "warning",
          "warning",
          "warning",
          "warning",
          "info",
        ]}
        headers={["Removed", "What covers it instead"]}
        rows={[
          [
            "Ion implanter",
            "Threshold is the work function. Dopants are grown into the source and drain. Isolation is the buried oxide. Bonding and polishing make that oxide, so the implanter is not brought back to manufacture the wafer either.",
          ],
          [
            "193 nm immersion scanner",
            "Contrast at 11 nm half-pitch on that tool is zero.",
          ],
          [
            "Multiple patterning and extra hardmask passes used to split a pitch",
            "NA 0.55 prints the pitch in one exposure, contrast 0.78.",
          ],
          [
            "Millisecond spike anneal",
            "The source and drain dopants are incorporated during epitaxy. The one furnace anneal is for the hafnium oxide.",
          ],
          [
            "Nickel silicide",
            "It would consume the thin doped epitaxy. The contact is titanium on that epitaxy.",
          ],
          [
            "Pellicle",
            "A membrane in the beam, and it took 20 percent of the dose in the power budget. The minimum column has a clean mask and no pellicle.",
          ],
          [
            "Metal levels above M3",
            "The inverter, the SRAM cell, and the 1 mm wire close in three copper levels.",
          ],
          [
            "Well lithography and well doping",
            "The ribbon etch stops on oxide, so NMOS and PMOS do not share a semiconductor body.",
          ],
          [
            "A separate light-source machine designed around a droplet generator",
            "The scanner includes one source module fixed by wavelength, 249 W, and 3.3 mm²·sr. The collector geometry is in the source STEP file.",
          ],
        ]}
      />
    </Stack>
  );
}
