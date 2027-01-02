import cocotb
from cocotb.triggers import Timer


async def clock_cycle(dut):
    dut.clk.value = 1
    await Timer(5, unit="ns")
    dut.clk.value = 0
    await Timer(5, unit="ns")


async def start_sampler(dut, rings, ring_en=0):
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.ring_en.value = ring_en
    dut.rings.value = rings
    dut.lfsr.value = 0
    dut.source_sel.value = 0
    dut.rate_div.value = 0
    await Timer(1, unit="ns")
    await clock_cycle(dut)
    assert int(dut.sample.value) == 0
    assert int(dut.valid.value) == 0

    dut.rst_n.value = 1
    for _ in range(2):
        await clock_cycle(dut)
    if ring_en:
        for _ in range(3):
            await clock_cycle(dut)


@cocotb.test()
async def test_sampled_bytes_with_stable_settings(dut):
    await start_sampler(dut, rings=0)

    previous = 0
    for byte_index, expected in enumerate((0xB2, 0x4D)):
        for bit_index in range(7, -1, -1):
            dut.rings.value = (expected >> bit_index) & 1
            for cycle in range(1, 17):
                await clock_cycle(dut)
                complete = bit_index == 0 and cycle == 16
                assert int(dut.sample.value) == (expected if complete else previous)
                assert int(dut.valid.value) == (byte_index + int(complete)) % 2
        previous = expected


@cocotb.test()
async def test_source_change_discards_partial_byte(dut):
    for elapsed in (112, 125):
        await start_sampler(dut, rings=0b0001)
        for _ in range(128):
            await clock_cycle(dut)
        assert int(dut.sample.value) == 0xFF
        assert int(dut.valid.value) == 1

        for _ in range(elapsed):
            await clock_cycle(dut)
        dut.source_sel.value = 1
        for _ in range(3 + 127):
            await clock_cycle(dut)
            assert int(dut.sample.value) == 0xFF
            assert int(dut.valid.value) == 1
        await clock_cycle(dut)
        assert int(dut.sample.value) == 0
        assert int(dut.valid.value) == 0


@cocotb.test()
async def test_ring_enable_change_discards_partial_byte(dut):
    for initial_enable in (0, 1):
        for elapsed in (112, 125):
            await start_sampler(dut, rings=0b0001, ring_en=initial_enable)
            for _ in range(128 + elapsed):
                await clock_cycle(dut)
            assert int(dut.sample.value) == 0xFF
            assert int(dut.valid.value) == 1

            dut.ring_en.value = 1 - initial_enable
            dut.rings.value = 0
            for _ in range(3 + 127):
                await clock_cycle(dut)
                assert int(dut.sample.value) == 0xFF
                assert int(dut.valid.value) == 1
            await clock_cycle(dut)
            assert int(dut.sample.value) == 0
            assert int(dut.valid.value) == 0


@cocotb.test()
async def test_rate_change_discards_partial_byte(dut):
    await start_sampler(dut, rings=0b0001)
    for _ in range(128 + 112):
        await clock_cycle(dut)
    assert int(dut.sample.value) == 0xFF
    assert int(dut.valid.value) == 1

    dut.rate_div.value = 1
    dut.rings.value = 0
    for _ in range(3 + 8 * 256 - 1):
        await clock_cycle(dut)
        assert int(dut.sample.value) == 0xFF
        assert int(dut.valid.value) == 1
    await clock_cycle(dut)
    assert int(dut.sample.value) == 0
    assert int(dut.valid.value) == 0


@cocotb.test()
async def test_repeated_settings_changes_restart_collection(dut):
    await start_sampler(dut, rings=0b0001)
    for _ in range(128):
        await clock_cycle(dut)
    assert int(dut.sample.value) == 0xFF
    assert int(dut.valid.value) == 1

    dut.source_sel.value = 1
    dut.rate_div.value = 1
    for _ in range(3 + 500):
        await clock_cycle(dut)
        assert int(dut.sample.value) == 0xFF
        assert int(dut.valid.value) == 1

    dut.rate_div.value = 0
    for _ in range(3 + 127):
        await clock_cycle(dut)
        assert int(dut.sample.value) == 0xFF
        assert int(dut.valid.value) == 1
    await clock_cycle(dut)
    assert int(dut.sample.value) == 0
    assert int(dut.valid.value) == 0
