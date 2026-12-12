set -eu
for m in stock off on;do
    args=()
    tree=$STOCK
    if [ "$m" != stock ];then args=(-DMISTER_ANALOG_ONLY sys/native_vs_guard.v);tree=.;fi
    if [ "$m" = on ];then args+=(-DMISTER_COMPONENT_LUT -DMISTER_COMPONENT_M10K sys/component_{upload,video,lut}.sv sys/vga_out.sv tests/altsyncram_model.sv);fi
    bash tests/analog/interfaces.sh "$tree" "$OUT/$m-int" "${args[@]}"
done
