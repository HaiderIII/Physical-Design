# Shortest clock a finished chip really meets: same layout, same wires, only the clock changes.
# Input and output delays are 20 % of the period, as in the published SDC files. Called by real_limit.sh.
set r /runs/results/sky130hd/$::env(DESIGN)/$::env(VARIANT)
read_liberty /OpenROAD-flow-scripts/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_db $r/6_final.odb
set f [open $r/6_final.sdc]; set txt [read $f]; close $f
regexp {create_clock -name \S+ -period ([0-9.]+)} $txt -> asked
proc slack {} { return [expr [sta::worst_slack_cmd max]*1e9] }
proc slack_at {p} {
  global txt
  set d [format %.4f [expr 0.2*$p]]
  regsub -all {(create_clock -name \S+ -period )[0-9.]+} $txt "\\1[format %.4f $p]" t
  regsub -all {(set_(input|output)_delay )[0-9.]+} $t "\\1$d" t
  set o [open /tmp/x.sdc w]; puts $o $t; close $o
  delete_clock [all_clocks] ;# otherwise the -add_delay lines keep the delays of the previous clock
  read_sdc /tmp/x.sdc
  return [slack]
}
read_sdc $r/6_final.sdc
read_spef $r/6_final.spef ;# once only: a second read gives wrong slacks
set first [slack]
set lo 2.0; set hi 18.0
if {[slack_at $hi] < 0} { puts "ERROR $::env(VARIANT): not met at $hi ns"; exit 1 }
while {$hi-$lo > 0.01} { set m [expr ($lo+$hi)/2.0]; if {[slack_at $m] >= 0} {set hi $m} else {set lo $m} }
# Back to the first clock: the slack must be the same as before, or the method is wrong.
if {abs([slack_at $asked]-$first) > 1e-4} { puts "ERROR $::env(VARIANT): $first ns then [slack] ns at the same clock"; exit 1 }
puts "LIMIT $::env(DESIGN),$::env(VARIANT),[format %.3f $asked],[format %.4f $first],[format %.2f $hi]"
exit
