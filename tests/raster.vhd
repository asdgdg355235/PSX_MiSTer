library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;
use work.pGPU.all;
entity raster is end;
architecture tb of raster is
  signal s : tvideoout_settings := ('0','0','0','0',"00",'0','0',(others=>'0'),
    to_unsigned(3072*4096+512,24),to_unsigned(256*1024+16,20),'0','0','0','0',"00",'0','0','0');
  signal ss : tvideoout_ss := ('0',x"200","000000000","000000000",'1','0','0','0');
  signal a,b,v : std_logic := '0';
  signal rst : std_logic := '1';
  signal f : tvideoout_request;
  signal t : tvideoout_out;
  signal addr : unsigned(10 downto 0);
  signal p,q : std_logic_vector(15 downto 0);
  signal half : time := 9312 ps;
  type ints is array(0 to 4) of integer;
  constant divs: ints := (10,8,7,5,4);
  constant widths: ints := (256,320,368,512,640);
  constant regs: ints := (0,1,0,2,3);
  function flag(x:boolean) return std_logic is begin if x then return '1'; else return '0'; end if; end;
begin
  a<=not a after 14763 ps; b<=not b after 7381 ps; v<=not v after half;
  process(v) begin if rising_edge(v) then
    p<=std_logic_vector(resize(addr*37,16) xor x"7c1f");
    q<=std_logic_vector(resize(addr*67,16) xor x"1c56");
  end if;end process;
  dut: entity work.gpu_videoout_async port map(a,b,v,'1',rst,'0','0','0',open,s,open,
    f,open,addr,p,q,x"f04481",'0',t,ss,open);
  process
    variable n,active,hs,vs,interval,fetch,shortest,fields,trans: integer;
    variable last_h,last_v,last_f: std_logic;
    variable sample : line;
    file capture : text open write_mode is "gpu.trace";
  begin
    wait for 2 us; rst<='0';
    for region in 0 to 1 loop
      s.GPUSTAT_PalVideoMode<=flag(region=1);
      if region=1 then half<=9397 ps;end if;
      for inter in 0 to 1 loop
        s.GPUSTAT_VerRes<=flag(inter=1); s.GPUSTAT_VertInterlace<=flag(inter=1);
        for m in 0 to 4 loop
          s.GPUSTAT_HorRes2<=flag(m=2);
          s.GPUSTAT_HorRes1<=std_logic_vector(to_unsigned(regs(m),2));
          s.GPUSTAT_ColorDepth24<=flag((m+inter+region) mod 2=1);
          s.render24<=flag(m=3); s.dither24<=flag(m=0 or m=2);
          s.rotate180<=flag(m=1 and inter=0 and region=1);
          s.hCrop<=flag(m=2);s.vCrop<=std_logic_vector(to_unsigned(m mod 3,2));
          hs:=0;vs:=0;n:=0;active:=0;interval:=0;fetch:=0;shortest:=100;fields:=0;trans:=0;
          for i in 0 to 2210000 loop
            wait until falling_edge(v);
            if i>64 then
              interval:=interval+1;
              if t.hsync='1' and last_h='0' then hs:=hs+1;end if;
              if t.vsync='1' and last_v='0' then vs:=vs+1;end if;
              if t.interlace/=last_f then fields:=fields+1;end if;
              if f.fetch='1' then fetch:=fetch+1;end if;
              if t.ce='1' then
                if n>0 then
                  assert interval>=divs(m) report "short pixel" severity failure;
                  if interval<shortest then shortest:=interval;end if;
                end if;
                if t.vblank='0' and t.hblank='0' then
                  active:=active+1;
                  if t.r/=t.b then trans:=trans+1;end if;
                end if;
                if n>0 and (active<2048 or (n mod 400=0)) and not is_x(t.r&t.g&t.b&t.hsync&t.vsync&t.hblank&t.vblank&t.interlace) then
                   write(sample,integer'image(interval)&" "&to_hstring(t.r&t.g&t.b)&" "&to_hstring(std_logic_vector'('0'&'0'&'0'&t.interlace&t.hsync&t.vsync&t.hblank&t.vblank)));
                   writeline(capture,sample);
                end if;
                n:=n+1;interval:=0;
              end if;
            end if;
            last_h:=t.hsync;last_v:=t.vsync;last_f:=t.interlace;
          end loop;
          report "width="&integer'image(widths(m))&" PAL="&integer'image(region)&" interlace="&integer'image(inter)&
            " shortest="&integer'image(shortest)&" HS="&integer'image(hs)&" VS="&integer'image(vs)&" fields="&integer'image(fields)&
            " active="&integer'image(active)&" fetch="&integer'image(fetch)&" colored="&integer'image(trans);
          assert shortest=divs(m) and to_integer(t.DisplayWidth)=widths(m) and vs>=2 and hs>600 and trans>1000 and fetch>100 and (inter=0 or fields>=1) severity failure;
        end loop;
      end loop;
    end loop;
    report "PASS 20 modes"; std.env.finish;
  end process;
end;
