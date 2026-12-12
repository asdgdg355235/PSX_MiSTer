"""Run the CD volume matrix and SPU mixer on decoded samples. No disc or codec model."""
from pathlib import Path
import os,subprocess as sp
out=Path(os.environ['OUT'])/'sound'
out.mkdir()
cd=Path('rtl/cd_top.vhd').read_text()
spu=Path('rtl/spu.vhd').read_text()
top=Path('rtl/psx_top.vhd').read_text()
for lane in ['left','right']:
    assert sum(('cd_'+lane) in line and '=>' in line for line in top.splitlines())==2
    assert '.sound_out_'+lane+'(AUDIO_'+lane[0].upper()+')' in Path('PSX.sv').read_text()
cd_start=cd.rindex('process(clk1x)',0,cd.index('case (cd_volume_step)'))
vol=cd[cd_start:cd.index('end process;',cd_start)+12].replace('soundmul','cdmul')
mix=spu[spu.index('-- cd sound processing'):spu.index('soundmulresult14_1 <= soundmulresult14;')]
add=spu[spu.index('-- CD audio add'):spu.index('else\n                        state <= VOICE_START;',spu.index('-- CD audio add'))]
signals='\n'.join(l for l in spu.splitlines() if l.strip().startswith('signal ') and l.split()[1] in
    'CNT CURVOL_L CURVOL_R CDAUDIO_VOL_L CDAUDIO_VOL_R soundleft soundright reverbsumleft reverbsumright cdProcStep cd_next_left cd_next_right endProcStep soundmulresult14 soundmulresult15 soundmul1 soundmul2'.split())
test='''library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity sound is end; architecture behav of sound is
type drive is (DRIVE_PLAYING,DRIVE_READING,OTHER);
signal driveState:drive;
signal clk1x,spu_tick,xa_muted,muted:std_logic:='0';
signal modeReg,cdvol_00,cdvol_01,cdvol_10,cdvol_11:std_logic_vector(7 downto 0):=x"00";
signal cdaudio_left,cdaudio_right,cd_left,cd_right,cdmul1:signed(15 downto 0):=(others=>'0');
signal cdmul2:unsigned(7 downto 0):=x"00";
signal cdmulresult:signed(16 downto 0):=(others=>'0');
signal soundsum:signed(17 downto 0):=(others=>'0');
signal cd_volume_step:integer range 0 to 7:=7;
signal sound_out_left,sound_out_right:std_logic_vector(15 downto 0);
'''+signals+'''
begin
clk1x<=not clk1x after 14763 ps;
'''+vol+'''
process
 variable soundmulresult:signed(39 downto 0);
 variable l,r,expected_l,expected_r:integer;
 procedure tick is begin
   wait until rising_edge(clk1x);
'''+mix+'''
   wait until falling_edge(clk1x);
 end;
 procedure cdstart is begin
'''+add+'''
 end;
begin
 CDAUDIO_VOL_L<=x"4000"; CDAUDIO_VOL_R<=x"C000"; CURVOL_L<=x"4000"; CURVOL_R<=x"4000"; CNT<=x"0005";
 for i in 0 to 1023 loop
    l:=((i*37 mod 4096)-2048)*8;r:=((i*91 mod 4096)-2048)*8;
    cdaudio_left<=to_signed(l,16); cdaudio_right<=to_signed(r,16);
    modeReg<=x"00";muted<='0';xa_muted<='0'; driveState<=DRIVE_PLAYING;
    cdvol_00<=x"80";cdvol_11<=x"80";cdvol_01<=x"00";cdvol_10<=x"00";
    expected_l:=l;expected_r:=r;
    case i mod 4 is
    when 1 => driveState<=OTHER;modeReg<=x"40";cdvol_00<=x"00";cdvol_11<=x"00";cdvol_01<=x"80";cdvol_10<=x"80";
              expected_l:=r;expected_r:=l;
    when 2 => muted<='1'; expected_l:=0;expected_r:=0;
    when 3 => driveState<=OTHER;modeReg<=x"40";xa_muted<='1';expected_l:=0;expected_r:=0;
    when others=>null;
    end case;
    spu_tick<='1'; tick; spu_tick<='0'; for j in 1 to 8 loop tick;end loop;
    assert cd_left=expected_l and cd_right=expected_r severity failure;
    cdProcStep<=0;wait for 1 ps; for j in 1 to 5 loop tick;end loop;
    soundleft<=to_signed(80,24);soundright<=to_signed(-120,24); wait for 1 ps;
    cdstart;endProcStep<=0;wait for 1 ps;
    for j in 1 to 5 loop tick;end loop;
    assert signed(sound_out_left)=40+expected_l/4 and signed(sound_out_right)=-60-expected_r/4 severity failure;
 end loop;
 report "PASS 1024 stereo pairs, CD-DA, XA crossfeed, mute and SPU signed gains";std.env.finish;
end process;end;'''
(out/'sound.vhd').write_text(test)
for cmd in [['-a','--std=08','sound.vhd'],['-r','--std=08','sound','--assert-level=error']]:
    sp.run(['ghdl',*cmd],cwd=out,check=True)
