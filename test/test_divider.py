import cocotb
from cocotb.triggers import Timer


async def ring_edge(dut):
    dut.ring_clk.value = 1
    await Timer(5, unit="ns")
    dut.ring_clk.value = 0
    await Timer(5, unit="ns")


@cocotb.test()
async def test_divider_reset_and_frequency(dut):
    dut.ring_clk.value = 0
    dut.rst_n.value = 1
    await Timer(1, unit="ns")
    dut.rst_n.value = 0
    await Timer(1, unit="ns")
    assert int(dut.out.value) == 0, "Reset did not clear the stopped divider"

    for _ in range(3):
        await ring_edge(dut)
        assert int(dut.counter.value) == 0, "Counter advanced during reset"

    dut.rst_n.value = 1
    await Timer(10, unit="ns")
    assert int(dut.out.value) == 0, "Output changed while the ring was stopped"

    # The counter must remain reset until both release stages have advanced.
    for edge in (1, 2):
        await ring_edge(dut)
        assert int(dut.counter.value) == 0, f"Counter advanced on release edge {edge}"

    for edge in range(1, 33):
        await ring_edge(dut)
        assert int(dut.out.value) == (edge // 8) % 2, (
            f"Incorrect divided output after {edge} counting edges"
        )

    # Reset again while the clock is stopped and the output is high.
    for _ in range(8):
        await ring_edge(dut)
    assert int(dut.out.value) == 1
    dut.rst_n.value = 0
    await Timer(1, unit="ns")
    assert int(dut.out.value) == 0, "Reset did not clear a high output"

    dut.rst_n.value = 1
    await Timer(1, unit="ns")
    for edge in (1, 2):
        await ring_edge(dut)
        assert int(dut.counter.value) == 0, f"Counter advanced on release edge {edge}"
    for _ in range(8):
        await ring_edge(dut)
    assert int(dut.out.value) == 1, "Divider did not restart after reset"
