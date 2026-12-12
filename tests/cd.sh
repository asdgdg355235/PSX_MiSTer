set -eu
c++ -std=c++14 -Wall -Wextra -Werror "$MAIN/component_file.cpp" "$MAIN/tests/component/component_trace.cpp" -o "$OUT/trace"
"$OUT/trace" "$CONVERTER/docs/component17/monitor3.mcl" >"$OUT/traffic"
iverilog -g2012 -i -s cd -o "$OUT/disc" tests/cd.sv sys/hps_io.sv rtl/hps_ext.v sys/component_upload.sv
vvp "$OUT/disc" "+trace=$OUT/traffic"
