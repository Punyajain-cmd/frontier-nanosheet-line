"""Checks for the cell library, arithmetic, die, package, factory, and optics."""

from __future__ import annotations

import random

from frontier import arithmetic, factory, interconnect, library, memory, optics, package, system


def test_library() -> None:
    cells = library.library()
    inv = cells["INV"]
    assert abs(inv.delay(4.0 * inv.input_capacitance) - library.fo4()) < 1e-15
    assert 1.1 < cells["NAND2"].logical_effort < 1.5
    assert cells["NAND3"].logical_effort > cells["NAND2"].logical_effort
    assert cells["NOR2"].logical_effort > cells["NAND2"].logical_effort
    assert library.stack_drive("n", 2) < library.stack_drive("n", 1)


def test_arithmetic() -> None:
    rng = random.Random(7)
    for bits in (8, 16, 32):
        for _ in range(200):
            a, b = rng.getrandbits(bits), rng.getrandbits(bits)
            assert arithmetic.kogge_stone_sum(a, b, bits) == a + b
    for _ in range(300):
        a, b = rng.getrandbits(8), rng.getrandbits(8)
        assert arithmetic.wallace_product(a, b, 8) == a * b
    assert arithmetic.wallace_product(255, 255, 8) == 255 * 255
    assert arithmetic.prefix_adder(32).delay < arithmetic.ripple_adder(32).delay


def test_system() -> None:
    d = system.die()
    assert d["power_w"] <= d["budget_w"] + 1e-9
    assert system.cycle_budget()["slack"] > 0
    assert memory.bank()["access"] < 1.0 / system.CLOCK_HZ
    assert d["m7_drop"] < d["rail_budget"]
    m1 = interconnect.repeater_plan(interconnect.LEVELS["M1"], 1e-3)
    m6 = interconnect.repeater_plan(interconnect.LEVELS["M6"], 1e-3)
    assert m6["delay"] < m1["delay"] < m1["unbuffered"]
    assert d["logic_area_used"] + d["memory"]["area"] <= d["area"]


def test_package_and_factory() -> None:
    d = system.die()
    th = package.thermal_plan(d["power_w"])
    assert th["junction_c"] < package.JUNCTION_LIMIT_C
    assert th["reynolds"] < 2300
    assert package.bump_plan(d["current"])["count"] == d["bumps"]
    assert factory.mask_count() == 22
    assert factory.poisson_yield(1.0, 0.5) < factory.murphy_yield(1.0, 0.5)
    plate = factory.plating(1e-6)
    assert 200 < plate["seconds"] < 350


def test_optics() -> None:
    period, peak = optics.best_period()
    assert 6.8 < period < 7.0
    assert 0.68 < peak < 0.78
    assert optics.reflectivity(period, 40, roughness_nm=0.5) < peak
    assert 0 < optics.focus_window()["half_range"] < 45e-9


if __name__ == "__main__":
    test_library()
    test_arithmetic()
    test_system()
    test_package_and_factory()
    test_optics()
    print("expansion checks passed")
