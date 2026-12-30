# The router, hardened alone. It becomes a macro of the network.
export PLATFORM         = sky130hd
export DESIGN_NICKNAME  = noc2x2_dynamic_node_top_wrap
export DESIGN_NAME      = dynamic_node_top_wrap

export VERILOG_FILES    = $(DESIGN_HOME)/src/dynamic_node/dynamic_node.pickle.v
export SDC_FILE         = /designs/sky130hd/noc2x2/dynamic_node_top_wrap/constraint.sdc

export DIE_AREA         = 0 0 469.2 467.84
export CORE_AREA        = 5.52 5.44 463.68 462.4
export PLACE_DENSITY    = 0.60

# met5 is left to the top: its power straps cross the block there.
export MAX_ROUTING_LAYER = met4
export PDN_TCL          = /designs/sky130hd/noc2x2/dynamic_node_top_wrap/pdn.tcl
export IO_CONSTRAINTS   = /designs/sky130hd/noc2x2/dynamic_node_top_wrap/io.tcl

# In the first chip, one small gate drove the long wire of an output (dataOut_S[42]): 2.04 ns to
# switch, 1.49 allowed. Ask the repair steps to keep 20 % below the limits.
export SLEW_MARGIN      = 20
export CAP_MARGIN       = 20
