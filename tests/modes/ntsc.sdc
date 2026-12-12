# Update only the video PLL in the fitted timing model.
set video_hz 53693175
set video_ratio {2147727 250000}
source [file join [file dirname [info script]] replace-pll.tcl]
