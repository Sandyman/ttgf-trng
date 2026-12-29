# SPDX-FileCopyrightText: © 2024 Tiny Tapeout
# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_ring_oscillators(dut):
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut._log.info("Waiting for disabled rings")

    # Give the disabled rings time to settle and synchronous reset clock edges.
    await Timer(200, unit="ns")
    assert int(dut.user_project.out.value) == 0x0F, "Disabled rings did not settle"

    dut._log.info("Disabled rings settled")

    dut.rst_n.value = 1
    dut.ui_in.value = 0x80  # Set ui_in[7] to enable the rings.

    dut._log.info("Rings enabled")

    await Timer(1, unit="ns")
    previous = int(dut.user_project.out.value)
    changed = 0

    dut._log.info("Simulation advanced after enabling")

    for _ in range(500):
        await Timer(1, unit="ns")
        current = int(dut.user_project.out.value)
        changed |= previous ^ current
        previous = current

    assert changed == 0x0F, f"Rings that toggled: {changed:04b}"
    dut._log.info("All four ring outputs toggled")
