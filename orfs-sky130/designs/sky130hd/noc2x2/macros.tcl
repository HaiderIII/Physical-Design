# Same origin for a row or a column, so that facing pins are exactly in line.
# x is a multiple of 0.92 um and y of 13.6 um: the pins of the blocks stay on the wire tracks of the top.
# North is up: routers 0 and 1 (y=0) are the top row.
place_macro -macro_name r0 -location {119.6 734.4} -orientation R0 -exact
place_macro -macro_name r1 -location {726.8 734.4} -orientation R0 -exact
place_macro -macro_name r2 -location {119.6 122.4} -orientation R0 -exact
place_macro -macro_name r3 -location {726.8 122.4} -orientation R0 -exact
