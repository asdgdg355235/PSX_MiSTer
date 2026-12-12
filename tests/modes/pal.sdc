# Update only the video PLL in the fitted timing model.
set video_hz 53203425
set video_ratio {2128137 250000}
source [file join [file dirname [info script]] replace-pll.tcl]
