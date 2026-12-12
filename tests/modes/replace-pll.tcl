source nominal-clock-model.tcl
lassign $video_ratio num den
create_generated_clock -name $psx_vco_name -source $psx_vco_source \
    -master_clock $psx_reference -multiply_by $num -divide_by $den \
    -duty_cycle 50 $psx_vco_target
derive_clock_uncertainty
