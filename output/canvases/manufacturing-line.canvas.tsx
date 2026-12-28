import {
  Callout,
  Grid,
  H1,
  H2,
  Stack,
  Stat,
  Table,
  Text,
} from "cursor/canvas";

export default function ManufacturingLine() {
  return (
    <Stack gap={24}>
      <Stack gap={8}>
        <H1>Manufacturing line</H1>
        <Text>
          Quartz to the finished die. Heat treatments are set by the film
          each step has to leave behind. Machine sizes follow the 150 mm
          wafer, which holds 10 exposure fields. A 100 mm wafer holds only 2.
        </Text>
      </Stack>

      <Grid columns={4} gap={16}>
        <Stat value="31" label="Machines, 26 wafer and 5 packaging" />
        <Stat value="150 mm" label="Wafer diameter" />
        <Stat value="1000 C" label="Oxide and bond anneal" />
        <Stat value="400 C" label="Ceiling after copper" />
      </Grid>
      <Text size="small" tone="tertiary">
        Source: frontier.manufacture and the STEP files in output/cad.
        Rate constants that this project does not derive are named in that
        report.
      </Text>

      <Callout tone="info" title="Why the heats cannot share one furnace">
        The arc furnace runs near 2000 C, the crystal melt at 1414 C, the
        Siemens rod at 1100 C, the oxide and the bond at 1000 C, the
        pre-epitaxy bake at 800 C, the stack at 550 C, and the copper at or
        below 400 C. The atmosphere and the pressure change with the
        temperature, so each of those heats is its own machine.
      </Callout>

      <H2>Heat schedule</H2>
      <Table
        stickyHeader
        striped
        headers={["Step", "Temperature", "Time", "What sets it"]}
        rows={[
          ["Carbothermic reduction", "2000 C", "Until the charge is reduced", "Silicon forms above about 1811 C"],
          ["Trichlorosilane synthesis", "300 C", "Continuous", "Si + 3 HCl to SiHCl3"],
          ["Siemens deposition", "1100 C rod, 400 C wall", "103 h at 3.4 um/min", "Above 1150 C the rod grows dendrites"],
          ["Crystal pull", "1414 C", "120 min for a 120 mm body", "Silicon melting point. Quartz needs a graphite holder"],
          ["Buried oxide, 25 nm", "1000 C", "65 min", "1 C moves the oxide by 0.26 nm"],
          ["Bond anneal", "1000 C", "2 h, nitrogen", "Grind strength on Si(100) needs about 1000 C"],
          ["Hydrogen bake", "800 C", "2 min, 1 to 10 Torr", "Native oxide leaves the seed. Only before the SiGe exists"],
          ["Silicon epitaxy", "550 C", "30 min at 0.5 nm/min", "Three 5 nm sheets, silane"],
          ["SiGe epitaxy", "500 C", "Under 4 min", "Two 10 nm gaps. Published rate is above 5 nm/min"],
          ["SiGe release", "500 C", "Stop when the gap is clear", "HCl selectivity about 55 to 1. Silicon loss 0.20 nm"],
          ["Hafnium oxide ALD", "300 C", "31 cycles", "0.088 nm per cycle, then a 6 percent anneal shrink"],
          ["Hafnium oxide anneal", "550 C", "60 s, nitrogen", "Above 600 C the interfacial oxide grows past 0.9 nm"],
          ["Low-k cure and later heats", "400 C", "Each dielectric level", "Copper and SiCOH stay at or below 400 C"],
        ]}
      />

      <H2>Oxidation time for 25 nm of dry oxide</H2>
      <Table
        headers={["Temperature", "Time"]}
        columnAlign={["left", "right"]}
        rows={[
          ["900 C", "415 min"],
          ["950 C", "148 min"],
          ["1000 C", "65 min"],
          ["1050 C", "35 min"],
        ]}
      />
      <Text size="small" tone="tertiary">
        Thin-oxide Deal-Grove constants. The 1965 thick-oxide table
        under-predicts films thinner than about 30 nm.
      </Text>

      <H2>Lot sized from the wafer</H2>
      <Table
        headers={["Quantity", "Value"]}
        rows={[
          ["Crystal body for 25 wafers", "120 mm, 4.94 kg"],
          ["Crucible", "450 mm diameter"],
          ["Polysilicon charge", "7.91 kg"],
          ["Quartz and carbon", "16.9 kg and 6.8 kg"],
          ["Reduction enthalpy, and furnace electricity", "54 kWh, and 95 kWh at 12 kWh/kg"],
          ["Puller heater", "44 kW, twice the melt-surface radiation"],
          ["Siemens rod", "1.77 m at 50 mm, 37 kW radiated when finished"],
          ["Oxide polish", "96 nm/min at 20 kPa and 0.8 m/s"],
          ["Gate dielectric", "0.4 nm oxide + 31 hafnium cycles, 0.90 nm electrical"],
        ]}
      />

      <H2>STEP files</H2>
      <Text>
        Thirty-four STEP files in output/cad: thirty-one machines, the
        collector assembly, the chip package, and the cold plate. Each named body is a separate solid. Tubes are
        hollow. The collector is an ellipsoid with a cooling jacket.
        Intermediate focus is 259 W after the hydrogen column, 13.5 nm, at most 3.3 mm squared steradian.
      </Text>
      <Table
        striped
        headers={["File", "Machine"]}
        rows={[
          ["arc_furnace.step", "Quartz and carbon to metallurgical silicon"],
          ["tcs_reactor.step", "Trichlorosilane synthesis at 300 C"],
          ["distillation_column.step", "Purify the chlorosilanes, 37 stages, 11100 mm shell, 19.2 mm flood diameter"],
          ["siemens_reactor.step", "Polysilicon rods at 1100 C"],
          ["crystal_puller.step", "150 mm crystal, 450 mm crucible"],
          ["wire_saw.step", "Wafers from the boule"],
          ["oxidation_furnace.step", "25 nm oxide, bond anneal, 550 C gate anneal"],
          ["wafer_bonder.step", "Seed onto the oxidized handle"],
          ["wafer_grinder.step", "Remove the seed bulk"],
          ["cmp_polisher.step", "Bond surface under 1 nm RMS, later flatness"],
          ["wet_bench.step", "Clean, dilute HF, rinse"],
          ["epitaxy_reactor.step", "550 C silicon, 500 C SiGe, 21 nm source and drain, load lock"],
          ["dielectric_cvd.step", "Hardmask, oxide, low-k"],
          ["ald_reactor.step", "Spacer, hafnium oxide, work-function metals"],
          ["plasma_etch.step", "Patterned films"],
          ["euv_scanner.step", "NA 0.55, 5 m path folded in the vessel"],
          ["resist_track.step", "Coat, bake, develop"],
          ["tungsten_cvd.step", "Gate fill and contacts"],
          ["sputter_tool.step", "Copper seed, aluminum, mask multilayer"],
          ["copper_plating_cell.step", "Three wire levels"],
          ["ellipsometer.step", "Film thickness"],
          ["cd_sem.step", "Gate length and metal width"],
          ["overlay_tool.step", "3-sigma overlay inside 6.96 nm at 3 nm resist blur"],
          ["ebeam_mask_writer.step", "Mask absorber at 4x"],
          ["probe_station.step", "Electrical test on the pads"],
          ["source_collector.step", "Ellipsoid collector, cooling jacket, plasma focus, intermediate focus"],
          ["actinic_mask_inspector.step", "13.5 nm inspection of the mask multilayer"],
          ["dicing_saw.step", "Cut the wafer into 6 mm dies"],
          ["flip_chip_bonder.step", "Place the die on its substrate"],
          ["reflow_oven.step", "Solder reflow at 245 C"],
          ["underfill_dispenser.step", "Fill the gap under the die"],
          ["final_tester.step", "Test the packaged part"],
          ["chip_package.step", "Die, substrate, and copper lid"],
          ["cold_plate.step", "Twelve 0.5 mm water channels"],
        ]}
      />
    </Stack>
  );
}
