import cocotb
from cocotb.triggers import Timer


async def clock_cycle(dut):
    dut.clk.value = 1
    await Timer(5, unit="ns")
    dut.clk.value = 0
    await Timer(5, unit="ns")


@cocotb.test()
async def test_sampler(dut):
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 4
    dut.uio_in.value = 0

    # Disabled rings settle high; the reserved source 4 selects zero.
    await Timer(200, unit="ns")
    assert int(dut.uo_out.value[0]) == 1
    await clock_cycle(dut)
    assert int(dut.uo_out.value[4]) == 0, "Reset did not clear the sampler"

    dut.rst_n.value = 1
    dut.ui_in.value = 0
    await Timer(10, unit="ns")
    assert int(dut.uo_out.value[4]) == 0, "Output changed without a clock"

    await clock_cycle(dut)
    assert int(dut.uo_out.value[4]) == 0, "Sample arrived after only one edge"
    await clock_cycle(dut)
    assert int(dut.uo_out.value[4]) == 1, "Sample did not arrive after two edges"

    dut.ui_in.value = 4
    await Timer(10, unit="ns")
    assert int(dut.uo_out.value[4]) == 1, "Output changed when the source changed"
    await clock_cycle(dut)
    assert int(dut.uo_out.value[4]) == 1, "New source arrived after only one edge"
    await clock_cycle(dut)
    assert int(dut.uo_out.value[4]) == 0, "New source did not arrive after two edges"

    # Make the sampled output high before checking that reset is synchronous.
    dut.ui_in.value = 0
    await Timer(10, unit="ns")
    await clock_cycle(dut)
    await clock_cycle(dut)
    assert int(dut.uo_out.value[4]) == 1

    dut.rst_n.value = 0
    await Timer(10, unit="ns")
    assert int(dut.uo_out.value[4]) == 1, "Reset took effect without a clock"
    await clock_cycle(dut)
    assert int(dut.uo_out.value[4]) == 0, "Clocked reset did not clear the sampler"
