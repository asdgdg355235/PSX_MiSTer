# Run locally with quartus_sta -t after a successful Quartus 17.0 compile.
set project PSX
if {[info exists ::env(PSX_PROJECT)]} {
    set project $::env(PSX_PROJECT)
    if {$project ni {PSX PSX_Analog}} {error "Unexpected PSX project"}
}
set scripts [file dirname [file normalize [info script]]]
project_open $project
create_timing_netlist
read_sdc
# A reviewed scenario file may update generated clocks in the timing model only.
# Keep the nominal pass and each scenario separate.
set folder timing/nominal
if {[info exists ::env(PSX_SCENARIO_SDC)]} {
    set scenario $::env(PSX_SCENARIO_SDC)
    set tag [file rootname [file tail $scenario]]
    if {$tag ni {ntsc pal}} {error "Unknown PLL mode"}
    set folder timing/$tag
    read_sdc $scenario
}
file mkdir $folder
if {[info exists scenario]} {file copy -force $scenario $folder}
set n 0
foreach_in_collection op [get_available_operating_conditions] {
    set_operating_conditions $op
    update_timing_netlist
    if {[info exists scenario] && $project eq "PSX_Analog"} {
        source [file join $scripts modes verify-clocks.tcl]
    }
    if {$n == 0 && ![info exists scenario] && $project eq "PSX_Analog"} {
        report_clocks -file nominal-clocks.rpt
        write_sdc -expand expanded-timing.sdc
    }
    set f [open [file join $folder corner-$n.txt] w]
    puts $f "model [get_operating_conditions_info $op -model]"
    puts $f "temperature [get_operating_conditions_info $op -temperature]"
    puts $f "voltage [get_operating_conditions_info $op -voltage]"
    foreach kind {setup hold} {
        puts $f "$kind clock-domain summaries (slack and TNS)"
        foreach row [get_clock_domain_info -$kind] { puts $f $row }
        report_timing -$kind -npaths 100 -detail full_path -file [file join $folder $kind-$n.rpt]
    }
    foreach kind {recovery removal} {
        report_timing -$kind -npaths 100 -detail full_path -file [file join $folder $kind-$n.rpt]
    }
    report_clocks -file [file join $folder clocks-$n.rpt]
    foreach kind {setup hold} {
        report_clock_transfers -$kind -file [file join $folder transfers-$kind-$n.rpt]
    }
    report_ucp -file [file join $folder unconstrained-$n.rpt]
    report_metastability -file [file join $folder synchronizers-$n.rpt]
    close $f
    incr n
}
if {!$n} {error "No timing corners analyzed"}
delete_timing_netlist
project_close
