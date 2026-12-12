"""Simulate the actual audio and user-port slices of sys_top with an injected PLL clock."""
import subprocess as sp
import sys
from pathlib import Path
tree, out = map(lambda x: Path(x).resolve(), sys.argv[1:3])
out.mkdir(parents=True,exist_ok=True)
src = (tree/'sys/sys_top.v').read_text()
audio = src[src.index('wire analog_l'):src.index('wire aspi_sck')].replace('`endif','',1).rsplit('`ifndef MISTER_DISABLE_ALSA',1)[0]
audio = audio[:audio.index('wire clk_audio;')]+audio[audio.index('wire spdif;'):]
user = src[src.index('assign USER_IO[0]'):src.index('assign user_in[0]')]
body = """module sound(input clk_audio, reset, audio_96k, mcp_en, input [3:0] SW,
 input [4:0] vol_att, input [1:0] audio_mix, input [15:0] audio_l,audio_r,
 output [15:0] l,r, output [2:0] serial, dac, pins, usb, output [3:0] hdmi);
 wire av_dis=0, audio_s=1, areset=0;
 wire [1:0] vol_boost=0;
 wire [31:0] aflt_rate=7056000;
 wire [39:0] acx=4258969;
 wire [7:0] acx0=3, acx1=3, acx2=1;
 wire [23:0] acy0=-6216759, acy1=6143386, acy2=-2023767;
 wire HDMI_MCLK,HDMI_SCLK,HDMI_LRCLK,HDMI_I2S,AUDIO_L,AUDIO_R,AUDIO_SPDIF;
 wire [6:0] user_out=127;
 tri1 [6:0] USER_IO;
""" + audio + user + """
 assign l=audio_out.al;
 assign r=audio_out.ar;
 assign serial={audio_out.i2s_bclk,audio_out.i2s_lrclk,audio_out.i2s_data};
 assign dac={analog_l,spdif,analog_r};
 assign pins={AUDIO_L,AUDIO_SPDIF,AUDIO_R};
 assign usb={USER_IO[4],USER_IO[5],USER_IO[2]};
 assign hdmi={HDMI_MCLK,HDMI_SCLK,HDMI_LRCLK,HDMI_I2S};
endmodule
"""
(out/'sound.sv').write_text(body)
args = ['-DMISTER_ANALOG_ONLY'] if len(sys.argv)>3 else []
sp.run(['verilator','--cc','--exe','--build','--top-module','sound','--Mdir',out/'obj','-Wno-fatal',
        '-DMISTER_DISABLE_ALSA',*args,out/'sound.sv',*['sys/'+x for x in ['audio_out.sv','i2s.v','iir_filter.v','sigma_delta_dac.v','spdif.v']],Path(__file__).with_suffix('.cpp').resolve()],cwd=tree,check=True)
sp.run([out/'obj/Vsound',str(len(args))],check=True)
