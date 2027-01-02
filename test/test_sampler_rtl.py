import cocotb
from cocotb.triggers import Timer

from test_sampler import clock_cycle


@cocotb.test()
async def test_sampler(dut):
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 6
    dut.uio_in.value = 0

    # Disabled rings settle high; constant source 6 selects zero.
    await Timer(200, unit="ns")
    assert int(dut.user_project.out.value[0]) == 1
    await clock_cycle(dut)
    assert int(dut.user_project.smplr.sample_stage2.value) == 0, (
        "Reset did not clear the sampler"
    )

    dut.rst_n.value = 1
    dut.ui_in.value = 0
    await Timer(10, unit="ns")
    assert int(dut.user_project.smplr.sample_stage2.value) == 0, (
        "Output changed without a clock"
    )

    for _ in range(2):
        await clock_cycle(dut)
        assert int(dut.user_project.smplr.sample_stage2.value) == 0, (
            "Sampler left reset before the synchronized release"
        )

    await clock_cycle(dut)
    assert int(dut.user_project.smplr.sample_stage2.value) == 0, (
        "Sample arrived after only one edge"
    )
    await clock_cycle(dut)
    assert int(dut.user_project.smplr.sample_stage2.value) == 1, (
        "Sample did not arrive after two edges"
    )

    dut.ui_in.value = 6
    await Timer(10, unit="ns")
    assert int(dut.user_project.smplr.sample_stage2.value) == 1, (
        "Output changed when the source changed"
    )
    for cycle in range(3):
        await clock_cycle(dut)
        assert int(dut.user_project.smplr.sample_stage2.value) == 1, (
            f"New source arrived after only {cycle + 1} edges"
        )
    await clock_cycle(dut)
    assert int(dut.user_project.smplr.sample_stage2.value) == 0, (
        "New source did not arrive after four edges"
    )

    # Make the sampled output high before checking that reset is synchronous.
    dut.ui_in.value = 0
    await Timer(10, unit="ns")
    for _ in range(4):
        await clock_cycle(dut)
    assert int(dut.user_project.smplr.sample_stage2.value) == 1

    dut.rst_n.value = 0
    await Timer(10, unit="ns")
    assert int(dut.user_project.smplr.sample_stage2.value) == 1, (
        "Reset took effect without a clock"
    )
    await clock_cycle(dut)
    assert int(dut.user_project.smplr.sample_stage2.value) == 0, (
        "Clocked reset did not clear the sampler"
    )


@cocotb.test()
async def test_frequency_view_uses_divide_by_64(dut):
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 0x80 | (1 << 3)
    dut.uio_in.value = 0
    await Timer(200, unit="ns")
    await clock_cycle(dut)
    dut.rst_n.value = 1

    # The simulated five-stage ring has a 10 ns period, equal to clk.
    # After startup, each 256-clock window contains four divided edges.
    for _ in range(3 * 256 + 16):
        await clock_cycle(dut)
    assert int(dut.uo_out.value) == 4, "Frequency view did not count the divided ring"
