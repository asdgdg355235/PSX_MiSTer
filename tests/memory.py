"""Extract the production DDR arbiter, mux and native line fetch for GHDL."""
from pathlib import Path as P
import os,subprocess as sp
d=P(os.environ['OUT'])/'memory'
d.mkdir(exist_ok=True)
src=P('rtl/psx_top.vhd').read_text()
gpu=P('rtl/gpu_videoout.vhd').read_text()
prefix='''library ieee; use ieee.std_logic_1164.all;use ieee.numeric_std.all;use work.pGPU.all;
entity memory is end; architecture tb of memory is
signal clk2x,ddr3_savestate,vram_paused,ddr3_BUSY,reset_intern,vram_pause:std_logic:='0';
'''
prefix+=src[src.index('type tddr3State'):src.index('signal memDDR3card1_request')]
ports=['memDDR3card1','memDDR3card2','memHPScard1','memHPScard2','memSPU']
for block in ['ddr3','ss_ram','vram']+ports:
    for tag,n in [('ADDR',28 if block in ('vram','ddr3') else 26 if block=='ss_ram' else 20),('DIN',64),('BURSTCNT',8),('BE',8)]:
        prefix+=f"signal {block}_{tag}:std_logic_vector({n-1} downto 0):=(others=>'0');\n"
    prefix+=f"signal {block}_RD,{block}_WE,{block}_request,{block}_ack:std_logic:='0';\n"
prefix+=gpu[gpu.index('signal DisplayOffsetX'):gpu.index('-- muxing')]+gpu[gpu.index('-- data fetch'):gpu.index('-- overlay')]
prefix+='''
signal videoout_settings:tvideoout_settings:=('0','0','0','0',"00",'0','0',(others=>'0'),
 to_unsigned(3072*4096+512,24),to_unsigned(256*1024+16,20),'0','0','0','0',"00",'0','0','0');
signal requestVRAMEnable,requestVRAMIdle,requestVRAMMirror,reset,savestate_pause,requestVRAMDone,vram_DOUT_READY:std_logic:='0';
signal requestVRAMXPos:unsigned(9 downto 0);
signal requestVRAMYPos:unsigned(8 downto 0);
signal requestVRAMSize:unsigned(10 downto 0);
signal videoout_on:std_logic:='1';
signal vram_DOUT:std_logic_vector(63 downto 0):=(others=>'1');
begin
clk2x<=not clk2x after 7381 ps;
'''
prefix+=src[src.index('-- DDR3 arbiter\n   process'):src.index('imemctrl : entity')]
prefix+=src[src.index('ddr3_BURSTCNT <= ss_ram'):src.index('memcard_changed <= MemCard')]
prefix+=gpu[gpu.index('requestVRAMEnable <='):gpu.index('ilineram: entity')]
prefix+='''
process
 procedure tick is begin wait until falling_edge(clk2x);end;
begin
 reset_intern<='1';reset<='1';
 videoout_request_clk2x<=('0',to_unsigned(640,10),to_unsigned(3,9),0,(others=>'0'));
 vram_ADDR<=x"0054321";vram_RD<='1';vram_DIN<=x"feedface12345678";vram_BE<=x"fe";vram_BURSTCNT<=x"20";
 ss_ram_ADDR<=std_logic_vector(to_unsigned(17,26));ss_ram_WE<='1';ss_ram_BE<=x"aa";ss_ram_DIN<=x"123456789abcdef0";
 tick;reset_intern<='0';reset<='0';tick;
'''
for i,port in enumerate(ports):
    region=(1,2,1,2,3)[i]
    prefix+=f'''
 assert ddr3_ADDR=vram_ADDR and ddr3_DIN=vram_DIN and ddr3_RD='1' and ddr3_WE='0' and ddr3_BE=x"fe" and ddr3_BURSTCNT=x"20" severity failure;
 {port}_request<='1';{port}_ADDR<=x"abc0{i}";{port}_RD<='1';{port}_BE<=x"5a";{port}_BURSTCNT<=x"07";
 vram_paused<='0';ddr3_BUSY<='1';tick;tick;assert vram_pause='1' and arbiter_active='0' severity failure;
 vram_paused<='1';ddr3_savestate<='1';tick;
 assert ddr3_WE='1' and ddr3_RD='0' and ddr3_DIN=ss_ram_DIN and unsigned(ddr3_ADDR)=68 and ddr3_BE=x"aa" and arbiter_active='0' severity failure;
 ddr3_savestate<='0';tick;tick;
 assert ddr3_ADDR=x"0{region}abc0{i}" and ddr3_RD='1' and ddr3_BE=x"5a" and ddr3_BURSTCNT=x"07" and {port}_ack='0' severity failure;
 ddr3_savestate<='1';tick;assert ddr3_WE='1' and ddr3_DIN=ss_ram_DIN severity failure;
 ddr3_savestate<='0';ddr3_BUSY<='0';tick;assert {port}_ack='1' and ddr3_RD='0' severity failure;
 {port}_request<='0';tick;assert arbiter_active='0' and vram_pause='0' severity failure;
'''
prefix+='''
 requestVRAMIdle<='1';
 for i in 0 to 2 loop
    videoout_request_clk2x.lineInNext<=to_unsigned(5+i,9);
    videoout_request_clk2x.fetch<='1';
    if i=1 then videoout_settings.GPUSTAT_ColorDepth24<='1';else videoout_settings.GPUSTAT_ColorDepth24<='0';end if;
    if i=2 then videoout_settings.render24<='1';end if;
    savestate_pause<='1';
    for k in 1 to 10 loop tick;assert requestVRAMEnable='0' severity failure;end loop;
    savestate_pause<='0';for k in 1 to 5 loop tick;end loop;
    assert requestVRAMEnable='1' and requestVRAMYPos=5+i and requestVRAMXPos=0 severity failure;
    if i=1 then assert requestVRAMSize=960 severity failure;else assert requestVRAMSize=640 severity failure;end if;
    tick;assert store='1' severity failure;
    vram_DOUT_READY<='1';tick;vram_DOUT_READY<='0';assert fillAddr(7 downto 0)=1 severity failure;
    requestVRAMDone<='1';tick;requestVRAMDone<='0';
    if i=2 then
      assert requestVRAMMirror='1' and requestVRAMEnable='1' severity failure;
      tick;assert store2='1' severity failure;requestVRAMDone<='1';tick;requestVRAMDone<='0';
    end if;
    tick;
 end loop;
 report "PASS VRAM, 5 secondary clients, busy/ack, savestate priority, native 15/24-bit and render24 mirror fetch and pause";
 std.env.finish;
end process; end;
'''
(d/'memory.vhd').write_text(prefix)
sp.run(['ghdl','-a','--std=08',P.cwd()/'rtl/pGPU.vhd','memory.vhd'],cwd=d,check=True)
sp.run(['ghdl','-r','--std=08','memory','--assert-level=error'],cwd=d,check=True)
