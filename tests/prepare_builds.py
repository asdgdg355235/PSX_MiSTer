"""Create isolated future build trees without launching FPGA tools."""
from pathlib import Path
import argparse
import subprocess

base='94c0dec69e6c062b0790851d1ea0e68974f80726'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('destination',type=Path)
parser.add_argument('revision',help='tested feature commit')
args=parser.parse_args()
destination=args.destination.resolve()
repo=Path(__file__).resolve().parents[1]

def git(*args):
    return subprocess.check_output(['git','-C',repo,*args],text=True).strip()

feature=git('rev-parse','--verify',args.revision+'^{commit}')
git('merge-base','--is-ancestor',base,feature)
macro=b'set_global_assignment -name VERILOG_MACRO "MISTER_COMPONENT_LUT=1"'
configs=(('on',feature),('stock',base),('off',feature))
assert repo not in destination.parents and repo!=destination
destination.mkdir(parents=True,exist_ok=True)
assert not any((destination/name).exists() for name,_ in configs)
for name,rev in configs:
    project='PSX' if name=='stock' else 'PSX_Analog'
    tree=destination/name
    git('worktree','add','--detach',tree,rev)
    qsf=tree/(project+'.qsf')
    lines=qsf.read_bytes().splitlines(keepends=True)
    assert sum(line.strip()==macro for line in lines)==(name!='stock')
    if name=='off':
        lines=[line for line in lines if line.strip()!=macro]
    raw=b''.join(lines)
    assert b'SEED 1' in raw and b'GENERATE_RBF_FILE ON' in raw
    assert b'MISTER_DEBUG_NOHDMI' not in raw and raw.count(b'NUM_PARALLEL_PROCESSORS ALL')==1
    if name!='stock':
        assert b'MISTER_ANALOG_ONLY=1' in raw and b'MISTER_DUAL_SDRAM' not in raw
        assert b'MISTER_COMPONENT_M10K=1' in raw
        assert ('PROJECT_REVISION = "'+project+'"') in (tree/(project+'.qpf')).read_text()
    assert b'MISTER_FB=1' in raw and b'MISTER_DISABLE_ALSA=1' in raw
    qsf.write_bytes(raw)
    print(name,rev,'LUT',macro in raw,'seed 1, processors ALL',project)
on=(destination/'on'/(project+'.qsf')).read_bytes().splitlines(keepends=True)
assert b''.join(x for x in on if x.strip()!=macro)==(destination/'off'/(project+'.qsf')).read_bytes()
