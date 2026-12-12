# Restrict this project selector to the shared assignment script.
set psx_native_only 1
source sys/sys.tcl
unset psx_native_only
set_global_assignment -name VERILOG_FILE sys/native_vs_guard.v
