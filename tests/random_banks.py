"""Write every vertex in shuffled order and read it back through the real interpolator."""
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
@cocotb.parametrize(write_period=[10, 14])
async def address_aliases(dut, write_period):
    rng = random.Random(3617)
    vertices = [(r, g, b) for r in range(17) for g in range(17) for b in range(17)]
    values = rng.sample(range(1 << 36), len(vertices))
    indices = list(range(len(vertices)))
    rng.shuffle(indices)
    dut.wr.value = 0
    dut.rgb.value = 0
    cocotb.start_soon(Clock(dut.wr_clk, write_period, unit="ns").start())
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    for i in indices:
        await FallingEdge(dut.wr_clk)
        r, g, b = vertices[i]
        dut.wr_r.value = r
        dut.wr_g.value = g
        dut.wr_b.value = b
        dut.wr_value.value = values[i]
        dut.wr.value = 1
    await FallingEdge(dut.wr_clk)
    dut.wr.value = 0
    rng.shuffle(indices)
    for n, i in enumerate(indices + indices[:6]):
        await FallingEdge(dut.clk)
        r, g, b = (min(255, x * 16) for x in vertices[i])
        dut.rgb.value = (r << 16) | (g << 8) | b
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if n >= 6:
            assert int(dut.component.value) == values[indices[n - 6]]
