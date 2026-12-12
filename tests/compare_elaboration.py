"""Compare complete PSX SystemVerilog diagnostics with a pinned upstream checkout.
Vendor IP and VHDL are treated as external modules by slang.
"""
import argparse
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def check(tree, includes, enabled, analog=False, hierarchy=None, dual=False):
    from pyslang.driver import Driver
    sources = [tree / "PSX.sv"]
    for ext in ("*.sv", "*.v"):
        sources.extend(sorted((tree / "rtl").rglob(ext)))
    for ext in ("*.sv", "*.v"):
        sources.extend(sorted((tree / "sys").glob(ext)))
    # Driver parses quoted filenames, including checkouts under paths containing spaces.
    args = ["--single-unit", "--compat", "vcs", "--ignore-unknown-modules",
            "-DMISTER_DISABLE_ALSA", "-DMISTER_DOWNSCALE_NN", "-DMISTER_FB", "--allow-use-before-declare", "--top", "sys_top", "--timescale=1ns/1ps",
            "--error-limit=0", *(f'-I"{p}"' for p in [tree,includes,tree/"rtl",tree/"sys"])]
    if dual: args.append('-DMISTER_DUAL_SDRAM')
    if analog:
        args.append("-DMISTER_ANALOG_ONLY")
    if enabled:
        args += ["-DMISTER_COMPONENT_LUT","-DMISTER_COMPONENT_M10K"]
    args += [f'"{p}"' for p in sources if "q13" not in str(p).lower()]
    driver = Driver()
    driver.addStandardArgs()
    assert driver.parseCommandLine("slang " + " ".join(args))
    assert driver.processOptions() and driver.parseAllSources()
    compilation = driver.createCompilation()
    if hierarchy is not None:
        from pyslang.ast import InstanceSymbol, UninstantiatedDefSymbol
        with hierarchy.open("w") as f:
            def visit(node):
                if isinstance(node, InstanceSymbol):
                    print(node.hierarchicalPath,node.definition.name,file=f)
                elif isinstance(node, UninstantiatedDefSymbol):
                    print(node.hierarchicalPath,node.definitionName,"external",file=f)
            compilation.getRoot().visit(visit)
    driver.reportCompilation(compilation,True)
    driver.reportDiagnostics(False)



if sys.argv[1]=='--emit':
    _,_,tree,tmp,mode,path=sys.argv
    check(Path(tree),Path(tmp),mode in ('on','hybrid'),mode in ('on','off'),Path(path),'dual' in mode)
    sys.exit()
out=Path(sys.argv[2])
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp)/'build_id.v').write_text('`define BUILD_DATE "test"\n')
    base={}
    for mode in ('stock','stockdual','single','dual','on','off','hybrid'):
        tree=sys.argv[1] if mode.startswith('stock') else '.'
        path=out/(mode+'.hierarchy')
        proc=subprocess.run([sys.executable,__file__,'--emit',tree,tmp,mode,path],capture_output=True,text=True,check=True)
        log=proc.stdout+proc.stderr
        (out/(mode+'.slang')).write_text(log)
        diagnostics=Counter((Path(f).name,k,msg) for f,k,msg in re.findall(r"^(.*?):\d+:\d+: (warning|error): (.*)$",log,re.M))
        assert 'Build ' in log and diagnostics
        if mode.startswith('stock'):base['dual' in mode]=diagnostics
        before=base['dual' in mode]
        print(mode,len(path.read_text().splitlines()),sum(diagnostics.values()),'added',diagnostics-before,'removed',before-diagnostics)
        assert not(diagnostics-before)
        if mode in ('single','dual'):
            expected=before.copy()
            expected[('PSX.sv','error','cannot assign to a net within a procedural context')]-=1
            assert diagnostics==expected
        paths={l.split()[0]:l.split()[1] for l in path.read_text().splitlines() if l.startswith('sys_top.')}
        if mode.startswith('stock'):base[mode]=paths
        if mode in ('single','dual'):assert paths==base['stock'+('dual' if mode=='dual' else '')]
        native=mode in ('on','off')
        if 'dual' not in mode:
            for leaf in ('emu.psx','emu.hps_ext','emu.sdram','emu.gamma','emu.hps_io','emu.pll','emu.pll2','emu.pll_cfg',
                         'audio_out.i2s','audio_out.toslink','audio_out.sd_l','audio_out.sd_r','audio_out.IIR_filter',
                         'pll_audio','sysmem','vgaclk_ddr','vga_osd','csync_vga','yc_out','hdmi_i2c'):
                assert 'sys_top.'+leaf in paths,leaf
            for leaf in ('ascal','hdmi_osd','pll_hdmi','pll_hdmi_adj','pll_cfg_hdmi','csync_hdmi','ar_muldiv','ddr_svc',
                         'HDMI_shadowmask','hdmi_clk_sw','hdmiclk_ddr','vga_clk_sw','vga_scaler_out','emu.video_freak.scale'):
                assert ('sys_top.'+leaf in paths)==(not native),leaf
            assert sum(v=='osd' for v in paths.values())==(1 if native else 2)
            assert sum(v in ('pll','pll2','pll_audio','pll_hdmi') for v in paths.values())==(3 if native else 4)
        assert sum(k.startswith('sys_top.vga_out.lut.bank[') and v=='altsyncram' for k,v in paths.items())==(8 if mode in ('on','hybrid') else 0)
        print('PASS',mode,len(paths),'connected hierarchy entries')
