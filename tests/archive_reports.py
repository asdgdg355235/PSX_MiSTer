"""Collect build evidence for one Quartus worktree, including an unsuccessful fit."""
import argparse
import io
import subprocess
import tarfile
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("checkout",type=Path)
parser.add_argument("archive",type=Path)
args = parser.parse_args()
tree = args.checkout.resolve()
with tarfile.open(args.archive,"w:gz") as out:
    for command in (["rev-parse","HEAD"],["status","--short"],["diff","HEAD"]):
        raw = subprocess.check_output(["git","-C",str(tree),*command])
        entry = tarfile.TarInfo("git-"+command[0]+".txt")
        entry.size = len(raw)
        out.addfile(entry,io.BytesIO(raw))
    for pattern in ("PSX_Analog.qsf","PSX_Analog.qpf","sys/sys_native.tcl","sys/hdmi.qip",
                    "sys/native_vs_guard.v","sys/pll_cfg_native.qip","tests/modes/*","tests/local_reports.tcl",
                    "nominal-clock-model.tcl","nominal-clocks.rpt","expanded-timing.sdc",
                    "output_files/*.sof","output_files/*.rbf","*.sha256","PSX.qsf","PSX.sdc","PSX.qpf","sys/sys_top.sdc","sys/sys.qip",
                    "*.log","output_files/*.rpt","output_files/*.summary","output_files/*.smsg",
                    "files.qip","sys/sys.tcl","sys/sys_analog.tcl","sys/pll_q17.qip","rtl/pll.qip","rtl/pll2.qip","rtl/pll2/pll2_0002.v","rtl/pll/pll_0002.v",
                    "output_files/*.pin","timing/**/*.rpt","timing/**/*.txt","timing/**/*.sdc",
                    "netlist/*.vo","netlist/*.txt"):
        for path in sorted(tree.glob(pattern)):
            out.add(path,arcname=path.relative_to(tree))
