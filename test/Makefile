# Makefile
# See https://docs.cocotb.org/en/stable/quickstart.html for more info

# defaults
SIM ?= icarus
FST ?= -fst # Use more efficient FST format
TOPLEVEL_LANG ?= verilog
SRC_DIR = $(PWD)/../src
PROJECT_SOURCES = project.sv counter.sv divider.sv inverter.sv ring_osc.sv sampler.sv

ifneq ($(GATES),yes)

# RTL simulation:
SIM_BUILD				= sim_build/rtl
COMPILE_ARGS    += -DSIM
VERILOG_SOURCES += $(addprefix $(SRC_DIR)/,$(PROJECT_SOURCES))
COCOTB_TEST_MODULES = test,test_selector,test_sampler_rtl,test_sampler

else

# Gate level simulation:
SIM_BUILD				= sim_build/gl
PDK_VERILOG_DIR = $(PDK_ROOT)/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/verilog
DELAYED_CELL_MODELS = $(SIM_BUILD)/gf180mcu_fd_sc_mcu7t5v0_delayed.v
COMPILE_ARGS    += -DGL_TEST
COMPILE_ARGS    += -DFUNCTIONAL
COMPILE_ARGS    += -DUSE_POWER_PINS
COMPILE_ARGS    += -DSIM
COMPILE_ARGS    += -DUNIT_DELAY=\#1
VERILOG_SOURCES += $(PDK_VERILOG_DIR)/primitives.v
VERILOG_SOURCES += $(DELAYED_CELL_MODELS)

# this gets copied in by the GDS action workflow
VERILOG_SOURCES += $(PWD)/gate_level_netlist.v
COCOTB_TEST_MODULES = test_sampler

endif

# Allow sharing configuration between design and testbench via `include`:
COMPILE_ARGS 		+= -I$(SRC_DIR)

# Include the testbench sources:
VERILOG_SOURCES += $(PWD)/tb.v
TOPLEVEL = tb

# include cocotb's make rules to take care of the simulator setup
include $(shell cocotb-config --makefiles)/Makefile.sim

ifeq ($(GATES),yes)
$(DELAYED_CELL_MODELS): $(PDK_VERILOG_DIR)/gf180mcu_fd_sc_mcu7t5v0.v prepare_gate_models.py
	mkdir -p $(@D)
	$(PYTHON_BIN) prepare_gate_models.py "$<" "$@"
endif
