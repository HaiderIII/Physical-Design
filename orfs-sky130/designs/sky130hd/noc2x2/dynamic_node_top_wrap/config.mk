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

# Slow signals. After detailed routing the tool adds antenna diodes and plans those wires again.
# With CUGR, the default planner here, it found no room and drew long detours (550 um for 270 um):
# 3 to 9 signals too slow, after the last step that can repair them. A margin of 20 % alone, or
# diodes added earlier, did not help. With FastRoute: 0.
export GLOBAL_ROUTE_USE_CUGR = 0
export SLEW_MARGIN      = 20
export CAP_MARGIN       = 20
