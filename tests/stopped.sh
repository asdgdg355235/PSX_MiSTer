set -eu
iverilog -g2012 -s stopped -o "$OUT/reset-check" tests/stopped.sv sys/component_{lut,upload,video}.sv sys/vga_out.sv
vvp "$OUT/reset-check" "+trace=$OUT/traffic"
