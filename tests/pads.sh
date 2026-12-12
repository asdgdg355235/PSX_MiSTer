set -eu
root=$PWD
mkdir -p "$OUT/pads"
# Sector data are outside the READ-header test, terminate the vendor RAM.
{ echo 'library ieee; use ieee.std_logic_1164.all;'
sed -n '/^entity dpram_dif is/,/^end entity;/p' rtl/dpram.vhd
echo "architecture empty of dpram_dif is begin q_a<=(others=>'0'); q_b<=(others=>'0'); end;"
} >"$OUT/pads/empty.vhd"
cd "$OUT/pads"
ghdl -a --std=08 empty.vhd "$root/rtl/pJoypad.vhd" "$root/rtl/joypad_pad.vhd" "$root/rtl/joypad_mem.vhd" "$root/tests/pads.vhd"
ghdl -r --std=08 pads --assert-level=error
