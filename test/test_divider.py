import cocotb
from cocotb.triggers import Timer


async def ring_edge(dut):
    dut.ring_clk.value = 1
    await Timer(5, unit="ns")
    dut.ring_clk.value = 0
    await Timer(5, unit="ns")


async def release_divider(dut):
    dut.rst_n.value = 1
    await Timer(1, unit="ns")
    assert int(dut.divided.value) == 0x3F, "Divider changed while the ring was stopped"

    for edge in (1, 2):
        await ring_edge(dut)
        assert int(dut.divided.value) == 0x3F, f"Divider advanced on release edge {edge}"


@cocotb.test()
async def test_divider_reset_and_frequency(dut):
    dut.ring_clk.value = 0
    dut.rst_n.value = 1
    await Timer(1, unit="ns")
    dut.rst_n.value = 0
    await Timer(1, unit="ns")
    assert int(dut.divided.value) == 0x3F, "Reset did not preset the stopped divider"

    for _ in range(3):
        await ring_edge(dut)
        assert int(dut.divided.value) == 0x3F, "Divider advanced during reset"

    await release_divider(dut)

    # Each stage toggles on the preceding stage's rising edge.
    for edge in range(1, 161):
        await ring_edge(dut)
        expected = (0x3F - edge) & 0x3F
        assert int(dut.divided.value) == expected, f"Wrong stages after edge {edge}"
        assert int(dut.out.value) == (expected >> 5), f"Wrong output after edge {edge}"

    # The output is low here, so reset must preset it without another ring edge.
    assert int(dut.out.value) == 0
    dut.rst_n.value = 0
    await Timer(1, unit="ns")
    assert int(dut.divided.value) == 0x3F, "Reset did not preset the stopped divider"
    assert int(dut.out.value) == 1

    await release_divider(dut)
    for edge in range(1, 65):
        await ring_edge(dut)
        assert int(dut.out.value) == int(edge < 32 or edge == 64), (
            f"Wrong output after restart edge {edge}"
        )


@cocotb.test()
async def test_reset_while_ring_is_high(dut):
    dut.ring_clk.value = 0
    dut.rst_n.value = 0
    await Timer(1, unit="ns")
    await release_divider(dut)
    for _ in range(33):
        await ring_edge(dut)
    assert int(dut.out.value) == 0

    dut.ring_clk.value = 1
    await Timer(1, unit="ns")
    dut.rst_n.value = 0
    await Timer(1, unit="ns")
    assert int(dut.divided.value) == 0x3F, "Reset did not preset all stages"
    dut.ring_clk.value = 0
    await Timer(1, unit="ns")

    await release_divider(dut)
    for _ in range(32):
        await ring_edge(dut)
    assert int(dut.out.value) == 0, "Divider did not restart from its preset state"
