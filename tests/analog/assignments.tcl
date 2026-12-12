# Evaluate repository Tcl control flow. Record all assignments and SDC
# calls as data, never load device or timing packages here.
set project [lindex $argv 0]
set quartus(version) 17.0
set quartus(qip_path) sys/
proc get_current_revision {} {return $::project}
proc set_global_assignment args {
    set src [lindex $args 2]
    if {[lindex $args 1] eq "QIP_FILE" && $src in {sys/sys.qip sys/hdmi.qip sys/pll_q17.qip sys/pll_q13.qip}} {
        uplevel #0 [list source $src]
    } else {puts [list set_global_assignment {*}$args]}
}
proc unknown {cmd args} {
    if {$cmd eq "*"} {return {[*]}}
    if {[string is integer -strict $cmd]} {return [format {[%s]} $cmd]}
    if {[string match get_* $cmd]} {return [list $cmd {*}$args]}
    if {![regexp {^(set_|derive_|create_)} $cmd]} {error "Unknown Tcl command $cmd"}
    puts [list $cmd {*}$args]
}
source $project.qsf
source sys/sys_top.sdc
source PSX.sdc
