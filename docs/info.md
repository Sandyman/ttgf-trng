## How it works

This work-in-progress entropy microscope contains four ring oscillators with 5,
9, 17 and 33 inverter stages. `ui[2:0]` selects an individual ring using
values 0 through 3, their XOR using 4, or a deterministic 13-bit LFSR control
source using 5. Values 6 and 7 select constant zero and one, respectively.
`ui[7]` enables the rings; the control and constant sources run independently
of that enable.

The selected signal is sampled using `clk`. `ui[6:5]` selects one sample every
16, 256, 4,096 or 65,536 clocks, respectively. Eight samples are collected into
a byte with the oldest bit in bit 7. When `ui[4:3]` is 0, `uo[7:0]` shows the
latest byte. View 1 shows a frequency count, and views 2 and 3 show zero.
`uio[0]` toggles whenever a new raw byte is ready, regardless of the selected
view. `uio[1]` indicates whether a complete frequency window is available.
The sampler state resets on a clock edge, with reset release synchronized over
two clocks. The frequency path also uses asynchronous reset assertion. The
other bidirectional pins are configured as inputs.

When a source, sample-rate or ring-enable change is synchronized, the sampler
discards any partial byte and restarts the sampling interval. The previous byte
and `uio[0]` remain unchanged until eight fresh samples have been collected.
Hold settings stable while they synchronize: short changes may be missed, and
multi-bit changes are not necessarily observed atomically. Restarting sampling
does not guarantee that the rings have physically settled after being enabled.

For view 1, each ring is divided by 64 before its rising edges are counted
over 256 `clk` cycles. `ui[1:0]` selects the ring; `ui[2]` is ignored for
this view. With a stable source and no missed edges, the estimated ring
frequency is `count * clk_frequency / 4`. Counts are quantized, and the
system clock must be fast enough to sample both levels of the divided signal.
The frequency-valid indicator `uio[1]` is low after reset and after a
synchronized selector or ring-enable change, and high once a full window has
completed. The previous count remains visible while the indicator is low. The
indicator may remain high briefly before an input change is synchronized.
Allow the selector to settle before relying on the new count. After enabling a
ring, allow it and its divider to start, discard the window containing startup,
and wait for a subsequent complete window. The indicator does not establish
oscillator startup or physical timing.

Randomness measurements and health tests are not yet implemented. The design
has not yet been validated as a random number generator. The control source is
predictable and is intended for testing, not as a source of entropy.

## How to test

Apply reset across a rising clock edge, select a source and sample rate, and set
`ui[7]` high to enable the rings. In view 0, watch `uio[0]` for changes and
read the byte on `uo[7:0]`. Ignore `uio[0]` in the placeholder views; after
switching to view 0, let the selection settle, note the current `uio[0]`
level, and wait for its next toggle. After changing source, sample rate or ring
enable, also let the settings settle before noting `uio[0]`: it may toggle
before the change is detected.

For RTL simulation, run `make -B` in the `test` directory with cocotb and
Icarus Verilog installed. The tests check the modelled oscillators, sampling
and output behavior; simulation does not demonstrate physical jitter or entropy.

## External hardware

A controller or logic analyzer can observe the byte and VALID outputs, subject
to its timing and the output circuitry's limitations.
