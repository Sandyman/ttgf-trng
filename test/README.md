# Sample testbench for a Tiny Tapeout project

This is a sample testbench for a Tiny Tapeout project. It uses [cocotb](https://docs.cocotb.org/en/stable/) to drive the DUT and check the outputs.
See below to get started or for more information, check the [website](https://tinytapeout.com/hdl/testing/).

## Setting up

1. Edit [Makefile](Makefile) and modify `PROJECT_SOURCES` to point to your Verilog files.
2. Edit [tb.v](tb.v) and replace `tt_um_example` with your module name.

## How to run

To run the RTL simulation:

```sh
make -B
```

The RTL run checks the ring oscillators, selector, LFSR and sampler using
internal signals. These checks do not run against the synthesized gate-level
netlist. The tests in `test_sampler.py` check the byte and VALID output pins
against both RTL and gate-level designs, including the control source and
enabled rings. It also checks the frequency view with rings enabled and disabled
and its valid output.

To test the standalone divider, including reset and its divide-by-64 output:

```sh
make -B -f Makefile.divider
python -m cocotb_tools.check_results divider_results.xml
```

The divider test also runs in the RTL test workflow. It checks ripple-stage
sequencing, reset and restart, not whether the divider meets timing at the
physical ring frequency.

To test the standalone frequency counter:

```sh
make -B -f Makefile.counter
python -m cocotb_tools.check_results counter_results.xml
```

The counter test checks reset, startup, selector and ring-enable changes,
fixed-window counts and the frequency-valid indicator. It does not check
physical timing.

To test the standalone sampler, including source, sample-rate and ring-enable changes:

```sh
make -B -f Makefile.sampler
python -m cocotb_tools.check_results sampler_results.xml
```

These tests drive the sampler inputs directly and check that settings changes
discard partial bytes and restart the sampling interval.

To run gatelevel simulation, first harden your project and copy `../runs/wokwi/results/final/verilog/gl/{your_module_name}.v` to `gate_level_netlist.v`.

Then run:

```sh
make -B GATES=yes
```

The gate-level build creates a temporary copy of the GF180 cell models under
`sim_build/gl`, adding a 1 ns delay to the functional inverter models so the
ring oscillators can advance in simulation. The installed PDK is unchanged.
These artificial delays do not model silicon timing or randomness. `PDK_ROOT`
must point to the installed PDK, including when running locally.

If you wish to save the waveform in VCD format instead of FST format, edit tb.v to use `$dumpfile("tb.vcd");` and then run:

```sh
make -B FST=
```

This will generate `tb.vcd` instead of `tb.fst`.

## How to view the waveform file

Using GTKWave

```sh
gtkwave tb.fst tb.gtkw
```

Using Surfer

```sh
surfer tb.fst
```
