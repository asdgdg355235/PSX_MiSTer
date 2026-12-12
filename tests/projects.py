"""Audit assignment expansion, pin locations and both runtime frequencies with plain Tcl."""
from collections import Counter
from pathlib import Path
from fractions import Fraction
import os, re, subprocess as sp
out=Path(os.environ['OUT'])
stock=Path(os.environ['STOCK'])
tcl=Path('tests/analog/assignments.tcl').resolve()
def read(tree,project,name):
    raw=sp.check_output(['tclsh',tcl,project],cwd=tree,text=True)
    (out/(name+'.assignments')).write_text(raw)
    for token in ['DEVICE 5CSEBA6U23I7','SEED 1','NUM_PARALLEL_PROCESSORS ALL','GENERATE_RBF_FILE ON']:
        assert token in raw,token
    return raw.splitlines()
prefix='set_global_assignment -name '
extra=[prefix+'SYSTEMVERILOG_FILE sys/component_'+n+'.sv' for n in ['upload','lut','video']]
for name in ['PSX','PSX_DualSDRAM']:
    old=read(stock,name,'stock-'+name)
    new=read('.',name,name)
    assert Counter(old+extra)==Counter(new)
    print('PASS',name,'original assignments including SDC retained, plus 3 inactive source files')
a=read('.','PSX_Analog','PSX_Analog')
for x in ['VERILOG_FILE sys/native_vs_guard.v','QIP_FILE sys/pll_cfg_native.qip','QIP_FILE rtl/pll.qip','QIP_FILE rtl/pll2.qip','QIP_FILE sys/pll_audio.qip']:
    assert prefix+x in a,x
assert set(extra)<=set(a)
macros={l.split()[-1] for l in a if 'VERILOG_MACRO' in l}
assert macros=={'MISTER_'+m+'=1' for m in ['ANALOG_ONLY','COMPONENT_LUT','COMPONENT_M10K','FB','DOWNSCALE_NN','DISABLE_ALSA']}
for ban in ['pll_hdmi','ascal.vhd','ddr_svc.sv','shadowmask.sv','-divide_by 5 ','pll_cfg_hdmi','alsa.sv']:
    assert not any(ban in l for l in a)
assert 'pll_cfg_hdmi' not in Path('sys/pll_cfg_native.qip').read_text()
def pins(lines):
    return {l.replace('{','').replace('}','').strip() for l in lines if re.match(r'^set_location_assignment .* -to [{]?(VGA_|LED_USER|SDIO)',l)}
assert len(pins(a))==28 and pins(a)==pins((out/'stock-PSX.assignments').read_text().splitlines())
if 'SATURN' in os.environ:
    ref=(Path(os.environ['SATURN'])/'sys/sys_analog.tcl').read_text()
    assert pins(a)==pins(ref.splitlines())
    print('PASS 28 location assignments match Saturn')
print('PASS PSX analog sources, exclusions, macros and stock pins')
p=sp.run(['iverilog','-g2012','-DMISTER_ANALOG_ONLY','-DMISTER_FB','-DMISTER_DISABLE_ALSA','-DMISTER_DUAL_SDRAM','-s','sys_top','-tnull','sys/sys_top.v'],capture_output=True,text=True)
(out/'illegal-dual.log').write_text(p.stderr)
assert p.returncode!=0 and 'ERROR_analog_only_requires_single_SDRAM' in p.stderr
print('PASS invalid analog dual rejected')
pll=Path('rtl/pll2/pll2_0002.v').read_text()
for par in ['reference_clock_frequency("50.0 MHz")','m_cnt_hi_div(4)','m_cnt_lo_div(4)','n_cnt_bypass_en("true")','c_cnt_hi_div0(4)','c_cnt_lo_div0(4)','phase_shift0("0 ps")','pll_fractional_division("2537930535")']:
    assert par in pll
assert 'pald2 ? 2201376898 : 2537930535' in Path('PSX.sv').read_text()
for tag,k in [('ntsc',2537930535),('pal',2201376898)]:
    hz=50e6*(8+k/2**32)/8
    sdc=Path('tests/modes/'+tag+'.sdc').read_text()
    n,d=map(int,re.search(r'video_ratio [{](\d+) (\d+)',sdc).groups())
    assert Fraction(n,d)*50000000/8==round(hz)==int(re.search(r'video_hz (\d+)',sdc)[1])
    print('PASS',tag,'Hz',hz,'period ns',1e9/hz,'extra ns',4e9/hz)
