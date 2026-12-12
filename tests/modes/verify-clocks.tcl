set checked 0
foreach_in_collection c [get_clocks *] {
    set name [get_clock_info $c -name]
    if {$name ne $psx_video_name} { continue }
    incr checked
    set p [get_clock_info $c -period]
    lassign [get_clock_info $c -waveform] rise fall
    set expected [expr {1.0e9/$video_hz}]
    if {abs($p-$expected)>0.002 || abs($rise)>0.002 || abs($fall-$p/2)>0.002} {
        error "Wrong video PLL period $p or waveform $rise $fall for $name"
    }
    puts "PSX video period=$p expected=$expected waveform=$rise $fall"
}
if {$checked != 1} { error "Missing or duplicate PSX video output clock" }
