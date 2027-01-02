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
view. The sampler uses an active-low synchronous reset. The frequency path
also uses asynchronous reset assertion. The other bidirectional pins are
configured as inputs.

For view 1, each ring is divided by 64 before its rising edges are counted
over 256 `clk` cycles. `ui[1:0]` selects the ring; `ui[2]` is ignored for
this view. With a stable source and no missed edges, the estimated ring
frequency is `count * clk_frequency / 4`. Counts are quantized, and the
system clock must be fast enough to sample both levels of the divided signal.
This view has no separate valid indicator. After reset or enabling a ring,
allow the ring and divider to start and discard any partial measurement. A
selector change restarts the window after the selection is synchronized; the
previous count remains visible until a full new window has completed. Allow
the selector to settle before relying on the new count.

Randomness measurements and health tests are not yet implemented. The design
has not yet been validated as a random number generator. The control source is
predictable and is intended for testing, not as a source of entropy.

## How to test

Apply reset across a rising clock edge, select a source and sample rate, and set
`ui[7]` high to enable the rings. In view 0, watch `uio[0]` for changes and
read the byte on `uo[7:0]`. Ignore `uio[0]` in the placeholder views; after
switching to view 0, let the selection settle, note the current `uio[0]`
level, and wait for its next toggle. The design does not discard a partially
collected byte when settings change, so reset before collecting a fresh byte
with new settings.

For RTL simulation, run `make -B` in the `test` directory with cocotb and
Icarus Verilog installed. The tests check the modelled oscillators, sampling
and output behavior; simulation does not demonstrate physical jitter or entropy.

## External hardware

A controller or logic analyzer can observe the byte and VALID outputs, subject
to its timing and the output circuitry's limitations.
