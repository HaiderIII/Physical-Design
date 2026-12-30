# 2x2 network: four copies of one hardened router. See designs/src/noc2x2/noc2x2.v.
# Paths under /designs are this repository, mounted by scripts/run_blocks.sh.
export PLATFORM         = sky130hd
export DESIGN_NICKNAME  = noc2x2
export DESIGN_NAME      = noc2x2
export BLOCKS           = dynamic_node_top_wrap

export VERILOG_FILES    = /designs/src/noc2x2/noc2x2.v \
                          $(DESIGN_HOME)/src/dynamic_node/dynamic_node.pickle.v
export SDC_FILE         = /designs/sky130hd/noc2x2/constraint.sdc

# Room for four routers (469.2 x 467.84 um), channels of about 140 um and a border of 120 um.
export DIE_AREA         = 0 0 1315.6 1324.64
export CORE_AREA        = 5.52 5.44 1310.08 1319.2
export MACRO_PLACEMENT_TCL = /designs/sky130hd/noc2x2/macros.tcl
export PLACE_DENSITY    = 0.30
