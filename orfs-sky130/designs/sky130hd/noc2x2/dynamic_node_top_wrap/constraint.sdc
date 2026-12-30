set clk_period 5.0
create_clock -name clk -period $clk_period [get_ports clk]
create_clock -name io_clk -period $clk_period
# A signal leaves one router and enters the next in the same cycle: the cycle is shared.
# Half of it belongs to the neighbour (its logic and the wire between the two).
set non_clock_inputs [all_inputs -no_clocks]
set_input_delay [expr { $clk_period * 0.5 }] -clock io_clk $non_clock_inputs
set_output_delay [expr { $clk_period * 0.5 }] -clock io_clk [all_outputs]
