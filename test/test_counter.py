import cocotb
from cocotb.triggers import Timer


async def clock_cycle(dut, sources):
    dut.ro.value = sources
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(4, unit="ns")
    dut.clk.value = 0
    await Timer(5, unit="ns")


async def start_counter(dut, selector, sources, ring_en=0):
    dut.clk.value = 0
    dut.sel.value = selector
    dut.ro.value = sources
    dut.ring_en.value = ring_en
    dut.rst_n.value = 1
    await Timer(1, unit="ns")
    dut.rst_n.value = 0
    await Timer(1, unit="ns")
    assert int(dut.count.value) == 0
    assert int(dut.valid.value) == 0

    dut.rst_n.value = 1
    # A nonzero selector or enable is detected during startup, pausing it.
    for _ in range(6 if selector or ring_en else 5):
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
            assert int(dut.valid.value) == 0, f"Valid asserted on cycle {cycle}"
    assert int(dut.count.value) == 2, "Final-cycle edge was not included"
    assert int(dut.valid.value) == 1, "First complete window was not marked valid"

    for _ in range(255):
        await clock_cycle(dut, 0)
        assert int(dut.count.value) == 2, "Output changed before the window ended"
        assert int(dut.valid.value) == 1, "Valid did not remain asserted"
    await clock_cycle(dut, 0)
    assert int(dut.count.value) == 0, "Empty window was not published"
    assert int(dut.valid.value) == 1, "Valid did not remain asserted"

    # Produce a nonzero result, then assert reset while the clock is stopped.
    for cycle in range(256):
        await clock_cycle(dut, int(cycle == 5))
    assert int(dut.count.value) == 1
    dut.rst_n.value = 0
    await Timer(1, unit="ns")
    assert int(dut.count.value) == 0, "Reset did not clear the stopped counter"
    assert int(dut.valid.value) == 0, "Reset did not clear valid"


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
        assert int(dut.valid.value) == 1

        # Include a switch whose detection coincides with the window boundary.
        for cycle in range(elapsed):
            sources = 0b10 | int(cycle % 8 < 4)
            await clock_cycle(dut, sources)
        dut.sel.value = 1
        for cycle in range(3):
            await clock_cycle(dut, 0b10)
            assert int(dut.count.value) == 32
            assert int(dut.valid.value) == int(cycle < 2)

        # A high new source must not create an edge or publish a partial window.
        for _ in range(255):
            await clock_cycle(dut, 0b10)
            assert int(dut.count.value) == 32
            assert int(dut.valid.value) == 0
        await clock_cycle(dut, 0b10)
        assert int(dut.count.value) == 0
        assert int(dut.valid.value) == 1

        # Subsequent edges from the newly selected source are counted.
        for cycle in range(256):
            sources = 0b10 if 2 <= cycle % 8 < 6 else 0
            await clock_cycle(dut, sources)
        assert int(dut.count.value) == 32


@cocotb.test()
async def test_ring_enable_change_restarts_window(dut):
    for initial_enable in (0, 1):
        for elapsed in (40, 253):
            await start_counter(dut, selector=0, sources=0, ring_en=initial_enable)
            for cycle in range(256):
                await clock_cycle(dut, int(2 <= cycle % 16 < 10))
            assert int(dut.count.value) == 16
            assert int(dut.valid.value) == 1

            # At 253 clocks the synchronized change is detected at the boundary.
            for cycle in range(elapsed):
                await clock_cycle(dut, int(cycle % 8 < 4))
            dut.ring_en.value = 1 - initial_enable
            for cycle in range(3):
                await clock_cycle(dut, 1)
                assert int(dut.count.value) == 16
                assert int(dut.valid.value) == int(cycle < 2)

            # A high source adds no false edge and the old count remains visible.
            for _ in range(255):
                await clock_cycle(dut, 1)
                assert int(dut.count.value) == 16
                assert int(dut.valid.value) == 0
            await clock_cycle(dut, 1)
            assert int(dut.count.value) == 0
            assert int(dut.valid.value) == 1
