"""Checks that the design point stays inside the physical bounds we derived it from."""

from __future__ import annotations

import math

from frontier.circuit import CopperWire, logical_effort_units
from frontier.design import METAL_HALF_PITCH, VDD, build_nmos, size_p_over_n
from frontier.electrostatics import integrity, scale_length
from frontier.blur import sweep
from frontier.source import collected_fraction, collector_absorbed_power, rim_radius_m
from frontier.manufacture import distillation_plan, relative_volatility
from frontier.utilities import (
    coolant_flow_kg_s,
    outgas_throughput_pa_m3_s,
    pump_speed_m3_s,
    pump_speed_to_hold_m3_s,
    vessel_inner_area_m2,
    vessel_volume_m3,
)
from frontier.machine import (
    hydrogen_transmission,
    plasma_radius,
    pressure_for_transmission,
    pupil_etendue,
    scan_speed,
    transmission,
)
from frontier.euv import bragg_period, photon_energy_ev, photon_energy_j, photon_rate
from frontier.lithography import (
    ARF_IMMERSION,
    EUV_033,
    EUV_055,
    contrast,
    dipole_for_pitch,
    edge_placement,
    half_pitch_k1,
    image_slope,
)
from frontier.sram import high_density_cell, noise_margin


def test_scale_length_and_swing() -> None:
    info = integrity(5e-9, 0.9e-9, 14e-9, vds=0.70)
    lam = scale_length(5e-9, 0.9e-9)
    assert 6e-9 < lam < 15e-9, lam
    assert 60.0 < info.swing_mv_per_decade < 80.0, info.swing_mv_per_decade
    assert 0.0 < info.dibl_v_per_v < 0.12, info.dibl_v_per_v
    # A thinner sheet must be electrostatically better.
    thin = integrity(4e-9, 0.9e-9, 14e-9, vds=0.70)
    thick = integrity(7e-9, 0.9e-9, 14e-9, vds=0.70)
    assert thin.swing_mv_per_decade < info.swing_mv_per_decade < thick.swing_mv_per_decade
    assert thin.dibl_v_per_v < thick.dibl_v_per_v


def test_current_and_delay() -> None:
    nmos = build_nmos()
    ion = nmos.current_per_width(VDD, VDD)
    ioff = nmos.current_per_width(0.0, VDD)
    # 1 A/m = 1 uA/um. Frontier NMOS drive is hundreds of uA/um to ~2 mA/um.
    assert 400.0 < ion < 2500.0, ion
    assert math.isclose(ioff, 0.01, rel_tol=0.05), ioff
    assert ion / ioff > 1e4

    gate, ratio = size_p_over_n(nmos, VDD)
    assert 1.0 < ratio < 3.5, ratio
    fall, rise, avg = gate.average_current_delay(gate.load(4.0))
    assert 0.5e-12 < avg < 20e-12, avg
    assert abs(fall - rise) / avg < 0.15, (fall, rise)
    tau, p = logical_effort_units(
        gate.average_current_delay(gate.load(1.0))[2],
        avg,
    )
    assert tau > 0 and p > 0


def test_wire_and_lithography() -> None:
    wire = CopperWire(length=1e-6)
    # Size effect must raise copper well above the bulk 1.68 uohm.cm.
    assert wire.resistivity() > 5e-8
    assert wire.capacitance() > 0
    assert wire.elmore_delay() > 0

    k1_euv = half_pitch_k1(METAL_HALF_PITCH, EUV_033)
    k1_high = half_pitch_k1(METAL_HALF_PITCH, EUV_055)
    k1_arf = half_pitch_k1(METAL_HALF_PITCH, ARF_IMMERSION)
    assert 0.20 < k1_euv < 0.35
    assert k1_high > k1_euv
    assert k1_arf < 0.15

    # A relaxed pitch that every EUV pupil can pass should out-contrast the metal cliff.
    relaxed = contrast(80e-9, EUV_033)
    tight = contrast(2.0 * METAL_HALF_PITCH, EUV_033)
    assert relaxed > 0.5
    assert tight < relaxed


def test_edge_and_sense() -> None:
    relaxed = image_slope(80e-9, EUV_033)
    tight = image_slope(22e-9, EUV_033)
    aimed = image_slope(22e-9, EUV_033, source=dipole_for_pitch(22e-9, EUV_033))
    assert relaxed["nils"] > 1.0
    assert tight["nils"] < 0.05
    assert aimed["nils"] > 0.5
    assert edge_placement(11e-9, aimed["nils"], 0.1) < 11e-9
    assert math.isclose(photon_rate(photon_energy_j()), 1.0)

    from frontier.circuit import size_p_over_n
    from frontier.design import VDD, build_nmos
    from frontier.sense import latch, size_latch

    nmos = build_nmos()
    gate, ratio = size_p_over_n(nmos, VDD)
    small = latch(gate.nmos, gate.pmos, VDD, 0.10)
    wide = size_latch(gate.nmos, gate.pmos, VDD, 0.10, ratio)
    assert wide["passes"]
    assert wide["sigma_offset"] < small["sigma_offset"]
    assert wide["decide"] > 0
    short = integrity(5e-9, 0.9e-9, 12e-9)
    long = integrity(5e-9, 0.9e-9, 16e-9)
    assert short.swing_mv_per_decade > long.swing_mv_per_decade


def test_sram_and_dipole() -> None:
    cell = high_density_cell(0.70)
    trip = cell.trip(wordline_on=False)
    assert cell.read_bump() < trip
    assert cell.write_level() < trip
    hold = noise_margin(cell.transfer(samples=31, wordline_on=False))
    read = noise_margin(cell.transfer(samples=31, wordline_on=True))
    assert hold > read > 0.05, (hold, read)

    pitch = 22e-9
    aimed = dipole_for_pitch(pitch, EUV_033)
    assert contrast(pitch, EUV_033) < 0.05
    assert contrast(pitch, EUV_033, source=aimed) > 0.4
    assert 85.0 < photon_energy_ev() < 100.0
    assert 6.5e-9 < bragg_period() < 7.0e-9


def test_machine_column() -> None:
    # The Banine anchor: 30% lost over 2 m at 10 mbar.
    assert math.isclose(transmission(2.0, 1000.0), 0.70, rel_tol=1e-6)
    assert transmission(5.0, 101325.0) < 1e-10
    assert math.isclose(pressure_for_transmission(2.0, 0.70), 1000.0, rel_tol=1e-9)
    wide = plasma_radius(3.3e-6, math.radians(30.0))
    narrow = plasma_radius(3.3e-6, math.radians(70.0))
    assert narrow < wide
    assert 1e-4 < narrow < 2e-3
    g = pupil_etendue(26e-3 * 0.4e-3, 0.33)
    assert 1e-6 < g < 5e-6
    speed = scan_speed(3.5, 26e-3, 300.0)
    assert 0.2 < speed < 1.0
    # Published hydrogen anchor: 0.0078 /m at 5 Pa, about 4% loss over 5 m.
    t_h2 = hydrogen_transmission(5.0, 5.0)
    assert 0.95 < t_h2 < 0.97
    # Atmosphere stays opaque on the air anchor. Hydrogen at 5 Pa does not.
    assert transmission(5.0, 101325.0) < 1e-10
    assert t_h2 > 0.95


def test_source_and_edge() -> None:
    assert math.isclose(collected_fraction(), 0.75, rel_tol=1e-9)
    rim = rim_radius_m()
    assert 0.10 < rim < 0.16
    assert collector_absorbed_power(248.7) > 100.0
    rows = sweep((0.0, 3.0))
    assert rows[0]["nils"] > 2.0
    assert rows[1]["nils"] < rows[0]["nils"]
    assert rows[0]["space_left_nm"] > 0
    assert 0.8 < vessel_volume_m3() < 1.0
    assert pump_speed_m3_s(11.3, 600) > pump_speed_m3_s(11.3, 1800)
    assert 0.2 < coolant_flow_kg_s(117.0) * 60 < 0.5
    assert 5.0 < vessel_inner_area_m2() < 7.0
    assert pump_speed_to_hold_m3_s(5.0) < 0.001
    assert outgas_throughput_pa_m3_s() > 0
    distill = distillation_plan()
    assert 2.2 < relative_volatility() < 2.7
    assert 14.0 < distill["stages_min"] < 17.0
    assert distill["stages_operating"] > distill["stages_min"]
    assert distill["tcs_fed_kg"] > distill["tcs_kg"]
    assert 10.0 < distill["diameter_mm"] < 40.0
    assert distill["inner_mm"] >= distill["diameter_mm"]
    assert distill["height_mm"] >= 4500.0
    from frontier.manufacture import epitaxy_plan

    epi = epitaxy_plan()
    assert epi["silicon_min"] == 30.0
    assert epi["sige_min_max"] == 4.0
    from frontier.manufacture import source_drain_plan

    sd = source_drain_plan()
    assert sd["length_nm"] == 21.0


if __name__ == "__main__":
    test_scale_length_and_swing()
    test_current_and_delay()
    test_wire_and_lithography()
    test_sram_and_dipole()
    test_edge_and_sense()
    test_machine_column()
    test_source_and_edge()
    print("physics checks passed")
