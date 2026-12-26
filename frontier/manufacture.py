"""Heat treatments and machine sizes for this chip, from raw silicon to the die.

Run from the workspace root:

    python -m frontier.manufacture

Rate constants that this project does not derive are named with their source.
Times, powers, and machine dimensions are computed from those constants and
from the dimensions already fixed by the device and the scanner.
"""

from __future__ import annotations

import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"

# Device and scanner numbers already computed in this project.
SHEET_NM = 5.0
GAP_NM = 10.0
EOT_NM = 0.9
GATE_NM = 14.0
CPP_NM = 45.0
SPACER_NM = 5.0
NMOS_SD_WIDTH_NM = 22.0
PMOS_SD_WIDTH_NM = 34.66
FIELD_X_MM = 26.0
FIELD_Y_MM = 33.0
SCAN_SPEED_M_S = 0.46
COLUMN_PATH_M = 5.0
AIR_PRESSURE_PA = 11.3
H2_PRESSURE_PA = 5.0

# Wafer. A 100 mm wafer holds only two 26 x 33 mm fields once the corners
# must sit inside a 3 mm edge exclusion. 150 mm is the smallest standard
# diameter that holds a useful lot. Thickness 625 um is the usual thickness
# for that diameter, a handling choice.
WAFER_DIAMETER_MM = 150.0
WAFER_THICKNESS_MM = 0.625
EDGE_EXCLUSION_MM = 3.0
KERF_MM = 0.18
SI_DENSITY = 2330.0  # kg/m^3

# Thin dry oxide, Penn ScholarlyCommons tool data, Deal-Grove fit.
# B in nm^2/min, B/A in nm/min. Native oxide 1.3 nm.
OXIDE_RATES = {
    900: (2.1, 0.2),
    950: (7.0, 0.4),
    1000: (17.5, 0.8),
    1050: (42.4, 1.2),
}
NATIVE_OXIDE_NM = 1.3
BOX_NM = 25.0
# Linear-rate activation energy from the same fit.
EA_LINEAR_EV = 1.55
K_EV = 8.617333262e-5

# HfO2. TDMAH + water at 300 C: 0.088 nm/cycle, Hf:O = 1:2
# (HZDR, Applied Surface Science 506, 2020). 300 C deposited films shrink
# 5 to 7 percent on anneal (ECS, HfO2 deposition and annealing).
HFO2_NM = 2.6
SIO2_IL_NM = 0.4
HFO2_GPC_NM = 0.088
HFO2_SHRINK = 0.06

# SiGe release. Blanket HCl rates at 500 C, 600 Torr
# (ECS MA2024, selective SiGe etch): Si 0.025, SiGe 30% 1.37 nm/min.
SIGE_GE = 0.30
SIGE_ETCH_NM_MIN = 1.37
SI_ETCH_NM_MIN = 0.025
NMOS_WIDTH_NM = 22.0

# Preston. Kp ~ 1e-13 m^2/N for SiO2 in colloidal silica.
PRESTON_KP = 1.0e-13
CMP_PRESSURE_PA = 20.0e3
CMP_SPEED_M_S = 0.8

# Carbothermic reduction. SiO2 + 2C -> Si + 2CO, dH = 687 kJ/mol at 2000 C.
DH_REDUCTION_J_MOL = 687.0e3
SI_MOLAR_KG = 0.028085
# Published furnace electricity is higher than the reaction enthalpy.
FURNACE_KWH_PER_KG = 12.0

STEFAN = 5.670374419e-8

# Antoine coefficients from NIST Chemistry WebBook, Jenkins and Chambers 1954.
# log10(P/bar) = A - B/(T+C), T in kelvin.
# Trichlorosilane: valid 275.3 to 304.8 K. Silicon tetrachloride: 275.4 to 330.1 K.
TCS_ANTOINE = (4.21609, 1170.0, -27.0)
STC_ANTOINE = (4.09777, 1200.0, -37.0)
TCS_MOLAR_KG = 0.135452
# Relative volatility is evaluated at 304.8 K, the top of the TCS Antoine range
# and within 0.1 K of the computed normal boiling point.
DISTILL_TEMP_K = 304.8
ATMOSPHERE_BAR = 1.01325
# ChemSep silicon case: the chlorosilane split is specified to at least 99.9 mol%.
DISTILL_PURITY = 0.999
# Tray spacing is a design choice, not a derived length.
TRAY_SPACING_MM = 300.0
# Column wall, millimetres. A fabrication choice around the flood diameter.
COLUMN_WALL_MM = 10.0
# Siemens pilot plant, Hata and Akiyama 1971, DOI 10.2473/shigentosozai1953.87.994_39.
# Measured silicon yield from trichlorosilane was 25 to 30 percent.
# Hata, Bulletin of the Japan Institute of Metals, 1981, states the split as
# roughly 25 percent silicon, 25 percent silicon tetrachloride, and 50 percent
# unreacted trichlorosilane. The column is sized at that lower yield.
SIEMENS_SI_YIELD = 0.25
SIEMENS_STC_YIELD = 0.25
SIEMENS_TCS_REMAINING = 0.50
H2_TO_TCS_LOW = 10.0
H2_TO_TCS_HIGH = 20.0
# CAMEO trichlorosilane tables, June 1999.
# Saturated liquid density at 68 F, and saturated vapor density at 90 F.
TCS_LIQUID_LB_FT3 = 83.750
TCS_VAPOR_LB_FT3 = 0.33960
LB_FT3_TO_KG_M3 = 16.01846337396
# Operating reflux is 1.2 times the Underwood minimum. A design choice.
REFLUX_OVER_MINIMUM = 1.2
# Stack: three 5 nm silicon sheets and two 10 nm SiGe gaps, 35 nm tall.
STACK_SI_NM = 15.0
STACK_SIGE_NM = 20.0
# EP0259759: silane at 550 C grows silicon at approximately 0.5 nm/min.
SI_EPI_NM_MIN = 0.5
# Nanosheet stack at or below 500 C with disilane and digermane:
# SiGe above 5 nm/min. The time below uses 5 nm/min, so it is an upper bound.
SIGE_EPI_NM_MIN = 5.0


def oxidation_minutes(temp_c: int, thickness_nm: float, initial_nm: float = NATIVE_OXIDE_NM) -> float:
    """Deal-Grove time for a dry oxide, using the thin-oxide rate constants."""
    b, b_over_a = OXIDE_RATES[temp_c]
    return (thickness_nm**2 - initial_nm**2) / b + (thickness_nm - initial_nm) / b_over_a


def oxidation_sensitivity_nm_per_c(temp_c: int = 1000) -> float:
    """Thickness change for +1 C, from the linear-rate activation energy.

    Near 25 nm the growth is still mostly reaction-limited, so the linear
    activation energy is the one that sets the furnace tolerance.
    """
    temp_k = temp_c + 273.15
    fractional = EA_LINEAR_EV / (K_EV * temp_k**2)
    # A 1 C change in rate, held for the nominal time, moves thickness by
    # about that fraction of the grown thickness.
    grown = BOX_NM - NATIVE_OXIDE_NM
    return grown * fractional


def hfo2_cycles() -> tuple[int, float, float]:
    """Cycle count whose annealed electrical thickness is closest to 0.9 nm."""
    best = None
    for cycles in range(1, 80):
        as_deposited = cycles * HFO2_GPC_NM
        after = as_deposited * (1.0 - HFO2_SHRINK)
        eot = SIO2_IL_NM + after * 3.9 / 20.0
        err = abs(eot - EOT_NM)
        if best is None or err < best[0]:
            best = (err, cycles, as_deposited, after)
    assert best is not None
    return best[1], best[2], best[3]


def release_silicon_loss_nm() -> tuple[float, float, float]:
    """Silicon lost while the SiGe is etched out from both sides of the ribbon.

    Blanket selectivity is the ratio of the two HCl rates. Lateral rates are
    lower than blanket rates, so the time is not taken from the blanket rate.
    The silicon loss depends on selectivity, not on the absolute rate.
    """
    half_width = NMOS_WIDTH_NM / 2.0
    selectivity = SIGE_ETCH_NM_MIN / SI_ETCH_NM_MIN
    silicon_loss = half_width / selectivity
    blanket_minutes = half_width / SIGE_ETCH_NM_MIN
    return selectivity, silicon_loss, blanket_minutes


def fields_on_wafer() -> int:
    radius = WAFER_DIAMETER_MM / 2.0 - EDGE_EXCLUSION_MM
    count = 0
    x = -radius
    while x + FIELD_X_MM <= radius:
        y = -radius
        while y + FIELD_Y_MM <= radius:
            corners = (
                (x, y),
                (x + FIELD_X_MM, y),
                (x, y + FIELD_Y_MM),
                (x + FIELD_X_MM, y + FIELD_Y_MM),
            )
            if all(cx * cx + cy * cy <= radius * radius for cx, cy in corners):
                count += 1
            y += FIELD_Y_MM
        x += FIELD_X_MM
    return count


def crystal_plan(wafers: int = 25) -> dict:
    needed = wafers * (WAFER_THICKNESS_MM + KERF_MM) + 20.0
    # A body shorter than about 120 mm is mostly shoulder and tail, and the
    # diameter control has no steady section. Grow at least that length.
    body_mm = max(needed, 120.0)
    radius_m = WAFER_DIAMETER_MM / 2000.0
    mass_kg = math.pi * radius_m**2 * (body_mm / 1000.0) * SI_DENSITY
    # Crucible diameter is about three times the crystal diameter.
    crucible_mm = 3.0 * WAFER_DIAMETER_MM
    # Charge leaves a melt heel. 1.6 times the crystal mass.
    charge_kg = 1.6 * mass_kg
    pull_mm_min = 1.0
    body_minutes = body_mm / pull_mm_min
    return {
        "body_mm": body_mm,
        "mass_kg": mass_kg,
        "crucible_mm": crucible_mm,
        "charge_kg": charge_kg,
        "body_minutes": body_minutes,
    }


def puller_radiated_kw(crucible_mm: float) -> float:
    """Lower bound on heater power: radiation from the melt surface.

    Liquid silicon emissivity is taken as 0.30. The free surface is the
    crucible mouth. Wall losses are extra, so the heater is sized at twice
    this radiation.
    """
    area = math.pi * (crucible_mm / 2000.0) ** 2
    temp_k = 1414.0 + 273.15
    watts = 0.30 * STEFAN * temp_k**4 * area
    return watts / 1000.0


def siemens_plan(poly_kg: float) -> dict:
    """One U-rod batch that yields `poly_kg` of polysilicon.

    Seed diameter 8 mm, finished diameter 50 mm. Growth rate 3.4 um/min is
    the published laboratory rate at 1100 C. Industrial rods grow faster.
    """
    r0 = 0.004
    r1 = 0.025
    volume = poly_kg / SI_DENSITY
    length_m = volume / (math.pi * (r1**2 - r0**2))
    radial_um = (r1 - r0) * 1.0e6
    rate_um_min = 3.4
    hours = radial_um / rate_um_min / 60.0
    # Radiation from the finished rod, emissivity 0.7, wall at 400 C.
    area = math.pi * 2.0 * r1 * length_m
    t_rod = 1100.0 + 273.15
    t_wall = 400.0 + 273.15
    watts = 0.70 * STEFAN * (t_rod**4 - t_wall**4) * area
    return {
        "length_m": length_m,
        "hours": hours,
        "radiated_kw": watts / 1000.0,
        "poly_kg": poly_kg,
    }


def antoine_bar(coefficients: tuple[float, float, float], temp_k: float) -> float:
    a, b, c = coefficients
    return 10.0 ** (a - b / (temp_k + c))


def antoine_boiling_k(coefficients: tuple[float, float, float], pressure_bar: float = ATMOSPHERE_BAR) -> float:
    a, b, c = coefficients
    return b / (a - math.log10(pressure_bar)) - c


def relative_volatility(temp_k: float = DISTILL_TEMP_K) -> float:
    """Ideal relative volatility of trichlorosilane over silicon tetrachloride.

    Raoult's law: alpha = Psat_TCS / Psat_STC. The Antoine fits are the inputs.
    """
    return antoine_bar(TCS_ANTOINE, temp_k) / antoine_bar(STC_ANTOINE, temp_k)


def fenske_stages(alpha: float, purity: float = DISTILL_PURITY) -> float:
    """Minimum equilibrium stages at total reflux for a binary split.

    Distillate TCS mole fraction and bottoms TCS mole fraction are `purity`
    and `1 - purity`.
    """
    if alpha <= 1.0:
        raise ValueError("relative volatility must exceed 1")
    if not 0.5 < purity < 1.0:
        raise ValueError("purity must lie between 0.5 and 1")
    xd = purity
    xb = 1.0 - purity
    return math.log((xd / (1.0 - xd)) * ((1.0 - xb) / xb)) / math.log(alpha)


def underwood_minimum_reflux(alpha: float, feed_tcs: float, distillate_tcs: float) -> float:
    """Binary minimum reflux for a saturated-liquid feed.

    Rmin = 1/(alpha-1) * (xd/z - alpha*(1-xd)/(1-z)).
    """
    if not 0.0 < feed_tcs < 1.0:
        raise ValueError("feed fraction must lie between 0 and 1")
    return (1.0 / (alpha - 1.0)) * (
        distillate_tcs / feed_tcs - alpha * (1.0 - distillate_tcs) / (1.0 - feed_tcs)
    )


def gilliland_stages(stages_min: float, reflux: float, reflux_min: float) -> float:
    """Eduljee form of the Gilliland correlation, Hydrocarbon Processing, 1975.

    Y = 0.75 * (1 - X**0.5668), with X = (R - Rmin)/(R + 1)
    and Y = (N - Nmin)/(N + 1).
    """
    if reflux <= reflux_min:
        raise ValueError("operating reflux must exceed the minimum")
    x = (reflux - reflux_min) / (reflux + 1.0)
    y = 0.75 * (1.0 - x**0.5668)
    return (stages_min + y) / (1.0 - y)


def souders_brown_k_m_s(spacing_m: float = TRAY_SPACING_MM / 1000.0) -> float:
    """Allowable-velocity coefficient from tray spacing.

    K = -0.171 T^2 + 0.27 T - 0.047, T in metres, K in m/s.
    The spacing form is the published Souders-Brown correlation used for
    preliminary diameter. At 300 mm the coefficient is 0.01861 m/s.
    """
    return -0.171 * spacing_m**2 + 0.27 * spacing_m - 0.047


def source_drain_plan() -> dict:
    """Source and drain length from the contacted pitch.

    The pitch is 45 nm, the gate is 14 nm, and each spacer is 5 nm.
    The length left for one source or drain is the remainder.
    The current model uses 200 ohm-um for NMOS and 250 ohm-um for PMOS.
    Those resistances set the doping. They do not set a raised thickness.
    """
    length_nm = CPP_NM - GATE_NM - 2.0 * SPACER_NM
    return {
        "length_nm": length_nm,
        "nmos_width_nm": NMOS_SD_WIDTH_NM,
        "pmos_width_nm": PMOS_SD_WIDTH_NM,
    }


def epitaxy_plan() -> dict:
    """Stack growth time from published rates.

    Silicon uses the silane rate at 550 C. SiGe uses the lower end of the
    published rate above 5 nm/min, so the SiGe time is an upper bound.
    Source and drain length is closed separately from the contacted pitch.
    """
    silicon_min = STACK_SI_NM / SI_EPI_NM_MIN
    sige_min = STACK_SIGE_NM / SIGE_EPI_NM_MIN
    return {
        "silicon_nm": STACK_SI_NM,
        "sige_nm": STACK_SIGE_NM,
        "silicon_min": silicon_min,
        "sige_min_max": sige_min,
        "stack_min_max": silicon_min + sige_min,
    }


def distillation_plan() -> dict:
    alpha = relative_volatility()
    stages = fenske_stages(alpha)
    # Stoichiometric trichlorosilane for the crystal charge, at complete conversion.
    charge_kg = crystal_plan()["charge_kg"]
    tcs_kg = charge_kg / SI_MOLAR_KG * TCS_MOLAR_KG
    silicon_mol = charge_kg / SI_MOLAR_KG
    fed_mol = silicon_mol / SIEMENS_SI_YIELD
    exhaust_tcs_mol = SIEMENS_TCS_REMAINING * fed_mol
    exhaust_stc_mol = SIEMENS_STC_YIELD * fed_mol
    feed_mol = exhaust_tcs_mol + exhaust_stc_mol
    feed_tcs = exhaust_tcs_mol / feed_mol
    reflux_min = underwood_minimum_reflux(alpha, feed_tcs, DISTILL_PURITY)
    reflux = REFLUX_OVER_MINIMUM * reflux_min
    stages_op = gilliland_stages(stages, reflux, reflux_min)
    stage_count = math.ceil(stages_op - 1e-12)
    height_mm = stage_count * TRAY_SPACING_MM
    distillate_mol = feed_mol * (feed_tcs - (1.0 - DISTILL_PURITY)) / (
        DISTILL_PURITY - (1.0 - DISTILL_PURITY)
    )
    vapor_mol = distillate_mol * (reflux + 1.0)
    hours = siemens_plan(charge_kg)["hours"]
    vapor_mol_s = vapor_mol / (hours * 3600.0)
    rho_l = TCS_LIQUID_LB_FT3 * LB_FT3_TO_KG_M3
    rho_v = TCS_VAPOR_LB_FT3 * LB_FT3_TO_KG_M3
    velocity = souders_brown_k_m_s() * math.sqrt((rho_l - rho_v) / rho_v)
    volume_m3_s = vapor_mol_s * TCS_MOLAR_KG / rho_v
    area_m2 = volume_m3_s / velocity
    diameter_mm = math.sqrt(4.0 * area_m2 / math.pi) * 1000.0
    inner_mm = math.ceil(diameter_mm - 1e-9)
    return {
        "alpha": alpha,
        "stages_min": stages,
        "stages_operating": stages_op,
        "stage_count": stage_count,
        "height_mm": height_mm,
        "tcs_kg": tcs_kg,
        "tcs_fed_kg": fed_mol * TCS_MOLAR_KG,
        "feed_tcs": feed_tcs,
        "reflux_min": reflux_min,
        "reflux": reflux,
        "diameter_mm": diameter_mm,
        "inner_mm": inner_mm,
        "outer_mm": inner_mm + 2.0 * COLUMN_WALL_MM,
        "velocity_m_s": velocity,
        "rho_liquid": rho_l,
        "rho_vapor": rho_v,
        "hours": hours,
        "h2_mol_low": H2_TO_TCS_LOW * fed_mol,
        "h2_mol_high": H2_TO_TCS_HIGH * fed_mol,
        "tb_tcs_c": antoine_boiling_k(TCS_ANTOINE) - 273.15,
        "tb_stc_c": antoine_boiling_k(STC_ANTOINE) - 273.15,
    }


def cmp_rate_nm_min() -> float:
    rate_m_s = PRESTON_KP * CMP_PRESSURE_PA * CMP_SPEED_M_S
    return rate_m_s * 1.0e9 * 60.0


def reduction_energy(poly_kg: float) -> dict:
    moles = poly_kg / SI_MOLAR_KG
    enthalpy_kwh = moles * DH_REDUCTION_J_MOL / 3.6e6
    return {
        "enthalpy_kwh": enthalpy_kwh,
        "furnace_kwh": poly_kg * FURNACE_KWH_PER_KG,
        "quartz_kg": poly_kg * (60.084 / 28.085),
        "carbon_kg": poly_kg * (2.0 * 12.011 / 28.085),
    }


def heat_schedule() -> list[dict]:
    cycles, deposited, after = hfo2_cycles()
    return [
        {
            "step": "Carbothermic reduction",
            "temp_c": 2000,
            "time": "batch, until the charge is reduced",
            "why": "Silicon forms above about 1811 C. The electrode zone is held near 2000 C.",
        },
        {
            "step": "Trichlorosilane synthesis",
            "temp_c": 300,
            "time": "continuous fluidized bed",
            "why": "Si + 3 HCl -> SiHCl3. The published synthesis temperature is 300 C.",
        },
        {
            "step": "Siemens deposition",
            "temp_c": 1100,
            "time": "see the rod growth time",
            "why": "Rod at 1100 C, wall near 400 C. Above 1150 C the deposit grows dendrites.",
        },
        {
            "step": "Crystal pull",
            "temp_c": 1414,
            "time": "see the body pull time",
            "why": "Silicon melts at 1414 C. Quartz softens there, so the crucible sits in graphite.",
        },
        {
            "step": "Buried oxide",
            "temp_c": 1000,
            "time": f"{oxidation_minutes(1000, BOX_NM):.0f} min",
            "why": "25 nm dry oxide. 1000 C keeps the time near an hour and the 1 C sensitivity under 0.3 nm.",
        },
        {
            "step": "Bond anneal",
            "temp_c": 1000,
            "time": "2 h, nitrogen",
            "why": "Si(100) on oxide reaches grind strength only above about 1000 C. Done before the stack exists.",
        },
        {
            "step": "Pre-epitaxy hydrogen bake",
            "temp_c": 800,
            "time": "2 min, 1 to 10 Torr hydrogen",
            "why": "Native oxide leaves the seed. Used once, before any SiGe is grown. An 800 C bake after the stack would pass the Ge reflow limit.",
        },
        {
            "step": "Stack and source-drain epitaxy",
            "temp_c": 550,
            "time": (
                f"silicon sheets {epitaxy_plan()['silicon_min']:.0f} min at 0.5 nm/min; "
                f"SiGe gaps under {epitaxy_plan()['sige_min_max']:.0f} min"
            ),
            "why": "SiGe on features near 20 nm reflows above about 600 C. 550 C stays under that. SiGe itself is grown at 500 C.",
        },
        {
            "step": "SiGe release",
            "temp_c": 500,
            "time": "stopped when the gap is clear",
            "why": "HCl removes SiGe and leaves silicon. 500 C is the published selective-etch temperature for this stack.",
        },
        {
            "step": "Hafnium oxide ALD",
            "temp_c": 300,
            "time": f"{cycles} cycles",
            "why": f"0.088 nm/cycle. Deposit {deposited:.2f} nm so a 6 percent anneal shrink lands near {after:.2f} nm.",
        },
        {
            "step": "Hafnium oxide anneal",
            "temp_c": 550,
            "time": "60 s, nitrogen",
            "why": "Densifies the film. Above 600 C the interfacial oxide grows and the 0.9 nm electrical thickness is lost.",
        },
        {
            "step": "Low-k cure and every later heat",
            "temp_c": 400,
            "time": "cure of each dielectric level",
            "why": "Copper and the SiCOH dielectric are held at or below 400 C.",
        },
    ]


def build_text() -> str:
    crystal = crystal_plan()
    siemens = siemens_plan(crystal["charge_kg"])
    energy = reduction_energy(crystal["charge_kg"])
    selectivity, si_loss, blanket_min = release_silicon_loss_nm()
    cycles, deposited, after = hfo2_cycles()
    radiated = puller_radiated_kw(crystal["crucible_mm"])
    lines: list[str] = []
    w = lines.append
    w("Manufacturing, from quartz to the die")
    w("")
    w("Wafer and lot")
    w(f"  wafer diameter                 {WAFER_DIAMETER_MM:.0f} mm")
    w(f"  fields of {FIELD_X_MM:.0f} x {FIELD_Y_MM:.0f} mm on one wafer   {fields_on_wafer()}")
    w(f"  crystal body for 25 wafers     {crystal['body_mm']:.1f} mm, {crystal['mass_kg']:.2f} kg")
    w(f"  crucible diameter              {crystal['crucible_mm']:.0f} mm")
    w(f"  polysilicon charge             {crystal['charge_kg']:.2f} kg")
    w("")
    w("Raw silicon")
    w(f"  quartz for that charge         {energy['quartz_kg']:.2f} kg")
    w(f"  carbon for that charge         {energy['carbon_kg']:.2f} kg")
    w(f"  reaction enthalpy              {energy['enthalpy_kwh']:.1f} kWh")
    w(f"  furnace electricity at 12 kWh/kg  {energy['furnace_kwh']:.1f} kWh")
    w("  The electrode zone is near 2000 C. Silicon leaves the furnace above 1811 C.")
    w("")
    w("Siemens rods")
    w(f"  finished rod length            {siemens['length_m']:.2f} m at 50 mm diameter")
    w(f"  growth time at 3.4 um/min      {siemens['hours']:.0f} h")
    w(f"  radiation from the finished rod {siemens['radiated_kw']:.1f} kW")
    w("  The 3.4 um/min rate is a laboratory measurement at 1100 C. The reactor")
    w("  is designed to hold 1100 C on the rod and about 400 C on the wall.")
    w("")
    w("Crystal puller")
    w(f"  body pull at 1 mm/min          {crystal['body_minutes']:.0f} min")
    w(f"  melt-surface radiation         {radiated:.1f} kW")
    w(f"  heater sized at twice that     {2 * radiated:.1f} kW")
    w("  Argon atmosphere, 10 to 200 mbar. Crystal and crucible rotate in opposite directions.")
    w("")
    w("Heat treatments")
    for row in heat_schedule():
        w(f"  {row['temp_c']:4d} C  {row['step']}")
        w(f"           {row['time']}")
        w(f"           {row['why']}")
    w("")
    w("Oxidation time versus temperature, 25 nm dry oxide")
    for temp in (900, 950, 1000, 1050):
        w(f"  {temp} C   {oxidation_minutes(temp, BOX_NM):6.1f} min")
    w(f"  thickness move per 1 C at 1000 C    {oxidation_sensitivity_nm_per_c():.2f} nm")
    w("  Deal-Grove under-predicts oxide thinner than about 30 nm. The times above")
    w("  use the thin-oxide rate constants, not the 1965 thick-oxide table.")
    w("")
    w("Gate dielectric")
    w(f"  chemical oxide                 {SIO2_IL_NM:.1f} nm")
    w(f"  hafnium oxide cycles           {cycles}")
    w(f"  as deposited                   {deposited:.2f} nm")
    w(f"  after 6 percent shrink         {after:.2f} nm")
    eot = SIO2_IL_NM + after * 3.9 / 20.0
    w(f"  electrical thickness           {eot:.2f} nm")
    w("")
    w("SiGe release")
    w(f"  sacrificial composition        Si with {SIGE_GE*100:.0f} percent Ge")
    w(f"  blanket selectivity vs Si      {selectivity:.0f}")
    w(f"  silicon lost on a 22 nm ribbon {si_loss:.2f} nm, etched from both sides")
    w(f"  blanket time for that half-width {blanket_min:.1f} min")
    w("  The lateral rate is lower than the blanket rate, so the tool stops on")
    w("  a clearance measurement. The silicon loss follows the selectivity.")
    w("")
    w("Polish")
    w(f"  oxide removal at 20 kPa, 0.8 m/s   {cmp_rate_nm_min():.0f} nm/min")
    w("  Preston coefficient 1e-13 m^2/N. Bonding needs the surface under 1 nm RMS.")
    w("  Later polishes stop inside the 45 nm focus budget.")
    w("")
    distill = distillation_plan()
    w("Distillation, trichlorosilane from silicon tetrachloride")
    w(f"  Antoine boiling point, TCS     {distill['tb_tcs_c']:.1f} C")
    w(f"  Antoine boiling point, SiCl4   {distill['tb_stc_c']:.1f} C")
    w(f"  relative volatility at {DISTILL_TEMP_K:.1f} K   {distill['alpha']:.2f}")
    w(f"  Fenske stages at {DISTILL_PURITY*100:.1f} percent     {distill['stages_min']:.1f}")
    w(f"  Underwood minimum reflux         {distill['reflux_min']:.2f}")
    w(f"  operating reflux, 1.2 times that {distill['reflux']:.2f}")
    w(f"  Gilliland stages                 {distill['stages_operating']:.1f}, so {distill['stage_count']} stages")
    w(f"  shell height at {TRAY_SPACING_MM:.0f} mm trays     {distill['height_mm']:.0f} mm")
    w(f"  stoichiometric TCS for the charge {distill['tcs_kg']:.1f} kg")
    w(f"  TCS fed at 25 percent yield    {distill['tcs_fed_kg']:.1f} kg")
    w(f"  flood diameter                 {distill['diameter_mm']:.1f} mm, shell inner {distill['inner_mm']:.0f} mm")
    w(f"  hydrogen feed, H2/TCS 10 to 20 {distill['h2_mol_low']:.0f} to {distill['h2_mol_high']:.0f} mol")
    w("  Relative volatility is the ratio of the two Antoine vapor pressures.")
    w("  The pilot yield is 25 to 30 percent. The column uses 25 percent, the heavier feed.")
    w("  Of the fed trichlorosilane, 25 percent becomes silicon, 25 percent becomes silicon tetrachloride, and 50 percent leaves unreacted.")
    w("  The column runs during the Siemens growth, so the vapor load is the exhaust divided by that time.")
    w("  Liquid density is the CAMEO value at 68 F. Vapor density is the CAMEO value at 90 F.")
    w("  Diameter is the Souders-Brown flood diameter at 300 mm tray spacing.")
    epi = epitaxy_plan()
    w("")
    w("Stack epitaxy")
    w(f"  silicon, three sheets          {epi['silicon_nm']:.0f} nm")
    w(f"  silicon time at 0.5 nm/min     {epi['silicon_min']:.0f} min, silane, 550 C")
    w(f"  SiGe, two gaps                 {epi['sige_nm']:.0f} nm")
    w(f"  SiGe time at 5 nm/min          {epi['sige_min_max']:.0f} min upper bound, 500 C")
    w("  The silicon rate is the published silane rate at 550 C, approximately 0.5 nm/min.")
    w("  The SiGe rate is the published nanosheet rate above 5 nm/min at or below 500 C.")
    sd = source_drain_plan()
    w("")
    w("Source and drain")
    w(f"  length from the 45 nm pitch     {sd['length_nm']:.0f} nm")
    w(f"  NMOS width                      {sd['nmos_width_nm']:.0f} nm")
    w(f"  PMOS width                      {sd['pmos_width_nm']:.2f} nm")
    w("  Length is the 45 nm pitch minus the 14 nm gate minus two 5 nm spacers.")
    w("  The current model sets 200 ohm-um on NMOS and 250 ohm-um on PMOS.")
    w("  Those resistances set the doping. The epitaxy fills the 21 nm length.")
    w("  The published blanket rates are not a lateral fill rate, so the fill time stays with the tool.")
    w("")
    w("Machines added for the raw-material start")
    w("  submerged-arc furnace, trichlorosilane reactor, distillation column, Siemens reactor")
    w("  The earlier chip machines stay. The line is 26 machines, including the actinic inspector.")
    w("")
    w("Scanner envelope")
    w(f"  optical path                   {COLUMN_PATH_M:.0f} m, folded inside the vacuum vessel")
    w(f"  hydrogen column                {H2_PRESSURE_PA:.1f} Pa over {COLUMN_PATH_M:.0f} m")
    w(f"  air comparison                 {AIR_PRESSURE_PA:.1f} Pa of air for 99 percent over {COLUMN_PATH_M:.0f} m")
    w(f"  wafer stage speed              {SCAN_SPEED_M_S:.2f} m/s")
    w("  The source delivers 259 W at the flange, 13.5 nm, at most 3.3 mm^2 sr.")
    w("  Mirrors alone need 249 W. The hydrogen column takes 3.8 percent, so the flange sees 259 W.")
    w("  The collector is an ellipsoid. One focus is the plasma, the other is that flange.")
    w("  Geometry, collector heat, and the resist-blur sweep are in FINISH.txt.")
    w("  The actinic mask inspector is machine 26.")
    return "\n".join(lines) + "\n"


def main() -> None:
    text = build_text()
    OUTPUT.mkdir(exist_ok=True)
    path = OUTPUT / "MANUFACTURING.txt"
    path.write_text(text, encoding="utf-8")
    print(text, end="")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
