#!/usr/bin/env bash
# All inputs and OUT must be absolute. Start in the PSX repository.
set -euo pipefail
: "${OUT:?new log directory}" "${STOCK:?stock checkout}" "${CONVERTER:?ICC converter}" "${MAIN:?Main reference}"
mkdir "$OUT"
export PYTHONPATH="$PWD/tests:$CONVERTER:${PYTHONPATH:-}" PYTHONDONTWRITEBYTECODE=1
mcl="$CONVERTER/docs/component17/monitor3.mcl"
test -z "${PROFILE:-}" || test -f "$PROFILE"
extra=()
if [[ -n "${PROFILE:-}" ]]; then extra=(--profile "$PROFILE"); fi
run() {
    local log="$OUT/$1.log"
    shift
    printf '%q ' "$@" >>"$OUT/commands"
    printf '\n' >>"$OUT/commands"
    "$@" >"$log" 2>&1 || { tail -n 25 "$log"; return 1; }
    echo "PASS $(basename "$log")"
}
git rev-parse HEAD >"$OUT/revision"
git status --short >"$OUT/status"
git rev-parse HEAD^{tree} >"$OUT/tree"
test "$(git -C "$STOCK" rev-parse HEAD)" = 94c0dec69e6c062b0790851d1ea0e68974f80726
if [[ -n "${SATURN:-}" ]]; then
    test "$(git -C "$SATURN" rev-parse HEAD)" = c4cb2c2b4d39d409049b432bf7d72958e6a2d355
    cmp sys/component_lut.sv "$SATURN/sys/component_lut.sv"
    cmp sys/component_video.sv "$SATURN/sys/component_video.sv"
fi
{
    ghdl --version
    iverilog -V
    verilator --version
    yosys -V
    sby --version
    z3 --version
    c++ --version
    python3 -c 'import sys,cocotb,numpy,pyslang;print(sys.version, "cocotb", cocotb.__version__, "numpy", numpy.__version__, "pyslang", pyslang.__version__)'
} >"$OUT/tools.log" 2>&1
run projects python3 tests/projects.py
run cd bash tests/cd.sh
run stopped bash tests/stopped.sh
run start-compile iverilog -g2012 -s component_startup_tb -o "$OUT/start" sys/component_{video,lut}.sv sys/vga_out.sv tests/component_startup_tb.sv
run startup vvp "$OUT/start"
run scan-compile iverilog -g2012 -i -DMISTER_DISABLE_ALSA -DMISTER_FB -DMISTER_COMPONENT_M10K -DMISTER_COMPONENT_LUT -DMISTER_ANALOG_ONLY -s scanline_tb -o "$OUT/lanes" sys/native_vs_guard.v sys/sys_top.v sys/scanlines.v sys/osd.v sys/vga_out.sv sys/component_{lut,video,upload}.sv tests/altsyncram_model.sv tests/scanline_tb.sv
run scan vvp "$OUT/lanes"
run loader python3 tests/loader.py "$MAIN" "${PROFILE:-$mcl}"
run ini python3 tests/ini.py
run main bash tests/analog/main.sh
run buses bash tests/analog/buses.sh
run native bash tests/native.sh
run mixed python3 tests/video.py
run routes python3 tests/run_component.py "$CONVERTER" "$MAIN" --analog "${extra[@]}"
run numerical bash tests/numerical.sh
run banks python3 tests/run_banks.py
run settings python3 tests/settings.py
run memory python3 tests/memory.py
run pads bash tests/pads.sh
run sound python3 tests/sound.py
run timeout bash tests/analog/timeout.sh
run original python3 tests/analog/audio.py "$STOCK" "$OUT/original"
run modified python3 tests/analog/audio.py . "$OUT/modified" analog
test "$(grep -c '^PASS' "$OUT/original.log")" = 2
diff <(grep '^PASS' "$OUT/original.log") <(grep '^PASS' "$OUT/modified.log")
run formal python3 tests/prove.py "$OUT/formal"
run async python3 tests/upload_cdc.py
run guard sby -f -d "$OUT/guard" tests/analog/guard.sby
run uploader sby -f -d "$OUT/uploader" tests/upload.sby
run diagnostics python3 tests/compare_elaboration.py "$STOCK" "$OUT"
run structure python3 tests/analog/structure.py "$OUT/struct"
run mapped yosys -s tests/resource.ys -b json -o "$OUT/primitive.json"
run inferred yosys -p "read_verilog -sv sys/component_lut.sv; hierarchy -top component_lut; proc; opt; memory_dff; memory_collect; write_json \"$OUT/inferred.json\""
run resource python3 tests/verify_resource.py "$OUT/primitive.json" "$OUT/inferred.json"
run lint verilator --lint-only -Wall -Wno-fatal -DMISTER_COMPONENT_M10K --top-module component_resource tests/altsyncram_model.sv sys/component_{lut,upload,video}.sv sys/vga_out.sv tests/component_resource.sv
