set clk_period 8.0
create_clock -name clk -period $clk_period [get_ports clk]
create_clock -name io_clk -period $clk_period
# The clock needs about 0.9 ns to cross the tree of a router. The neighbour is the same router:
# its registers get the clock with the same delay, so io_clk, which stands for it, has it too.
set_clock_latency 0.9 [get_clocks {clk io_clk}]

# A signal leaves one router and enters the next in the same cycle: the cycle is shared.
# The output must be ready at half of it, the input may arrive a little later (55 %): the
# difference, 0.4 ns, is for the wire and the buffers between the two.
set_input_delay [expr { $clk_period * 0.55 }] -clock io_clk [all_inputs -no_clocks]
set_output_delay [expr { $clk_period * 0.5 }] -clock io_clk [all_outputs]
# The local port comes from the edge of the chip, where the outside takes 20 % of the cycle.
# 40 % leaves 1.6 ns for the wires of the top.
set_input_delay [expr { $clk_period * 0.4 }] -clock io_clk \
  [get_ports {dataIn_P[*] validIn_P yummyIn_P reset_in}]
