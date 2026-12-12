"""Derive the fitted VCO names only after validating the generated counter."""
from pathlib import Path
import sys,re
rpt=Path(sys.argv[1])
rows=[list(map(str.strip,l.strip().strip(';').split(';'))) for l in rpt.read_text().splitlines()
      if l.startswith('; emu|pll2|pll2_inst|') and '; Generated ' in l]
video,=[r for r in rows if re.search(r'\[0\]\.[^|]+\|divclk$',r[0])]
assert int(video[7])==8 and int(video[8])==1
assert abs(float(video[2])-1000/53.693175)<.002
assert abs(float(video[4]))<.002 and abs(float(video[5])-float(video[2])/2)<.002
vco,=[r for r in rows if r[0]==video[14]]
assert abs(float(vco[2])-1000/429.5454)<.002
assert vco[14].endswith('FPGA_CLK2_50') and vco[15].endswith('|refclkin')
data={'psx_vco_name':vco[0],'psx_vco_source':vco[15],'psx_reference':vco[14],
      'psx_vco_target':vco[16].strip('{} '),'psx_video_name':video[0]}
assert data['psx_vco_name']==data['psx_vco_target']
model=''.join(f'set {k} {{{v}}}\n' for k,v in data.items())
rpt.with_name('nominal-clock-model.tcl').write_text(model)
print(model)
