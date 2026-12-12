library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;use work.pJoypad.all;
entity pads is end;
architecture test of pads is
signal clk,sel,tx,rst:std_logic:='0';
signal joy:joypad_t:=(Analog1X|Analog1Y|Analog2X|Analog2Y=>(others=>'0'),others=>'0');
signal din,pdata,card:std_logic_vector(7 downto 0):=(others=>'0');
signal pv,cv,pa,ca:std_logic;
signal ss:std_logic_vector(31 downto 0):=(others=>'0');
begin
clk<=not clk after 14763 ps;
pad:entity work.joypad_pad port map(
 clk,'1',rst,'0','0','0','0',joy,joy,joy,joy,open,open,open,open,'0',open,0,'0',
 sel,tx,'1',din,open,'1',pv,pdata,pa,'0','0','0',(others=>'0'),(others=>'0'),
 x"84",to_unsigned(100,9),'0',open,ss,open);
mc:entity work.joypad_mem port map(
 clk,clk,'0','1',rst,'1',open,open,open,open,open,open,open,'0',(others=>'0'),'0',
 sel,tx,'1',din,open,'1',cv,card,ca);
process
 procedure tick is begin wait until falling_edge(clk);end;
 procedure send(data,expected:integer;is_card:boolean:=false) is
 begin
  din<=std_logic_vector(to_unsigned(data,8));tx<='1';tick;
  if is_card then assert cv='1' and ca='1' and pv='0' and unsigned(card)=expected report "card "&to_hstring(card) severity failure;
  else assert pv='1' and pa='1' and cv='0' and unsigned(pdata)=expected report "pad "&to_hstring(pdata) severity failure;end if;
  tx<='0';tick;tick;
 end;
 type ids is array(0 to 3) of integer;
 constant expect:ids:=(16#41#,16#73#,16#63#,16#31#);
begin
 for m in 0 to 3 loop
  sel<='0';rst<='1';ss(2)<='0';
  joy.PadPortEnable<='1';joy.PadPortDigital<='0';joy.PadPortDS<='0';joy.PadPortJustif<='0';joy.PadPortGunCon<='0';
  case m is
    when 0=>joy.PadPortDigital<='1';
    when 1=>joy.PadPortDS<='1';ss(2)<='1';
    when 2=>joy.PadPortGunCon<='1';
    when others=>joy.PadPortJustif<='1';
  end case;
  tick;tick;rst<='0';tick;tick;sel<='1';tick;
  send(1,255);send(16#42#,expect(m));send(0,16#5a#);
  report "PASS pad ID "&integer'image(expect(m));
 end loop;
 sel<='0';tick;tick;sel<='1';tick;
 send(16#81#,255,true);send(16#52#,8,true);send(0,16#5a#,true);send(0,16#5d#,true);
 send(0,0,true);send(3,0,true);send(0,16#5c#,true);send(0,16#5d#,true);
 send(0,0,true);send(0,3,true);
 report "PASS memory card sector 3 READ header";
 std.env.finish;
end process;end;
