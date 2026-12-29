import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ReadOnly, Timer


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
        different_rings = 0
        seen_values = set()

        for _ in range(200):
            await Timer(1, unit="ns")
            # Read after all signal updates for this time step have settled.
            await ReadOnly()

            rings = int(dut.user_project.out.value)
            selected = int(dut.user_project.selected_ring.value)
            # Selections 4-7 currently use the default output of zero.
            expected = (rings >> source) & 1 if source < 4 else 0
            assert selected == expected, f"Incorrect output for source {source}"

            if source < 4:
                seen_values.add(expected)
                # Track which rings differed from the selected ring at least once.
                different_rings |= rings ^ (0x0F if expected else 0)

        if source < 4:
            other_rings = 0x0F ^ (1 << source)
            assert seen_values == {0, 1}, f"Source {source} did not toggle"
            # A matching value alone could otherwise hide a wrongly wired selector.
            assert different_rings & other_rings == other_rings, (
                f"Source {source} did not differ from every other ring"
            )

        # Leave the read-only phase before changing inputs for the next source.
        await Timer(1, unit="ps")
