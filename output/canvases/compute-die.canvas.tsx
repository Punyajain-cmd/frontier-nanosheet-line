import { Grid, H1, H2, Stack, Stat, Table, Text } from "cursor/canvas";

export default function ComputeDie() {
  return (
    <Stack gap={24}>
      <Stack gap={8}>
        <H1>Compute die</H1>
        <Text>
          The same nanosheet cells build adders, multipliers, SRAM banks, and a
          6 mm matrix-multiply die. The 100 W/cm2 power budget sets how many
          multiply-accumulate cells the die can run.
        </Text>
      </Stack>
      <Grid columns={4} gap={16}>
        <Stat value="254 TOPS" label="int8 throughput at 4 GHz" />
        <Stat value="35.9 W" label="Die power" />
        <Stat value="209 MiB" label="On-die SRAM" />
        <Stat value="70 C" label="Junction temperature" />
      </Grid>
      <Text size="small" tone="tertiary">
        Source: output/SYSTEM.txt, PACKAGE.txt, FACTORY.txt, and OPTICS.txt.
      </Text>

      <H2>Standard cells</H2>
      <Table
        headers={["Cell", "Logical effort", "FO4 delay (ps)", "Area (um2)"]}
        rows={[
          ["INV", "1.00", "1.90", "0.0162"],
          ["NAND2", "1.28", "2.57", "0.0324"],
          ["NAND3", "1.58", "3.31", "0.0594"],
          ["NOR2", "1.47", "2.92", "0.0324"],
          ["NOR3", "1.97", "4.06", "0.0594"],
        ]}
      />

      <H2>Adders</H2>
      <Table
        headers={["Bits", "Ripple (ps)", "Kogge-Stone (ps)"]}
        rows={[
          ["8", "25.6", "14.4"],
          ["16", "44.6", "17.5"],
          ["32", "82.7", "21.3"],
          ["64", "158.8", "26.7"],
        ]}
      />

      <H2>Metal stack</H2>
      <Table
        headers={["Levels", "Pitch (nm)", "Resistance (ohm/um)", "1 mm with repeaters (ps)"]}
        rows={[
          ["M1 to M3", "24", "650.5", "571"],
          ["M4 and M5", "48", "69.5", "187"],
          ["M6 and M7", "192", "1.6", "28"],
        ]}
      />

      <H2>Package, factory, and mirror</H2>
      <Table
        headers={["Quantity", "Value"]}
        rows={[
          ["Flip-chip bumps", "1600 at 150 um pitch"],
          ["Junction to water", "1.12 K/W"],
          ["Masks", "22"],
          ["Dies per wafer", "200"],
          ["Slowest timed tool", "Siemens reactor, 1.2 wafers/h"],
          ["Mo/Si period", "6.91 nm"],
          ["Ideal mirror reflectivity", "0.730 at 40 pairs"],
          ["Focus window", "+/- 21.7 nm at NILS 1.5"],
        ]}
      />
    </Stack>
  );
}
