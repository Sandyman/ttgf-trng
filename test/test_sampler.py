import cocotb
from cocotb.triggers import Timer


async def clock_cycle(dut):
    dut.clk.value = 1
    await Timer(5, unit="ns")
    dut.clk.value = 0
    await Timer(5, unit="ns")


async def release_sampler_reset(dut):
    dut.rst_n.value = 1
    await Timer(1, unit="ns")
    for _ in range(2):
        await clock_cycle(dut)
    if int(dut.ui_in.value) & 0x67:
        for _ in range(3):
            await clock_cycle(dut)


@cocotb.test()
async def test_valid_indicator(dut):
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 6
    dut.uio_in.value = 0

    await Timer(10, unit="ns")
    await clock_cycle(dut)
    assert int(dut.uio_oe.value[0]) == 1, "VALID pin is not enabled as an output"
    assert int(dut.uio_out.value[0]) == 0, "Reset did not clear VALID"

    dut.rst_n.value = 1
    await Timer(1, unit="ns")

    # Reset release and the nonzero selector take five clocks to settle.
    for cycle in range(1, 390):
        await clock_cycle(dut)
        expected = (max(0, cycle - 5) // 128) % 2
        assert int(dut.uio_out.value[0]) == expected, (
            f"Unexpected VALID value after {cycle} clocks"
        )

    # A synchronous reset clears a high VALID only on the next clock edge.
    dut.rst_n.value = 0
    await Timer(10, unit="ns")
    assert int(dut.uio_out.value[0]) == 1, "VALID changed before the reset edge"
    await clock_cycle(dut)
    assert int(dut.uio_out.value[0]) == 0, "Reset did not clear VALID"

    dut.rst_n.value = 1
    await Timer(1, unit="ns")
    for cycle in range(1, 134):
        await clock_cycle(dut)
        expected = int(cycle == 133)
        assert int(dut.uio_out.value[0]) == expected, (
            f"Unexpected VALID value {cycle} clocks after reset"
        )


@cocotb.test()
async def test_constant_sources(dut):
    dut.clk.value = 0
    dut.ena.value = 1
    dut.uio_in.value = 0

    for ring_enable in (0x00, 0x80):
        dut.rst_n.value = 0
        dut.ui_in.value = ring_enable | 7
        await Timer(200, unit="ns")
        await clock_cycle(dut)
        await release_sampler_reset(dut)

        # Switch at a byte boundary; each source settles before the next sample.
        for source, previous, expected, valid in (
            (7, 0x00, 0xFF, 1),
            (6, 0xFF, 0x00, 0),
        ):
            dut.ui_in.value = ring_enable | source
            await Timer(1, unit="ns")
            if source == 6:
                for _ in range(3):
                    await clock_cycle(dut)
                    assert int(dut.uo_out.value) == previous
                    assert int(dut.uio_out.value[0]) == 1 - valid
            for cycle in range(1, 129):
                await clock_cycle(dut)
                byte_complete = cycle == 128
                assert int(dut.uo_out.value) == (
                    expected if byte_complete else previous
                ), f"Incorrect byte for source {source} at clock {cycle}"
                assert int(dut.uio_out.value[0]) == (
                    valid if byte_complete else 1 - valid
                ), f"Incorrect VALID for source {source} at clock {cycle}"


@cocotb.test()
async def test_placeholder_views(dut):
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0

    # A disabled ring supplies ones, making the raw byte visibly nonzero.
    await Timer(200, unit="ns")
    await clock_cycle(dut)
    await release_sampler_reset(dut)
    for _ in range(128):
        await clock_cycle(dut)
    assert int(dut.uo_out.value) == 0xFF
    assert int(dut.uio_out.value[0]) == 1

    for view in (2, 3):
        # Source 6 supplies zeroes while this placeholder hides the raw byte.
        dut.ui_in.value = (view << 3) | 6
        # Allow the gate-level output mux to settle.
        await Timer(10, unit="ns")
        assert int(dut.uo_out.value) == 0, f"View {view} did not show zero"
        assert int(dut.uio_out.value[0]) == 1, "View switch changed VALID"

        for _ in range(3):
            await clock_cycle(dut)
            assert int(dut.uio_out.value[0]) == 1
        for cycle in range(1, 129):
            await clock_cycle(dut)
            assert int(dut.uo_out.value) == 0, f"View {view} exposed raw data"
            assert int(dut.uio_out.value[0]) == int(cycle < 128), (
                f"Unexpected VALID for view {view} after {cycle} clocks"
            )

        # Switching back reveals the byte collected while the view was hidden.
        dut.ui_in.value = 6
        await Timer(10, unit="ns")
        assert int(dut.uo_out.value) == 0, "Raw view did not show the new byte"
        assert int(dut.uio_out.value[0]) == 0, "View switch changed VALID"

        dut.ui_in.value = 0
        await Timer(1, unit="ns")
        for _ in range(3):
            await clock_cycle(dut)
            assert int(dut.uo_out.value) == 0
            assert int(dut.uio_out.value[0]) == 0
        for cycle in range(1, 129):
            await clock_cycle(dut)
            assert int(dut.uo_out.value) == (0xFF if cycle == 128 else 0), (
                f"Raw byte changed unexpectedly after {cycle} clocks"
            )
        assert int(dut.uio_out.value[0]) == 1


@cocotb.test()
async def test_frequency_view_with_disabled_rings(dut):
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0

    await Timer(200, unit="ns")
    await clock_cycle(dut)
    await release_sampler_reset(dut)
    for _ in range(128):
        await clock_cycle(dut)
    assert int(dut.uo_out.value) == 0xFF
    assert int(dut.uio_out.value[0]) == 1

    # With all rings disabled, the frequency view should report zero edges.
    dut.ui_in.value = 1 << 3
    await Timer(10, unit="ns")
    assert int(dut.uo_out.value) == 0
    for cycle in range(1, 257):
        await clock_cycle(dut)
        assert int(dut.uo_out.value) == 0, f"Unexpected count at clock {cycle}"
        assert int(dut.uio_out.value[0]) == (1 + cycle // 128) % 2

    dut.ui_in.value = 0
    await Timer(10, unit="ns")
    assert int(dut.uo_out.value) == 0xFF, "Raw view did not recover its byte"


@cocotb.test()
async def test_frequency_valid_output(dut):
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 1 << 3
    dut.uio_in.value = 0

    await Timer(200, unit="ns")
    await clock_cycle(dut)
    assert int(dut.uio_oe.value[1]) == 1, "Frequency-valid pin is not an output"
    assert int(dut.uio_out.value[1]) == 0, "Reset did not clear frequency-valid"

    dut.rst_n.value = 1
    for _ in range(300):
        await clock_cycle(dut)
    assert int(dut.uio_out.value[1]) == 1, "First window was not marked valid"

    dut.ui_in.value = (1 << 3) | 1
    for _ in range(6):
        await clock_cycle(dut)
    assert int(dut.uio_out.value[1]) == 0, "Selector change did not clear valid"

    for _ in range(270):
        await clock_cycle(dut)
    assert int(dut.uio_out.value[1]) == 1, "New window was not marked valid"

    dut.rst_n.value = 0
    await Timer(10, unit="ns")
    assert int(dut.uio_out.value[1]) == 0, "Reset did not clear frequency-valid"


@cocotb.test()
async def test_frequency_view_with_enabled_ring(dut):
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 0x80 | (1 << 3)
    dut.uio_in.value = 0

    await Timer(200, unit="ns")
    await clock_cycle(dut)
    dut.rst_n.value = 1
    for _ in range(3 * 256 + 16):
        await clock_cycle(dut)
    assert int(dut.uo_out.value) > 0, "Frequency view did not count the enabled ring"


@cocotb.test()
async def test_enabled_rings_advance(dut):
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0

    await Timer(200, unit="ns")
    await clock_cycle(dut)
    await release_sampler_reset(dut)

    for source in range(5):
        dut.ui_in.value = 0x80 | source
        await Timer(1, unit="ns")
        if source:
            for _ in range(3):
                await clock_cycle(dut)
        for _ in range(128):
            await clock_cycle(dut)
        assert int(dut.uio_out.value[0]) == (source + 1) % 2, (
            f"VALID did not toggle for source {source}"
        )
        assert dut.uo_out.value.is_resolvable, f"Unknown data for source {source}"


@cocotb.test()
async def test_control_source_bytes(dut):
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 5
    dut.uio_in.value = 0

    # The control source runs with the rings disabled and repeats after reset.
    for run in range(2):
        dut.rst_n.value = 0
        await Timer(10, unit="ns")
        await clock_cycle(dut)
        assert int(dut.uo_out.value) == 0, "Reset did not clear the data output"
        assert int(dut.uio_out.value[0]) == 0, "Reset did not clear VALID"

        await release_sampler_reset(dut)
        # The LFSR runs while reset and selector changes settle.
        for byte_index, expected in enumerate((0x3B, 0xC1, 0x72)):
            for _ in range(128):
                await clock_cycle(dut)
            actual = int(dut.uo_out.value)
            assert actual == expected, (
                f"Run {run}, byte {byte_index}: expected {expected:#04x}, "
                f"got {actual:#04x}"
            )
            assert int(dut.uio_out.value[0]) == (byte_index + 1) % 2
