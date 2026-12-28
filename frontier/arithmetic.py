"""Adders and multipliers assembled from the standard-cell library.

Each block has a bit-level model that is checked against integer arithmetic
and a timing model that sums the cell delays on its critical path.
"""

from __future__ import annotations

import math

from frontier.interconnect import LEVELS
from frontier.library import Block, compose, flip_flop, library, single, stage_delay


def xor2() -> Block:
    """XOR from four NAND2 gates. The path is three NAND2 delays."""
    nand = library()["NAND2"]
    path = stage_delay(nand, 2.0) + stage_delay(nand, 1.0) + stage_delay(nand, 1.0)
    return single("NAND2", 4, path)


def full_adder() -> Block:
    """Nine-NAND2 full adder. Carry-in to carry-out crosses two NAND2 gates."""
    nand = library()["NAND2"]
    carry = stage_delay(nand, 1.0) + stage_delay(nand, 2.0)
    return Block("FA", (("NAND2", 9),), carry)


def ripple_adder(bits: int) -> Block:
    fa = full_adder()
    x = xor2()
    # First propagate, then one carry hop per bit, then the last sum XOR.
    delay = fa.delay * bits + 2.0 * x.delay
    return compose(f"ripple{bits}", [(fa, bits)], delay)


def prefix_adder(bits: int) -> Block:
    """Kogge-Stone adder.

    Bit generate is one NAND2. Bit propagate is one XOR2.
    Each prefix cell computes G = G1 + P1 G0 and P = P1 P0.
    In NAND form that is three NAND2 and one inverter, two levels deep.
    """
    cells = library()
    nand = cells["NAND2"]
    x = xor2()
    levels = math.ceil(math.log2(bits))
    prefix_cells = sum(bits - (1 << level) for level in range(levels))
    node = Block("prefix", (("INV", 1), ("NAND2", 3)), stage_delay(nand, 1.0) + stage_delay(nand, 2.0))
    # Each level spans twice as many bit slices. The wire on that span loads
    # the second NAND2 of the prefix cell.
    slice_width = math.sqrt(node.area)
    tree = 0.0
    for level in range(levels):
        span = (1 << level) * slice_width
        wire = LEVELS["M3"].wire(span).capacitance()
        tree += stage_delay(nand, 1.0) + stage_delay(nand, 2.0, wire=wire)
    delay = x.delay + tree + x.delay
    return compose(
        f"kogge_stone{bits}",
        [(x, 2 * bits), (node, prefix_cells)],
        delay,
        {"NAND2": bits, "INV": bits},
    )


def kogge_stone_sum(a: int, b: int, bits: int) -> int:
    mask = (1 << bits) - 1
    a &= mask
    b &= mask
    g = a & b
    p = a ^ b
    prop0 = p
    shift = 1
    while shift < bits:
        g_low = (g << shift) & mask
        p_low = (p << shift) & mask
        # Positions below `shift` keep their own generate and propagate.
        keep = (1 << shift) - 1
        new_g = (g | (p & g_low)) & mask
        new_p = (p & p_low) | (p & keep)
        g, p = new_g, new_p
        shift <<= 1
    carry = (g << 1) & mask
    return ((prop0 ^ carry) & mask) | (((g >> (bits - 1)) & 1) << bits)


def wallace_levels(rows: int) -> tuple[int, int]:
    """Number of 3:2 reduction levels and the compressor count for a square multiplier."""
    levels = 0
    compressors = 0
    height = rows
    while height > 2:
        groups, rest = divmod(height, 3)
        compressors += groups * rows
        height = 2 * groups + rest
        levels += 1
    return levels, compressors


def multiplier(bits: int) -> Block:
    """Unsigned Wallace-tree multiplier.

    Partial products are NAND2 gates. Each reduction level is one full adder.
    The final sum is a Kogge-Stone adder of 2*bits.
    """
    nand = library()["NAND2"]
    fa = full_adder()
    x = xor2()
    levels, compressors = wallace_levels(bits)
    final = prefix_adder(2 * bits)
    # A compressor's slowest output is the sum, two XORs.
    delay = stage_delay(nand, 2.0) + levels * 2.0 * x.delay + final.delay
    return compose(
        f"mult{bits}",
        [(fa, compressors), (final, 1)],
        delay,
        {"NAND2": bits * bits},
    )


def wallace_product(a: int, b: int, bits: int) -> int:
    """Reduce partial products with carry-save adders, then one prefix add."""
    width = 2 * bits
    mask = (1 << width) - 1
    rows = [((a if (b >> i) & 1 else 0) << i) & mask for i in range(bits)]
    while len(rows) > 2:
        nxt = []
        while len(rows) >= 3:
            x, y, z = rows.pop(), rows.pop(), rows.pop()
            nxt.append((x ^ y ^ z) & mask)
            nxt.append((((x & y) | (x & z) | (y & z)) << 1) & mask)
        rows = nxt + rows
    return kogge_stone_sum(rows[0], rows[1], width) & mask


def mac_unit(operand_bits: int = 8, accumulator_bits: int = 24) -> Block:
    """One systolic multiply-accumulate cell.

    The product is registered, then accumulated. Registers hold the two
    operands, the product, and the accumulator. The critical path is the
    longer of the multiplier and the accumulator adder.
    """
    mult = multiplier(operand_bits)
    acc = prefix_adder(accumulator_bits)
    dff = flip_flop()
    registers = 2 * operand_bits + 2 * operand_bits + accumulator_bits
    delay = max(mult.delay, acc.delay)
    return compose("MAC", [(mult, 1), (acc, 1), (dff, registers)], delay)


def mac_registers(operand_bits: int = 8, accumulator_bits: int = 24) -> int:
    return 4 * operand_bits + accumulator_bits
