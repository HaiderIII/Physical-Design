# Each side of the router faces its neighbour: what leaves by the south of one enters by the
# north of the other. "Mirrored" gives both pins the same position on opposite sides, so the
# wire between two routers is straight.
proc link_pins { direction side } {
  set pins {}
  for { set i 0 } { $i < 64 } { incr i } {
    lappend pins "data${side}_${direction}\[$i\]"
  }
  lappend pins valid${side}_${direction} yummy${side}_${direction}
  return $pins
}
foreach { a b region } { N S top E W right } {
  foreach { side other } { In Out Out In } {
    set here [link_pins $a $side]
    set there [link_pins $b $other]
    set_io_pin_constraint -region ${region}:* -pin_names $here
    set pairs {}
    foreach p $here q $there {
      lappend pairs $p $q
    }
    set_io_pin_constraint -mirrored_pins $pairs
  }
}
# Local port on the top side, clock, reset and position on the bottom side.
set_io_pin_constraint -region top:* \
  -pin_names [concat [link_pins P In] [link_pins P Out] thanksIn_P]
set_io_pin_constraint -region bottom:* -pin_names {clk reset_in myLocX[*] myLocY[*] myChipID[*]}
