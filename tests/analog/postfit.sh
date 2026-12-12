#!/usr/bin/env bash
# Future validation only. Run once in each completed PSX_Analog worktree.
set -euo pipefail
test -s output_files/PSX_Analog.fit.rpt
test -s output_files/PSX_Analog.sof
export PSX_PROJECT=PSX_Analog
unset PSX_SCENARIO_SDC
quartus_sta -t tests/local_reports.tcl 2>&1 | tee nominal.log
python3 tests/modes/clock-model.py nominal-clocks.rpt
for tag in ntsc pal; do
    PSX_SCENARIO_SDC="$PWD/tests/modes/$tag.sdc" quartus_sta -t tests/local_reports.tcl 2>&1 | tee "$tag.log"
done
test -s output_files/PSX_Analog.rbf
sha256sum output_files/PSX_Analog.{sof,rbf} > programming.sha256
