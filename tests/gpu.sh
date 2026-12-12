#!/bin/bash
set -eu
root=$PWD
dst="$OUT/raster"
mkdir -p "$dst"
# Only gpu_dither uses this RAM. Both ports run off clkvid, B is read-only.
sed '/LIBRARY altera_mf/d;/USE altera_mf/d;/END dpram;/q' rtl/dpram.vhd >"$dst/model.vhd"
cat >>"$dst/model.vhd" <<'VHDL'
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
architecture sim of dpram is
 type ram is array (0 to 2**addr_width-1) of std_logic_vector(data_width-1 downto 0);

begin
 process(clock_a) variable mem: ram:=(others=>(others=>'0')); begin
  if rising_edge(clock_a) then
   assert clock_b='1' and wren_b='0' severity failure;

   if clken_b='1' then q_b<=mem(to_integer(unsigned(address_b))); end if;
   if wren_a='1' then mem(to_integer(unsigned(address_a))):=data_a;end if;
  end if;
 end process;
end;
VHDL
# Model an asserted reset through the initial three edges. The stock RTL
# otherwise evaluates to_unsigned(-1,9) while its input synchronizers are U.
sed -E "s/(signal reset(_s[12])? +: std_logic);/\1 := '1';/" rtl/gpu_videoout_async.vhd >"$dst/async.vhd"
cd "$dst"
ghdl -a --std=08 -frelaxed --work=mem "$root/rtl/SyncRam.vhd"
ghdl -a --std=08 model.vhd "$root/rtl/pGPU.vhd" "$root/rtl/gpu_dither.vhd" async.vhd "$root/tests/raster.vhd"
ghdl -r --std=08 raster --ieee-asserts=disable-at-0 --assert-level=error
