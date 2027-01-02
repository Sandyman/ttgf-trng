import cocotb
from cocotb.triggers import Timer


async def clock_cycle(dut, sources):
    dut.ro.value = sources
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(4, unit="ns")
    dut.clk.value = 0
    await Timer(5, unit="ns")


async def start_counter(dut, selector, sources):
    dut.clk.value = 0
    dut.sel.value = selector
    dut.ro.value = sources
    dut.rst_n.value = 1
    await Timer(1, unit="ns")
    dut.rst_n.value = 0
    await Timer(1, unit="ns")
    assert int(dut.count.value) == 0

    dut.rst_n.value = 1
    # A nonzero selector is detected during startup, pausing it for one cycle.
    for _ in range(6 if selector else 5):
        await clock_cycle(dut, sources)


@cocotb.test()
async def test_window_boundaries_and_reset(dut):
    # A high input at startup must not be counted as a rising edge.
    await start_counter(dut, selector=0, sources=1)

    for cycle in range(256):
        # The two-stage synchronizer makes the second edge visible on the
        # final measurement cycle.
        sources = int(cycle in (5, 253))
        await clock_cycle(dut, sources)
        if cycle < 255:
            assert int(dut.count.value) == 0, f"Output changed on cycle {cycle}"
    assert int(dut.count.value) == 2, "Final-cycle edge was not included"

    for _ in range(255):
        await clock_cycle(dut, 0)
        assert int(dut.count.value) == 2, "Output changed before the window ended"
    await clock_cycle(dut, 0)
    assert int(dut.count.value) == 0, "Empty window was not published"

    # Produce a nonzero result, then assert reset while the clock is stopped.
    for cycle in range(256):
        await clock_cycle(dut, int(cycle == 5))
    assert int(dut.count.value) == 1
    dut.rst_n.value = 0
    await Timer(1, unit="ns")
    assert int(dut.count.value) == 0, "Reset did not clear the stopped counter"


@cocotb.test()
async def test_each_selected_source(dut):
    for selector in range(4):
        await start_counter(dut, selector=selector, sources=0)

        for cycle in range(256):
            selected = (1 << selector) if cycle % 8 < 4 else 0
            other = (0b1111 ^ (1 << selector)) if cycle % 2 == 0 else 0
            await clock_cycle(dut, selected | other)

        assert int(dut.count.value) == 32, f"Wrong count for source {selector}"


@cocotb.test()
async def test_selector_change_restarts_window(dut):
    for elapsed in (40, 253):
        # Ring 1 stays high while ring 0 produces a known published count.
        await start_counter(dut, selector=0, sources=0b10)
        for cycle in range(256):
            sources = 0b10 | int(2 <= cycle % 8 < 6)
            await clock_cycle(dut, sources)
        assert int(dut.count.value) == 32

        # Include a switch whose detection coincides with the window boundary.
        for cycle in range(elapsed):
            sources = 0b10 | int(cycle % 8 < 4)
            await clock_cycle(dut, sources)
        dut.sel.value = 1
        for _ in range(3):
            await clock_cycle(dut, 0b10)
            assert int(dut.count.value) == 32

        # A high new source must not create an edge or publish a partial window.
        for _ in range(255):
            await clock_cycle(dut, 0b10)
            assert int(dut.count.value) == 32
        await clock_cycle(dut, 0b10)
        assert int(dut.count.value) == 0

        # Subsequent edges from the newly selected source are counted.
        for cycle in range(256):
            sources = 0b10 if 2 <= cycle % 8 < 6 else 0
            await clock_cycle(dut, sources)
        assert int(dut.count.value) == 32
