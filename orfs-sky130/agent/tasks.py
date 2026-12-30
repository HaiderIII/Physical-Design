"""The fixed tasks. The hashes were computed in the pinned image on 2026-12-29."""
from agent.models import Task

GCD = Task(design="gcd", platform="sky130hd", clock_ns=2.5, inputs={
    "rtl": "d3263310943af87a862e2a02990a763e15266aeabb1fdab6f57b0dab9145f4e5",
    "config": "30144ed21f0b23baafd9019db70dfbcb0a843f92e765192c6ecbe51d2763e29f",
    "pdk": "2e41d55f521abf694fa88913410b8a2e542e894764740f1e1a92af89e78d6b9d",
    "sdc": "b2cf9e5f5df46d7d7b8e599fa9b71e2a50359fcd9ef4906a63136658b3207cad",
})

# designs/sky130hd/gcd/constraint.sdc of ORFS (BSD-3-Clause). The input and output delays are
# a share of the period, so they follow the clock.
GCD_SDC = """current_design gcd

set clk_name core_clock
set clk_port_name clk
set clk_period {clock}
set clk_io_pct 0.2

set clk_port [get_ports $clk_port_name]

create_clock -name $clk_name -period $clk_period $clk_port
set clk_io_name vclk_$clk_name
create_clock -name $clk_io_name -period $clk_period
set_clock_latency 0.290 [get_clocks $clk_name]
set_clock_latency 0.290 [get_clocks $clk_io_name]

set non_clock_inputs [all_inputs -no_clocks]

set_input_delay [expr { $clk_period * $clk_io_pct }] -clock $clk_io_name $non_clock_inputs
set_output_delay [expr { $clk_period * $clk_io_pct }] -clock $clk_io_name [all_outputs]
"""
GCD_SPEED = Task(design="gcd", platform="sky130hd", goal="speed", sdc_template=GCD_SDC,
                 inputs={name: value for name, value in GCD.inputs.items() if name != "sdc"})

# designs/sky130hd/riscv32i/constraint.sdc of ORFS (BSD-3-Clause), kept as published, mistake
# included: "lappend $non_clock_inputs" leaves the list empty, so no input gets a delay.
RISCV32I_SDC = """set clk_name clk
set clk_port_name clk
set clk_period {clock}
set clk_io_pct 0.2

set clk_port [get_ports $clk_port_name]

create_clock -name $clk_name -period $clk_period $clk_port
set clk_io_name vclk_$clk_name
create_clock -name $clk_io_name -period $clk_period
set_clock_latency 0.775 [get_clocks $clk_name]
set_clock_latency 0.775 [get_clocks $clk_io_name]

set non_clock_inputs [list]
foreach input [all_inputs] {
  if { $clk_port != $input } {
    lappend $non_clock_inputs $input
  }
}

set_input_delay [expr { $clk_period * $clk_io_pct }] -clock $clk_io_name $non_clock_inputs
set_output_delay [expr { $clk_period * $clk_io_pct }] -clock $clk_io_name [all_outputs]
"""
RISCV32I_SPEED = Task(design="riscv32i", platform="sky130hd", goal="speed", sdc_template=RISCV32I_SDC, timeout_s=3600.0, inputs={
    "rtl": "b546889890e612f0331b78f7cb113d5e912570dfb64a6d247751464a677220ed",
    "config": "8c3edf023c87092bebbc5453dfd5c9229addce039ee7cbc6b823fecd9e688ded",
    "pdk": GCD.inputs["pdk"],
})

# designs/sky130hd/ibex/constraint.sdc of ORFS (BSD-3-Clause). Its sources are in designs/src/ibex_sv, and it has
# its own fastroute.tcl: scripts/run_orfs.sh hashes both.
IBEX_SDC = """current_design ibex_core

set clk_name core_clock
set clk_port_name clk_i
set clk_period {clock}
set clk_io_pct 0.2

set clk_port [get_ports $clk_port_name]

create_clock -name $clk_name -period $clk_period $clk_port
set clk_io_name vclk_$clk_name
create_clock -name $clk_io_name -period $clk_period
set_clock_latency 1.095 [get_clocks $clk_name]
set_clock_latency 1.095 [get_clocks $clk_io_name]

set non_clock_inputs [all_inputs -no_clocks]

set_input_delay [expr { $clk_period * $clk_io_pct }] -clock $clk_io_name $non_clock_inputs
set_output_delay [expr { $clk_period * $clk_io_pct }] -clock $clk_io_name [all_outputs]
"""
IBEX_SPEED = Task(design="ibex", platform="sky130hd", goal="speed", sdc_template=IBEX_SDC, timeout_s=10800.0, inputs={
    "rtl": "7251d6d5cc63eb54bb699800587063f1db30fb1314cb262986b83f1c53dc2408",
    "config": "5ecadeb74fae3b12fbbad0847947d7e84c938ade39dc874c40fc1e7fdaa4b3c4",
    "pdk": GCD.inputs["pdk"],
})
TASKS = {"gcd": GCD, "gcd-speed": GCD_SPEED, "riscv32i-speed": RISCV32I_SPEED, "ibex-speed": IBEX_SPEED}
