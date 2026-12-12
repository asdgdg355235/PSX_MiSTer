#!/bin/bash
set -eu
here=$PWD
for mode in stock single off on;do
    tree=$here
    args=()
    if [ "$mode" = stock ];then tree=$STOCK;fi
    if [ "$mode" = off ] || [ "$mode" = on ];then args=(-DMISTER_ANALOG_ONLY sys/native_vs_guard.v);fi
    if [ "$mode" = on ];then args+=(-DMISTER_COMPONENT_LUT -DMISTER_COMPONENT_M10K sys/component_{upload,lut,video}.sv tests/altsyncram_model.sv);fi
    (cd "$tree";iverilog -g2012 -i -DMISTER_FB -DMISTER_DISABLE_ALSA -DMISTER_DOWNSCALE_NN -s native_tb -o "$OUT/$mode.vvp" "${args[@]}" sys/sys_top.v sys/osd.v sys/scanlines.v sys/vga_out.sv "$here/tests/analog/native_tb.sv")
    vvp "$OUT/$mode.vvp" >"$OUT/$mode.raw"
    grep '^PASS 3840' "$OUT/$mode.raw"
    grep -E '^ *[0-9]+ ' "$OUT/$mode.raw" >"$OUT/$mode.samples"
    test "$(wc -l < "$OUT/$mode.samples")" -eq 32736
    sha256sum "$OUT/$mode.samples"
done
cmp "$OUT/single.samples" "$OUT/stock.samples"
cmp "$OUT/off.samples" "$OUT/stock.samples"
python3 tests/snac.py
