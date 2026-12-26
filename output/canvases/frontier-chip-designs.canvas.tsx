import {
  BarChart,
  Callout,
  Card,
  CardBody,
  CardHeader,
  CollapsibleSection,
  Divider,
  Grid,
  H1,
  H2,
  H3,
  Pill,
  Row,
  Select,
  Stack,
  Stat,
  Table,
  Text,
  useCanvasState,
  useHostTheme,
} from "cursor/canvas";

type ChipId =
  | "rubin"
  | "blackwell"
  | "mi455x"
  | "tpu7x"
  | "tpu8"
  | "apple"
  | "intel18a"
  | "huawei"
  | "sram"
  | "asics";

const CHIP_OPTIONS = [
  { value: "rubin", label: "NVIDIA Rubin GPU + Vera CPU" },
  { value: "blackwell", label: "NVIDIA Blackwell / Blackwell Ultra" },
  { value: "mi455x", label: "AMD Instinct MI455X / CDNA 5" },
  { value: "tpu7x", label: "Google TPU7x Ironwood" },
  { value: "tpu8", label: "Google TPU 8t / 8i" },
  { value: "apple", label: "Apple M5 family and A20 Pro" },
  { value: "intel18a", label: "Intel 18A: Panther Lake and Clearwater Forest" },
  { value: "huawei", label: "Huawei Ascend 950 and Kirin LogicFolding" },
  { value: "sram", label: "SRAM machines: Cerebras and Groq 3 LPX" },
  { value: "asics", label: "Cloud ASICs: Trainium3, Maia 200, Tesla AI5" },
];

function Caption({ children }: { children: string }) {
  return (
    <Text size="small" tone="tertiary">
      {children}
    </Text>
  );
}

function ChipDeepDive({ id }: { id: ChipId }) {
  const theme = useHostTheme();
  const body = {
    rubin: (
      <Stack gap={12}>
        <Text>
          Rubin is the current NVIDIA execution engine. Official product pages
          list 336 billion transistors, two compute dies, 224 SMs, fifth-generation
          Tensor Cores, and a third-generation Transformer Engine. The package is
          still two near-reticle compute dies joined by NV-HBI, now with dedicated
          I/O dies and eight 12-high HBM4 stacks on CoWoS-L. Compute silicon is
          widely reported as TSMC N3P, not N2.
        </Text>
        <Table
          headers={["Block", "Shipping figure", "Design meaning"]}
          rows={[
            ["NVFP4 inference", "50 PFLOPS sparse / 25 dense", "Low-precision Tensor Core path"],
            ["NVFP4 training", "35 PFLOPS dense", "Training number, not sparse"],
            ["FP8 / FP6", "17.5 PFLOPS dense", "Still the workhorse training format"],
            ["FP16 / BF16", "4 PFLOPS dense", "Attention and residual precision"],
            ["FP32 vector", "130 TFLOPS", "Control, softmax tails, HPC"],
            ["FP64 vector", "33 TFLOPS", "Below Blackwell; matrix FP64 is emulated"],
            ["HBM4", "288 GB, 19.2 TB/s", "Product page; launch target was 22 TB/s"],
            ["NVLink 6", "3 TB/s bi-dir per GPU", "Product page; earlier blog said 3.6"],
            ["NVLink-C2C", "1.8 TB/s to Vera", "Coherent CPU-GPU address space"],
            ["PCIe", "Gen6, 256 GB/s bi-dir", "Host and NIC attachment"],
          ]}
        />
        <H3>Floorplan logic</H3>
        <Text>
          Each compute reticle holds four GPCs, local L2, HBM PHYs, and the
          NVLink interface. Published GPC maps are uneven: some clusters have 30
          SMs and others 26, totaling 224. Softmax is no longer a software tax:
          SFU EX2 throughput is 64 ops/clk/SM for FP16, double Blackwell. The
          Transformer Engine adds hardware adaptive compression for NVFP4.
        </Text>
        <H3>Vera CPU, the other half of the superchip</H3>
        <Text>
          Vera is 88 custom Olympus Arm v9.2 cores on one monolithic die, 176
          Spatial Multithreading threads, 2 MB L2 per core, 164 MB L3, up to 1.5
          TB LPDDR5X at 1.2 TB/s. Spatial Multithreading partitions resources
          rather than time-slicing them. The second-generation Scalable Coherency
          Fabric is claimed to hold more than 90% of peak DRAM bandwidth under
          load. A Vera Rubin superchip is one Vera plus two Rubin GPUs.
        </Text>
        <H3>Rack as the chip</H3>
        <Text>
          Vera Rubin NVL72 is 72 Rubin GPUs and 36 Vera CPUs. Official rack
          numbers: 3,600 PFLOPS NVFP4 inference sparse, 2,520 PFLOPS NVFP4
          training dense, 20.7 TB HBM4 at 1,400 TB/s, 216 TB/s NVLink, 54 TB
          LPDDR5X, 45 °C inlet. Scale-out is two ConnectX-9 800G NICs per GPU.
          BlueField-4 offloads infrastructure. Spectrum-6 uses co-packaged
          optics. NVIDIA now ships LPX beside this rack: 256 Groq 3 LPUs for
          decode, with Rubin doing prefill and attention.
        </Text>
        <Caption>
          Sources: NVIDIA Vera Rubin NVL72 product page; NVIDIA technical blog,
          5 Jan 2026, updated 16 Mar 2026. Bandwidth figures follow the current
          product page where they differ from the January blog.
        </Caption>
      </Stack>
    ),
    blackwell: (
      <Stack gap={12}>
        <Text>
          Blackwell is the still-shipping baseline. The GPU is 208 billion
          transistors on TSMC 4NP, two reticle-limited dies, 10 TB/s NV-HBI, and
          a unified software GPU. B200 carries 180 GB HBM3e at 8 TB/s. Blackwell
          Ultra B300 / GB300 keeps the same HBM bandwidth and raises capacity to
          288 GB, with 1.5x more AI FLOPS and 2x attention acceleration.
        </Text>
        <Table
          headers={["SKU", "HBM", "FP4 dense", "Scale-up", "Package role"]}
          rows={[
            ["B200", "180 GB HBM3e, 8 TB/s", "9 PFLOPS", "NVLink 5, 1.8 TB/s", "HGX drop-in"],
            ["B300", "288 GB HBM3e, 8 TB/s", "13.5 PFLOPS", "NVLink 5, 1.8 TB/s", "Inference-weighted Ultra"],
            ["GB200 NVL72", "186 GB/GPU, 13.4 TB/rack", "10 PFLOPS/GPU", "130 TB/s rack", "36 Grace + 72 GPU"],
            ["GB300 NVL72", "288 GB/GPU, 20 TB/rack", "15 PFLOPS/GPU", "130 TB/s rack", "Ultra rack"],
          ]}
        />
        <Text>
          The architectural bets that later designs keep: reticle-limit dual-die
          compute, HBM on the package edge, NVLink as a memory fabric, FP4 with
          micro-tensor scaling, confidential computing with TEE-I/O, a RAS
          engine, and a decompression engine for analytics. GB200 NVL72 is 36
          Grace CPUs and 72 GPUs, liquid-cooled, acting as one NVLink domain.
          NVIDIA quotes 1,440 PFLOPS NVFP4 sparse for the rack.
        </Text>
        <Caption>
          Sources: NVIDIA Blackwell architecture page; GB200 NVL72 specs;
          Blackwell architecture technical brief including GB300.
        </Caption>
      </Stack>
    ),
    mi455x: (
      <Stack gap={12}>
        <Text>
          CDNA 5 is AMD’s first 2 nm compute architecture. MI455X is the Helios
          rack GPU: up to 320 billion transistors, 8 compute chiplets, 256 Work
          Group Processors, two I/O dies, and two fabric-and-cache dies. Memory
          is 12 HBM4 stacks, 432 GB, 23.3 TB/s. Infinity Cache is listed as N/A
          on CDNA 5; the replacement is 192 MB global L2 on the fabric dies and
          a 192-channel HBM4 interface.
        </Text>
        <Table
          headers={["Die class", "Count", "Job"]}
          rows={[
            ["XCD, CDNA 5, 2 nm", "8", "Compute; 3D hybrid-bonded stack"],
            ["Fabric and cache die", "2", "192-channel HBM4, 192 MB L2"],
            ["I/O die, 3 nm FinFET", "2", "PCIe 6, NICs, UALoE, Infinity Fabric"],
            ["HBM4 stack", "12", "36 GB class stacks, 23.3 TB/s total"],
          ]}
        />
        <H3>Microarchitecture changes that matter</H3>
        <Text>
          Wave32 replaces wider waves to cut synchronization waste. Matrix cores
          take MXFP8, MXFP6, and MXFP4 with block-scale 16/32 and fractional
          scaling. A Tensor Data Mover writes global memory into LDS without
          register staging. L2 multicast lets one fetch serve several WGPs.
          Split-named barriers and WGP clustering are there for matrix
          cooperation across processors. AMD quotes up to 4x matrix throughput
          versus MI355X on the new low-precision path.
        </Text>
        <H3>Helios rack</H3>
        <Text>
          Helios is 72 MI455X GPUs. Each GPU EAM has 36 UALoE links at 3.6 TB/s
          bidirectional, matching Rubin’s announced NVLink 6 number. The rack
          fabric is quoted at 260 TB/s. Scale-out uses three Pensando Vulcano
          800G NICs per GPU. AMD says Helios entered production in July 2026 as
          a reference design for OEMs. MI430X, aimed at HPC and FP64, is planned
          for 2027 and may enable a different CDNA 5 subset.
        </Text>
        <Caption>
          Sources: AMD CDNA architecture page; AMD Helios public briefings as
          summarized in 2026 GPU field notes. FP4 40 PFLOPS dense is from AMD
          comparison material cited in those notes.
        </Caption>
      </Stack>
    ),
    tpu7x: (
      <Stack gap={12}>
        <Text>
          Ironwood is Google’s seventh-generation TPU and the first TPU built as
          two chiplets rather than one MegaCore. Each chip has two TensorCores,
          four SparseCores, 192 GiB HBM, and 7.38 TB/s HBM bandwidth. Peak
          compute is 2,307 TFLOPS BF16 and 4,614 TFLOPS FP8. A pod is 9,216
          chips and 1.77 PB of directly addressable shared HBM.
        </Text>
        <H3>TensorCore datapath</H3>
        <Text>
          The MXU is a weight-stationary systolic array. Weights sit in the
          cells. Activations stream in from the left, skewed by one cycle per
          row. Partial sums fall downward. No cell reads memory during the
          multiply, so one weight load is reused across a whole activation tile.
          VMEM is the SRAM scratchpad between HBM and the MXU. SparseCores
          handle embedding gathers and some collectives off the TensorCore.
        </Text>
        <H3>Chiplet and fabric</H3>
        <Text>
          Each chiplet owns one TensorCore, two SparseCores, and 96 GiB HBM.
          The die-to-die link is six times a 1D ICI link. Frameworks expose two
          devices per chip. Six ICI links give 200 GB/s bidirectional each, 1.2
          TB/s total. Cubes of 4x4x4 are wrapped by optical circuit switches
          into a 3D torus. Slice shapes must be multiples of 4 on each axis
          once they span cubes. Host attachment is four chips per VM, 224 vCPUs,
          960 GB RAM.
        </Text>
        <Caption>
          Sources: Google Cloud TPU7x documentation, updated 11 Dec 2026;
          Jouppi and Lakshmanamurthy, Hot Chips 2025 Ironwood talk.
        </Caption>
      </Stack>
    ),
    tpu8: (
      <Stack gap={12}>
        <Text>
          Eighth-generation TPUs split the product. TPU 8t is the pretraining
          machine. TPU 8i is the sampling and serving machine. Both add native
          FP4 and Arm Axion CPU headers. Google quotes up to 2x performance per
          watt versus Ironwood.
        </Text>
        <Table
          headers={["Feature", "TPU 8t", "TPU 8i"]}
          rows={[
            ["Primary job", "Pretraining, embeddings", "Sampling, serving, reasoning"],
            ["Peak FP4", "12.6 PFLOPS", "10.1 PFLOPS"],
            ["HBM capacity", "216 GB", "288 GB"],
            ["HBM bandwidth", "6,528 GB/s", "8,601 GB/s"],
            ["On-chip SRAM", "128 MB", "384 MB"],
            ["Special engine", "SparseCore, LLM decoder", "Collectives Acceleration Engine"],
            ["Scale-up topology", "3D torus, 9,600-chip superpod", "Boardfly, up to 1,152 chips"],
            ["Network diameter, 1,024 chips", "16 hops on an 8x8x16 torus", "7 hops"],
          ]}
        />
        <Text>
          TPU 8t doubles ICI bandwidth and raises DCN bandwidth up to 4x through
          the Virgo fabric. TPUDirect RDMA and TPUDirect Storage bypass the host
          for HBM-to-NIC and HBM-to-storage copies. TPU 8i triples on-chip SRAM
          so a larger KV cache can sit on silicon. CAE replaces Ironwood’s four
          SparseCores and is claimed to cut on-chip collective latency 5x.
          Boardfly builds fully connected 4-chip boards, then 8-board copper
          groups, then 36 groups through optical circuit switches.
        </Text>
        <Caption>
          Source: Google Cloud blog, TPU 8t and TPU 8i technical deep dive, 22
          Apr 2026.
        </Caption>
      </Stack>
    ),
    apple: (
      <Stack gap={12}>
        <Text>
          Apple’s 2026 frontier is a client SoC family, not an HBM accelerator.
          The design goal is on-device AI under a battery and thermal envelope.
          Unified memory is the product. M5 is third-generation 3 nm. M5 Pro and
          M5 Max introduce Fusion Architecture: two 3 nm dies bonded into one
          SoC with CPU, GPU, media, memory controller, Neural Engine, and
          Thunderbolt 5.
        </Text>
        <Table
          headers={["Chip", "CPU", "GPU", "Memory", "Notes"]}
          rows={[
            ["M5", "Up to 4P + 6E", "10 cores, Neural Accelerator each", "153 GB/s", "4x M4 GPU AI compute"],
            ["M5 Pro", "6 super + 12 P", "Up to 20 GPU cores", "64 GB, 307 GB/s", "Fusion, two dies"],
            ["M5 Max", "6 super + 12 P", "Up to 40 GPU cores", "128 GB, 614 GB/s", "Same CPU, double GPU"],
            ["A20 Pro", "2P + 4E", "More GPU and NPU area", "96-bit LPDDR5X, side-by-side", "First Apple N2 SoC, ~98 mm²"],
          ]}
        />
        <Text>
          M5 puts a Neural Accelerator in every GPU core and keeps a 16-core
          Neural Engine. Super cores, renamed from M5 performance cores, raise
          front-end bandwidth, change the cache hierarchy, and improve branch
          prediction. M5 Pro and Max drop the old efficiency-core split for 12
          new multithreaded performance cores. TechInsights reports A20 Pro on
          TSMC N2 GAA, die about 8.0 x 12.3 mm, similar area to A19 Pro, with
          the density spent on GPU and neural blocks. Package-on-package DRAM is
          replaced by a wafer-level multi-chip module with memory beside the
          SoC.
        </Text>
        <Caption>
          Sources: Apple newsroom, 15 Oct 2025 and 3 Mar 2026; TechInsights A20
          Pro analysis, 22 Sep 2026.
        </Caption>
      </Stack>
    ),
    intel18a: (
      <Stack gap={12}>
        <Text>
          Intel 18A is the first US 2 nm-class node in volume products. It
          combines RibbonFET gate-all-around transistors with PowerVia backside
          power. Intel claims up to 15% better performance per watt and 30%
          higher chip density versus Intel 3. Panther Lake is the first client
          SoC on 18A. Clearwater Forest is the first 18A Xeon.
        </Text>
        <H3>Panther Lake, Core Ultra Series 3</H3>
        <Text>
          Scalable chiplet client SoC. Up to 16 P-cores and E-cores: Cougar Cove
          P-cores, Darkmont E-cores, plus low-power cores. Arc GPU with up to 12
          Xe cores. Platform AI up to 180 TOPS. Intel positions it as Lunar
          Lake efficiency with Arrow Lake-class performance. High-volume ramp
          started late 2025, broad availability January 2026.
        </Text>
        <H3>Clearwater Forest, Xeon 6+</H3>
        <Text>
          Three process generations in one package: 12 CPU chiplets on 18A, three
          base chiplets on Intel 3 for fabric, LLC, memory controllers and I/O,
          and two I/O chiplets on Intel 7. Foveros Direct 3D stacks the compute
          tiles. Shipping flagship is up to 288 Darkmont E-cores and 576 MB L3,
          12-channel DDR5-8000. Hyper-threading is dropped. The Hot Chips 2025
          projection of 576 cores was a two-socket figure.
        </Text>
        <H3>18A physical numbers</H3>
        <Text>
          Intel’s June 2026 VLSI update lists 180 nm and 160 nm cell heights and
          a 50 nm contacted poly pitch. ISSCC 2025 SRAM: 0.021 µm² high-density
          bitcell, up to 38.1 Mb/mm² macro density, matching TSMC N2 on those
          two SRAM metrics. TechInsights high-density logic estimates put 18A
          near 238 MTr/mm² versus about 313 MTr/mm² for N2, on their methodology.
        </Text>
        <Caption>
          Sources: Intel Panther Lake newsroom, 9 Oct 2025; Hot Chips 2025
          Clearwater Forest; Intel Computex 2026 roundtable; ISSCC 2025 SRAM
          reports.
        </Caption>
      </Stack>
    ),
    huawei: (
      <Stack gap={12}>
        <Text>
          Huawei is the existence proof that frontier system design can proceed
          without EUV. Ascend 950 compute dies are widely reported on SMIC N+3,
          a DUV-only 7 nm-class FinFET node. SemiAnalysis measured N+3 at 32.5
          nm M0 pitch and 113.4 MTr/mm², N6-class density bought with SAQP/SADP
          multi-patterning, more masks, and tighter overlay. The chip then
          spends its remaining budget on chiplets, custom memory, and a very
          large coherent fabric.
        </Text>
        <H3>DaVinci v3</H3>
        <Text>
          36 AI subsystems on 950DT, each one Cube Core plus two Vector Cores.
          Cube peaks: 547 TFLOPS BF16/FP16, 1,034 TFLOPS FP8/MXFP8/HiF8, 2,007
          TFLOPS MXFP4. L0C is 256 KB and can quantize on write-back. Vector
          cores are now dual-issue out-of-order SIMD with a SIMT escape hatch.
          HiF8 is a tapered 8-bit float with variable exponent width and no
          block scale, aimed at keeping range without MX overhead.
        </Text>
        <Table
          headers={["SKU", "Memory", "Bandwidth", "FP8 / FP4", "Role"]}
          rows={[
            ["950PR", "128 GB HiBL 1.0", "1.6 TB/s", "1.0 / 2.0 PFLOPS class", "Prefill, recommendation"],
            ["950DT", "144 GB HiZQ 2.0", "4.0 TB/s", "1.03 / 2.01 PFLOPS", "Decode and training"],
          ]}
        />
        <Text>
          Package: two AI dies, two I/O dies, 8 memory stacks on 950PR or 4 on
          950DT, Clink die-to-die, one UMA. I/O dies hold 72 HiLink SerDes lanes
          and the Unified Bus switch so transit traffic never enters the compute
          dies. Unified Bus 2.0 offers load/store/atomic over a shared address
          space up to 128 TB. Atlas 950 SuperPoD target is 8,192 chips, all
          optical, 1,152 TB on-package memory, Q4 2026.
        </Text>
        <H3>Kirin LogicFolding, from the τ-scaling paper in this workspace</H3>
        <Text>
          Kirin 2026 stacks two active tiers with 1.5 µm hybrid-bond pitch,
          overlay under 0.5 µm, TSV CD/KOZ under 1.5 µm. Reported results at a
          fixed device node: 155 to 238 MTr/mm², P-core efficiency +41%,
          frequency +13% to 3.1 GHz, SRAM frequency +40%, clock buffers -50%,
          wire length about -30%. The paper’s claim is that time, not area, is
          now the scaling metric, and that 2.5D fan-out fails because compute
          grows with N² while edge bandwidth, I/O, and power grow with N.
        </Text>
        <Caption>
          Sources: Huawei Ascend 950 white paper as analyzed Sep 2026; Tingbo
          He, A Time Scaling Theory for Multi-Layer Electronic Systems, ChinaXiv
          2026.05.00224v1; TechInsights Kirin 9030 N+3 confirmation.
        </Caption>
      </Stack>
    ),
    sram: (
      <Stack gap={12}>
        <Text>
          Two designs refuse HBM as the working store. Decode of a single user
          is bounded by bytes moved per token. SRAM bandwidth is tens to
          hundreds of times HBM, at the cost of capacity. These machines win
          tokens per second per user on models that fit, then need many chips
          or a whole wafer.
        </Text>
        <H3>Cerebras WSE-3 / CS-4</H3>
        <Text>
          One wafer is the chip: 46,225 mm², TSMC 5 nm, 900,000 cores, 44 GB
          SRAM, 21 PB/s SRAM bandwidth, 214 Pb/s on-wafer fabric. WSE-3 is 4
          trillion transistors. CS-4 reporting lists WSE-3T at 9 trillion
          transistors on the same area and core count. Each core has 48 KB SRAM
          and a router on a 2D mesh. Defects are routed around with spare cores
          and links. Power and water enter through the wafer face. CS-3 system
          power is about 23 to 27 kW depending on the datasheet. Cerebras has
          said later generations will stack DRAM on the wafer because 44 GB is
          the binding constraint.
        </Text>
        <H3>NVIDIA Groq 3 LPX</H3>
        <Text>
          After NVIDIA licensed Groq technology, LPX became the decode companion
          to Vera Rubin. Each LP30 LPU: 500 MB SRAM, 150 TB/s SRAM bandwidth,
          2.5 TB/s scale-up, 96 C2C links at 112 Gbps. One rack: 256 LPUs, 128
          GB SRAM, 40 PB/s SRAM bandwidth, 640 TB/s scale-up, 12 TB DDR5, 315
          PFLOPS FP8. Execution is compiler-scheduled and deterministic: no
          caches, no out-of-order, no arbitration. NVIDIA’s serving split is
          Rubin for prefill and attention, LPU for FFN and MoE expert decode.
        </Text>
        <Caption>
          Sources: Cerebras WSE-3 datasheet; NVIDIA Groq 3 LPX product page and
          technical blogs, Mar and Aug 2026.
        </Caption>
      </Stack>
    ),
    asics: (
      <Stack gap={12}>
        <Text>
          Hyperscalers now field their own accelerators. Public numbers are
          thinner than NVIDIA or Google, so treat these as product facts, not
          full microarchitecture disclosures.
        </Text>
        <Table
          headers={["Chip", "Public compute", "Memory", "Notes"]}
          rows={[
            ["AWS Trainium3", "2,517 TFLOPS MXFP8/MXFP4", "144 GB HBM3e", "Cloud training ASIC, Dec 2025"],
            ["Microsoft Maia 200", ">10 PFLOPS FP4", "216 GB HBM3e", "750 W SoC TDP, Jan 2026"],
            ["Tesla AI5", "Not disclosed", "96 GB LPDDR5", "Inference SoC for vehicles and Optimus"],
            ["Qualcomm 8 Elite Gen 5", "Phone SoC", "LPDDR5X, 84.8 GB/s", "TSMC N3P, 126 mm², 2+6 Oryon, 4.6 GHz"],
          ]}
        />
        <Text>
          Trainium and Maia follow the same physical recipe as the big GPUs:
          leading-edge logic, HBM on a 2.5D package, and a cloud fabric. Tesla
          AI5 is the opposite constraint: LPDDR, not HBM, because the chip has
          to live in a car and a robot. Musk said in October 2026 that AI5
          memory was raised to 96 GB after a cut to 72 GB, and that bandwidth,
          held constant, mattered more than capacity for Optimus. Snapdragon 8
          Elite Gen 5 is the Android flagship: custom Oryon, Adreno 840, Hexagon
          NPU, X85 modem, still on N3P while Apple has moved the phone SoC to
          N2.
        </Text>
        <Caption>
          Sources: public ASIC roundups checked against vendor statements;
          Notebookcheck Snapdragon 8 Elite Gen 5; Tesla public comments, Oct
          2026. Treat secondary ASIC tables as incomplete.
        </Caption>
      </Stack>
    ),
  }[id];

  return (
    <div
      style={{
        background: theme.fill.tertiary,
        padding: 16,
        borderRadius: 8,
      }}
    >
      {body}
    </div>
  );
}

export default function FrontierChipDesigns() {
  const theme = useHostTheme();
  const [chip, setChip] = useCanvasState<ChipId>("frontier-chip", "rubin");

  return (
    <Stack gap={24}>
      <Stack gap={8}>
        <H1>Frontier chip designs, December 2026</H1>
        <Text tone="secondary">
          Public architecture survey for later lithography work. Figures are
          vendor datasheets or teardown reports. Sparse FLOPS are labeled.
          Where NVIDIA’s January blog and current product page disagree, the
          product page is used.
        </Text>
      </Stack>

      <Grid columns={4} gap={12}>
        <Stat value="N2 / 18A" label="Leading logic nodes in volume" />
        <Stat value="336 B" label="Rubin GPU transistors" />
        <Stat value="23.3 TB/s" label="MI455X HBM4 bandwidth" tone="info" />
        <Stat value="~200 kW" label="Rubin NVL72 rack, reported" />
      </Grid>

      <Callout tone="info" title="What actually defines a frontier chip now">
        The leading designs are no longer one die on one node. They are a
        stack: GAA or FinFET transistors, a reticle-limited compute die, HBM or
        SRAM beside it, a 2.5D or 3D package, a scale-up fabric, and a rack
        that behaves as one machine. Lithography still sets the transistor and
        the metal pitch. Package pitch, HBM PHY width, and fabric diameter now
        set delivered tokens per watt.
      </Callout>

      <H2>The design stack</H2>
      <Table
        headers={["Layer", "Frontier choice in 2026", "Binding constraint"]}
        rows={[
          ["Device", "GAA nanosheet / RibbonFET / MBCFET; FinFET still in I/O and China", "Electrostatics, leakage, contact resistance"],
          ["Standard cell", "NanoFlex mixed heights; Intel 160/180 nm; N+3 228 nm", "Track count, pin access, SRAM bitcell"],
          ["Interconnect", "N2 metal pitch ~26 nm; 18A ~32 nm; N+3 M0 32.5 nm", "RC delay now exceeds gate delay"],
          ["Power", "Front-side on N2; backside on 18A and TSMC A16", "IR drop, EM, PDN inductance"],
          ["Die", "Reticle limit ~858 mm²", "Yield falls with area; dual-die is mandatory"],
          ["Memory", "HBM4 2048-bit, or SRAM-first", "PHY pitch, TSV, thermals, capacity"],
          ["Package", "CoWoS-L 5.5x reticle; EMIB; hybrid bond", "Interposer size, bump pitch, warpage"],
          ["Fabric", "NVLink, UALink, ICI, Unified Bus", "All-to-all diameter for MoE"],
          ["Rack", "72-GPU domains, 9k-chip TPU pods, 8k-chip SuperPoDs", "kW, liquid cooling, failure domains"],
        ]}
      />

      <H2>Logic nodes that the chips actually sit on</H2>
      <Text>
        Node names are marketing. The physical numbers that matter for later
        lithography work are contacted gate pitch, tightest metal pitch, SRAM
        bitcell, and whether power comes from the front or the back.
      </Text>
      <Table
        headers={["Node", "Transistor", "Power", "Gate pitch", "Metal pitch", "HD density", "Status, Dec 2026"]}
        rows={[
          ["TSMC N2", "GAA nanosheet", "Front-side", "~45–48 nm", "~26 nm", "~313 MTr/mm²", "HVM since 4Q25"],
          ["TSMC N2P", "Same GAA", "Front-side", "N2 rules", "N2 rules", "N2 class", "Volume 2H26, +5% speed"],
          ["TSMC A16", "N2 GAA + SPR", "Backside rail", "N2 class", "Front metal freed", "Up to 1.10x N2P", "Production-ready 2H26"],
          ["TSMC A14", "2nd-gen nanosheet", "Roadmap", "Scaled", "Scaled", ">20% vs N2", "Volume 2028"],
          ["TSMC N3P / 4NP", "FinFET", "Front-side", "~48 nm class", "~24 nm class", "Below N2", "Rubin, Apple M5, AMD I/O"],
          ["Intel 18A", "RibbonFET GAA", "PowerVia backside", "50 nm CPP", "~32 nm", "~238 MTr/mm²", "HVM, Panther Lake, Xeon 6+"],
          ["Samsung SF2", "MBCFET GAA", "Front-side", "~50 nm", "~28 nm", "~231 MTr/mm²", "HVM, Exynos 2600"],
          ["SMIC N+3", "FinFET, 2-fin", "Front-side", "7 nm class", "32.5 nm M0", "113.4 MTr/mm²", "DUV SAQP, Kirin 9030, Ascend"],
        ]}
        striped
      />
      <Caption>
        Density figures use TechInsights / SemiAnalysis methodologies and are
        not interchangeable with vendor “chip density” percentages. SRAM:
        ISSCC 2025 reported 0.021 µm² HD bitcells and 38.1 Mb/mm² macros for
        both N2 and 18A. TSMC N2 paper: densest SRAM macro ~38 Mb/mm².
      </Caption>

      <Grid columns={2} gap={16}>
        <Stack gap={8}>
          <H3>High-density logic transistor density</H3>
          <BarChart
            categories={["TSMC N2", "Intel 18A", "Samsung SF2", "SMIC N+3"]}
            series={[{ name: "HD logic density (MTr/mm²)", data: [313, 238, 231, 113] }]}
            valueSuffix=" MTr/mm²"
            height={220}
            showValues
          />
          <Caption>
            Horizontal axis: process node. Vertical axis: high-density logic
            density in million transistors per mm². Sources: TechInsights
            estimates compiled 2025–2026; SemiAnalysis N+3 STEEL teardown.
          </Caption>
        </Stack>
        <Stack gap={8}>
          <H3>Tightest reported metal pitch</H3>
          <BarChart
            categories={["TSMC N2", "Samsung SF2", "Intel 18A", "SMIC N+3 M0"]}
            series={[{ name: "Metal pitch (nm)", data: [26, 28, 32, 32.5] }]}
            valueSuffix=" nm"
            height={220}
            showValues
          />
          <Caption>
            Horizontal axis: process node. Vertical axis: tightest metal pitch
            in nanometers. Smaller is denser wiring. N+3 reaches 32.5 nm M0
            with DUV multi-patterning.
          </Caption>
        </Stack>
      </Grid>

      <H2>Memory and package, the other half of the chip</H2>
      <Grid columns={2} gap={16}>
        <Card>
          <CardHeader>HBM4</CardHeader>
          <CardBody>
            <Stack gap={8}>
              <Text>
                JEDEC HBM4 doubles the interface from 1,024 to 2,048 bits.
                Footprint stays about 10.5 x 12.0 mm. Bandwidth is stacks times
                2,048 bits times pin rate. Eight Rubin stacks at 9.375 Gb/s
                give 19.2 TB/s. Twelve MI455X stacks at a higher pin rate give
                23.3 TB/s.
              </Text>
              <Text>
                Samsung began commercial HBM4 in February 2026: 1c DRAM, 4 nm
                logic base die, 11.7 Gb/s typical, up to 13 Gb/s, 3.3 TB/s per
                stack, 12-high 24–36 GB. SK hynix showed 16-high 48 GB at 10
                GT/s, MR-MUF, TSMC 12 nm base die, mass production targeted
                3Q26. The base die is now a logic chip. HBM4 is custom memory.
              </Text>
            </Stack>
          </CardBody>
        </Card>
        <Card>
          <CardHeader>CoWoS-L and hybrid bonding</CardHeader>
          <CardBody>
            <Stack gap={8}>
              <Text>
                TSMC CoWoS-S tops out near 3.3x reticle, about 2,700 mm².
                CoWoS-L uses an RDL interposer plus local silicon interconnect
                bridges only where dies and HBM need fine pitch. 5.5x reticle
                CoWoS-L is in 2026 volume, about 4,720 mm². Roadmap: 9.5x in
                2027, 14x around 2028–2029. CoPoS panel packaging is still
                pilot, volume hoped for 2028–2029.
              </Text>
              <Text>
                SoIC hybrid bonding is in volume at about 6 µm pitch, targeting
                4.5 µm by 2029. Huawei LogicFolding already ships 1.5 µm
                face-to-face pitch on a mobile SoC. Intel EMIB embeds bridges
                in the organic substrate and currently quotes larger package
                area than CoWoS-L because it is not bound to a round wafer.
              </Text>
            </Stack>
          </CardBody>
        </Card>
      </Grid>

      <H2>Accelerator comparison</H2>
      <Table
        headers={[
          "Chip",
          "Logic",
          "Transistors",
          "Memory",
          "Mem BW",
          "Low-precision peak",
          "Scale-up",
        ]}
        rows={[
          ["NVIDIA Rubin", "TSMC N3P, 2+I/O dies", "336 B", "288 GB HBM4", "19.2 TB/s", "35 PF NVFP4 train dense", "NVLink 6, 3 TB/s"],
          ["NVIDIA B200", "TSMC 4NP, 2 dies", "208 B", "180 GB HBM3e", "8 TB/s", "9 PF FP4 dense", "NVLink 5, 1.8 TB/s"],
          ["AMD MI455X", "2 nm XCD + 3 nm I/O", "320 B", "432 GB HBM4", "23.3 TB/s", "40 PF FP4 dense", "UALoE, 3.6 TB/s"],
          ["AMD MI355X", "3 nm + 6 nm", "185 B", "288 GB HBM3e", "8 TB/s", "10.1 PF FP4 dense", "IF, ~1.1 TB/s"],
          ["TPU7x Ironwood", "Dual chiplet", "n/a", "192 GiB HBM", "7.38 TB/s", "4.61 PF FP8", "ICI, 1.2 TB/s"],
          ["TPU 8t", "n/a", "n/a", "216 GB HBM", "6.53 TB/s", "12.6 PF FP4", "ICI, 2x Ironwood"],
          ["TPU 8i", "n/a", "n/a", "288 GB HBM", "8.60 TB/s", "10.1 PF FP4", "Boardfly"],
          ["Ascend 950DT", "SMIC N+3 chiplets", "n/a", "144 GB HiZQ 2.0", "4.0 TB/s", "2.01 PF MXFP4", "UB, 2.0 TB/s"],
          ["Cerebras WSE-3", "TSMC 5 nm wafer", "4 T", "44 GB SRAM", "21 PB/s", "125 PF FP16 sparse", "On-wafer mesh"],
          ["Groq 3 LP30", "n/a", "n/a", "500 MB SRAM", "150 TB/s", "Rack 315 PF FP8", "2.5 TB/s C2C"],
        ]}
        striped
        stickyHeader
      />
      <Caption>
        Peak FLOPS are not comparable across vendors without the dense/sparse
        and format notes in the deep dives. Memory bandwidth is the more
        honest decode metric.
      </Caption>

      <Grid columns={2} gap={16}>
        <Stack gap={8}>
          <H3>Off-chip or on-chip working-memory bandwidth</H3>
          <BarChart
            categories={[
              "MI455X",
              "Rubin",
              "TPU 8i",
              "B200",
              "MI355X",
              "Ironwood",
              "TPU 8t",
              "950DT",
            ]}
            series={[
              {
                name: "HBM-class bandwidth (TB/s)",
                data: [23.3, 19.2, 8.6, 8.0, 8.0, 7.38, 6.53, 4.0],
              },
            ]}
            valueSuffix=" TB/s"
            height={260}
            horizontal
            showValues
          />
          <Caption>
            Horizontal axis: memory bandwidth in TB/s. Vertical axis: chip.
            HBM-class parts only. Cerebras 21 PB/s and Groq 150 TB/s SRAM are
            omitted so the HBM scale stays readable.
          </Caption>
        </Stack>
        <Stack gap={8}>
          <H3>On-package memory capacity</H3>
          <BarChart
            categories={[
              "MI455X",
              "Rubin",
              "TPU 8i",
              "B300",
              "MI355X",
              "Maia 200",
              "Ironwood",
              "B200",
              "950DT",
              "Trainium3",
            ]}
            series={[
              {
                name: "Capacity (GB)",
                data: [432, 288, 288, 288, 288, 216, 192, 180, 144, 144],
              },
            ]}
            valueSuffix=" GB"
            height={260}
            horizontal
            showValues
          />
          <Caption>
            Horizontal axis: memory capacity in GB. Vertical axis: chip.
            Ironwood is 192 GiB, plotted as 192 GB for the chart. Sources:
            vendor pages, Dec 2026.
          </Caption>
        </Stack>
      </Grid>

      <H2>Deep dive by design</H2>
      <Row gap={12} align="center">
        <Text weight="semibold">Select a design</Text>
        <Select
          value={chip}
          onChange={(value) => setChip(value as ChipId)}
          options={CHIP_OPTIONS}
          style={{ minWidth: 360 }}
        />
        <Pill tone="info">{CHIP_OPTIONS.find((o) => o.value === chip)?.label}</Pill>
      </Row>
      <ChipDeepDive id={chip} />

      <H2>Rack-scale machines</H2>
      <Table
        headers={["System", "Scale-up domain", "Memory in domain", "Fabric BW", "Power / cooling"]}
        rows={[
          ["GB200 NVL72", "72 Blackwell GPUs", "13.4 TB HBM3e", "130 TB/s NVLink", "~120 kW, liquid"],
          ["GB300 NVL72", "72 Blackwell Ultra", "20 TB HBM3e", "130 TB/s NVLink", "132 kW OEM, liquid"],
          ["Vera Rubin NVL72", "72 Rubin GPUs", "20.7 TB HBM4", "216 TB/s NVLink 6", "~200 kW reported, 45 °C"],
          ["AMD Helios", "72 MI455X", "31 TB HBM4", "260 TB/s UALoE", "225–245 kW reported"],
          ["TPU7x pod", "9,216 chips", "1.77 PB HBM", "ICI + OCS torus", "Liquid, MW-scale swings"],
          ["TPU 8t superpod", "9,600 chips", "n/a", "2x ICI, Virgo DCN", "Axion hosts"],
          ["TPU 8i pod", "Up to 1,152 chips", "n/a", "Boardfly, 7-hop diameter", "Serving optimized"],
          ["Atlas 950 SuperPoD", "8,192 Ascend 950", "1,152 TB", "16.3 PB/s optical UB", "Q4 2026 target"],
          ["Groq 3 LPX", "256 LPUs", "128 GB SRAM + 12 TB DDR5", "640 TB/s", "Beside Rubin racks"],
        ]}
        striped
      />

      <H2>Five architecture families</H2>
      <CollapsibleSection title="1. Dual-reticle GPU, HBM on the edge" defaultOpen>
        <Text>
          NVIDIA Rubin and Blackwell. One software GPU, two maximum-size
          compute dies, HBM stacks around the perimeter, NVLink as the memory
          fabric. Strength: CUDA, Transformer Engine, rack coherence. Weakness:
          the N² versus N problem. Compute grows with die area; HBM PHYs,
          SerDes, and power enter from the edge.
        </Text>
      </CollapsibleSection>
      <CollapsibleSection title="2. Many small compute chiplets">
        <Text>
          AMD MI455X and Huawei Ascend 950. Compute is split so each die stays
          yieldable. I/O and cache move to separate dies. AMD hybrid-bonds the
          compute stack and uses CoWoS-L. Huawei uses chiplets because N+3
          multi-patterning makes a monolithic AI die a yield disaster. Strength:
          mix nodes, bin dies, put SerDes on I/O silicon. Weakness: die-to-die
          energy and a more complex memory map.
        </Text>
      </CollapsibleSection>
      <CollapsibleSection title="3. Systolic TPU plus optical torus">
        <Text>
          Google. The MXU is a weight-stationary array. Software is XLA, not
          CUDA. Scale-up is a 3D torus of copper inside a cube and optical
          circuit switches between cubes. TPU 8 then splits training and
          serving, because torus diameter is the wrong topology for MoE
          all-to-all. Strength: pod-scale shared HBM and efficiency. Weakness:
          custom software stack and less general SIMT flexibility.
        </Text>
      </CollapsibleSection>
      <CollapsibleSection title="4. SRAM-first machines">
        <Text>
          Cerebras keeps the wafer. Groq keeps many small deterministic chips.
          Both put weights in SRAM so decode is not HBM-bound. Strength:
          tokens per second per user. Weakness: capacity. NVIDIA’s answer is
          heterogeneous: Rubin for prefill, LPX for decode.
        </Text>
      </CollapsibleSection>
      <CollapsibleSection title="5. Client SoC, unified memory">
        <Text>
          Apple M5 / A20, Intel Panther Lake, Qualcomm 8 Elite Gen 5. No HBM.
          The memory controller, GPU, NPU, and CPU share LPDDR. Apple spends
          N2 density on neural and GPU area and moves DRAM beside the SoC.
          Intel spends 18A plus Foveros on a chiplet client. These chips are
          the lithography customers that care about leakage, SRAM, and mobile
          metal pitch more than CoWoS area.
        </Text>
      </CollapsibleSection>

      <H2>What this implies for lithography, before we start that work</H2>
      <Stack gap={8}>
        <Text>
          1. The critical layers on N2, 18A, and SF2 are still 0.33 NA EUV plus
          multi-patterned DUV. High-NA is in the tools and in some Intel
          experiments; it is not the volume path for N2.
        </Text>
        <Text>
          2. Gate pitch has barely moved: about 45–50 nm from 3 nm through 2
          nm. Density now comes from nanosheet width, cell height, contacted
          poly, and backside power, not from a heroic gate-length shrink.
        </Text>
        <Text>
          3. Metal pitch is the lithography problem that still scales. N2 is
          near 26 nm. That is where EUV stochastic defects, overlay, and later
          High-NA actually bite.
        </Text>
        <Text>
          4. The reticle limit forces chiplets. Lithography prints the die.
          Packaging prints the product. A 5.5x CoWoS-L interposer is a
          lithography-adjacent problem: LSI bridges use sub-micron copper, and
          HBM4 needs a 2,048-bit PHY at fine bump pitch.
        </Text>
        <Text>
          5. China already ships competitive inference silicon on DUV SAQP.
          Any first-principles lithography plan has to explain both the EUV
          frontier and the multi-patterned DUV fallback, including cost, overlay,
          and yield.
        </Text>
        <Text>
          6. Backside power, hybrid bonding, and 3D folding change which layers
          need the tightest overlay. Front-side metal can loosen if power moves
          to the back. Bond pads at 1.5–6 µm are a different patterning regime
          from 26 nm metal.
        </Text>
      </Stack>

      <Divider />
      <H2>Source notes and disagreements</H2>
      <Stack gap={6}>
        <Text size="small" tone="secondary">
          NVIDIA Rubin HBM bandwidth: January 2026 blog 22 TB/s; current NVL72
          product page 19.2 TB/s. NVLink 6: January blog 3.6 TB/s; product page
          3 TB/s per GPU and 216 TB/s per rack. This canvas uses the product
          page.
        </Text>
        <Text size="small" tone="secondary">
          NVIDIA quotes sparse NVFP4 inference. AMD quotes dense FP4. Do not
          compare 50 PFLOPS Rubin inference to 40 PFLOPS MI455X without halving
          the NVIDIA sparse number.
        </Text>
        <Text size="small" tone="secondary">
          Process density numbers come from different teardown methodologies.
          Use them as order-of-magnitude ranking, not as a foundry scoreboard.
        </Text>
        <Text size="small" tone="secondary">
          Workspace context: Tingbo He, Huawei, May 2026, argues that τ, the
          time constant from transistor to datacenter, is the successor metric
          to geometric Moore scaling. That paper is the right companion when
          we later ask what lithography is actually for.
        </Text>
      </Stack>

      <div
        style={{
          borderTop: `1px solid ${theme.stroke.tertiary}`,
          paddingTop: 12,
        }}
      >
        <Text size="small" tone="tertiary">
          Compiled 15 Dec 2026 from NVIDIA, AMD, Google, Apple, Intel, TSMC,
          Samsung, Cerebras, TechInsights, and the Huawei τ-scaling paper in
          this workspace. Secondary blogs were used only when they pointed at
          those primaries.
        </Text>
      </div>
    </Stack>
  );
}
