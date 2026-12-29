## How it works

This work-in-progress entropy microscope contains four enabled ring oscillators
with 5, 9, 17 and 33 inverter stages. Their outputs are connected directly to
`uo[0]` through `uo[3]`. The remaining dedicated outputs are zero and the
bidirectional pins are configured as inputs.

Sampling, source selection and randomness measurements are planned but not yet
implemented. The design has not yet been validated as a random number generator.

## How to test

Set `ui[7]` low to stop the rings and high to enable them. Observe `uo[0]`
through `uo[3]`; the rings may be too fast for the output circuitry or the
measurement equipment to resolve.

For RTL simulation, run `make -B` in the `test` directory with cocotb and
Icarus Verilog installed. The test checks that each modelled oscillator toggles;
simulation does not demonstrate physical jitter or entropy.

## External hardware

A suitable oscilloscope or logic analyzer can be used to observe the outputs,
subject to its bandwidth and the output circuitry's limitations.
