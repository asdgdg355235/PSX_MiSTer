set -eu
here=$(realpath "$(dirname "$0")")
root=$1
dst=$2
shift 2
cd "$root"
# Icarus requires explicit variable types on procedurally driven output ports.
sed -E '/output .*(burstcount|address|read|byteenable|write)_master,/s/output /output logic /; /next_state_write;/s/wire/logic/' sys/f2sdram_safe_terminator.sv > "$dst.sv"
iverilog -g2012 -i -DMISTER_DISABLE_ALSA -DMISTER_FB -DMISTER_DOWNSCALE_NN "$@" -s interfaces -o "$dst" sys/sys_top.v sys/sysmem.sv sys/hps_io.sv rtl/hps_ext.v "$dst.sv" "$here/interfaces.sv"
vvp "$dst" "+requests=$OUT/requests"
