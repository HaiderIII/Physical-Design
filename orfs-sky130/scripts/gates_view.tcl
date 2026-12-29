# Gates-only view for the OpenROAD GUI: cell outlines, pins and names.
# ORFS sources this file (as PLATFORM_TCL) just before it loads the design.
gui::set_display_controls "Misc/Instances/Names" visible true
gui::set_display_controls "Misc/Instances/Pins" visible true
gui::set_display_controls "Misc/Instances/Pin Names" visible true
gui::set_display_controls "Misc/Instances/Blockages" visible false
gui::set_display_controls "Instances/Physical/*" visible false
gui::set_display_controls "Nets/Power" visible false
gui::set_display_controls "Nets/Ground" visible false
