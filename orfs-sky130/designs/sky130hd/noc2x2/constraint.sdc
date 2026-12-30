set clk_period 8.0
create_clock -name clk -period $clk_period [get_ports clk]
create_clock -name io_clk -period $clk_period
# The outside gets the clock as late as the registers inside the routers (about 0.9 ns).
set_clock_latency 0.9 [get_clocks {clk io_clk}]
# The outside world: its registers use 20 % of the period on each side.
set non_clock_inputs [all_inputs -no_clocks]
set_input_delay [expr { $clk_period * 0.2 }] -clock io_clk $non_clock_inputs
set_output_delay [expr { $clk_period * 0.2 }] -clock io_clk [all_outputs]
