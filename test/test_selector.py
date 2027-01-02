import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ReadOnly, Timer

from test_sampler import clock_cycle


@cocotb.test()
async def test_ring_selector(dut):
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Allow the disabled rings to settle and synchronous reset clock edges.
    await Timer(200, unit="ns")
    dut.rst_n.value = 1

    for source in range(8):
        # Bit 7 enables the rings; bits 2:0 select the source.
        dut.ui_in.value = 0x80 | source
        # Allow the selector synchronizer to observe the new value.
        await Timer(30, unit="ns")
        different_rings = 0
        seen_values = set()

        for _ in range(200):
            await Timer(1, unit="ns")
            # Read after all signal updates for this time step have settled.
            await ReadOnly()

            rings = int(dut.user_project.out.value)
            selected = int(dut.user_project.smplr.selected_source.value)
            if source < 4:
                expected = (rings >> source) & 1
            elif source == 4:
                expected = rings.bit_count() % 2
            elif source == 5:
                expected = int(dut.user_project.lfsr.value) & 1
            else:
                expected = source - 6
            assert selected == expected, f"Incorrect output for source {source}"

            if source < 6:
                seen_values.add(expected)

            if source < 4:
                # Track which rings differed from the selected ring at least once.
                different_rings |= rings ^ (0x0F if expected else 0)

        if source < 6:
            assert seen_values == {0, 1}, f"Source {source} did not toggle"

        if source < 4:
            other_rings = 0x0F ^ (1 << source)
            # A matching value alone could otherwise hide a wrongly wired selector.
            assert different_rings & other_rings == other_rings, (
                f"Source {source} did not differ from every other ring"
            )

        # Leave the read-only phase before changing inputs for the next source.
        await Timer(1, unit="ps")


@cocotb.test()
async def test_lfsr_sequence(dut):
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 6
    dut.uio_in.value = 0

    await Timer(10, unit="ns")
    await clock_cycle(dut)
    assert int(dut.user_project.lfsr.value) == 1, "Incorrect LFSR reset seed"

    dut.rst_n.value = 1
    await Timer(1, unit="ns")
    prefix = (0x1000, 0x0800, 0x0400, 0x0200, 0x0100, 0x0080, 0x0040,
              0x0020, 0x0010, 0x1008, 0x1804, 0x0C02, 0x1601, 0x1B00)
    seen = {1}
    for step in range(1, 8191):
        await clock_cycle(dut)
        state = int(dut.user_project.lfsr.value)
        if step <= len(prefix):
            assert state == prefix[step - 1], f"Incorrect LFSR state at step {step}"
        assert state != 0, f"LFSR reached zero at step {step}"
        assert state not in seen, f"LFSR repeated early at step {step}"
        seen.add(state)

    await clock_cycle(dut)
    assert int(dut.user_project.lfsr.value) == 1, "LFSR did not return to its seed"
    assert len(seen) == 8191

    await clock_cycle(dut)
    dut.rst_n.value = 0
    await Timer(1, unit="ns")
    await clock_cycle(dut)
    assert int(dut.user_project.lfsr.value) == 1, "Reset did not restore the seed"
