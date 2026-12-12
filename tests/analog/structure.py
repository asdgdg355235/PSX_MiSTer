"""Synthesize real top-level control/routing. Vendor and VHDL cells remain boundaries."""
from pathlib import Path
from collections import Counter
import json, os, re, subprocess as sp,sys
out=Path(sys.argv[1]).resolve()
out.mkdir(exist_ok=True,parents=True)
root=Path.cwd()
for mode in ('stock','hdmi','analog','off'):
    stock=mode=='stock'
    native=mode in ('analog','off')
    os.chdir(Path(os.environ['STOCK']) if stock else root)
    flags='-DMISTER_DISABLE_ALSA -DMISTER_FB -DMISTER_DOWNSCALE_NN -DMISTER_COMPONENT_M10K'
    if mode=='analog':flags+=' -DMISTER_COMPONENT_LUT'
    if stock:flags=flags.replace(' -DMISTER_COMPONENT_M10K','')
    if native:flags+=' -DMISTER_ANALOG_ONLY'
    # Yosys frontend does not support initial values inside always blocks.
    # Move these unique static declarations to module scope with initializers intact.
    src=Path('sys/sys_top.v').read_text()
    declarations=[]
    def hoist(m):
        declarations.append(m[0].strip())
        return ''
    src=re.sub(r'^\s*reg\s+(?:\[\d+:0\]\s+)?(?:btn_up|btn_en|cnt|gotd|custd|old_wait|line_cnt|sync_line|hs_cnt)\s*=\s*0.*?;',hoist,src,flags=re.M)
    assert len(declarations)==9
    src=src.replace('wire SD_CS,','\n'.join(declarations)+'\nwire SD_CS,')
    (out/'top.v').write_text(src)
    osd=Path("sys/osd.v").read_text()
    declarations.clear()
    osd=re.sub(r'^\s*reg\s+(?:\[21:0\]\s+)?(?:cnt|highres)\s*= 0;',hoist,osd,flags=re.M)
    assert len(declarations)==2
    (out/"osd.v").write_text(osd.replace("reg [21:0] osd_h;", "\n".join(declarations)+"\nreg [21:0] osd_h;"))
    sources=f'sys/native_vs_guard.v sys/scanlines.v "{out}/osd.v" sys/vga_out.sv sys/component_lut.sv sys/component_video.sv sys/component_upload.sv'
    if stock:sources=f'sys/scanlines.v "{out}/osd.v" sys/vga_out.sv'
    ys=f'read_verilog -sv {flags} "{out}/top.v" {sources}; hierarchy -top sys_top; proc; opt; memory_dff; memory_collect; stat; write_json "{out}/{mode}.json"'
    with (out/(mode+'.log')).open('w') as f:sp.run(['yosys','-p',ys],stdout=f,stderr=sp.STDOUT,check=True)
    modules=json.loads((out/(mode+'.json')).read_text())['modules']
    top=modules['sys_top']
    cells=top['cells']
    print(mode, [(i,c['type']) for i,c in cells.items() if not i.startswith('$')])
    removed=set('ascal hdmi_osd pll_hdmi_adj HDMI_shadowmask pll_cfg_hdmi pll_hdmi csync_hdmi hdmiclk_ddr hdmi_clk_sw vga_clk_sw vga_scaler_out ar_muldiv ddr_svc'.split())
    assert removed.intersection(cells)==(removed if not native else set())
    assert {'vga_osd','csync_vga','vgaclk_ddr','sysmem','emu','audio_out','pll_audio','yc_out','hdmi_i2c'}<=cells.keys()
    assert any('dv_data' in name for name in top['netnames'])==(not native)
    assert ('component_lut' in modules)==('lut_control' in cells)==(mode=='analog')
    counts=Counter()
    def walk(mod):
        for cell in modules[mod]['cells'].values():
            t=cell['type']
            if t in modules:
                walk(t)
            else:
                counts[t]+=1
                if 'dff' in t:counts['register bits']+=len(cell['connections']['Q'])
                if t=='$mem_v2':
                    counts['array bits']+=int(cell['parameters']['SIZE'],2)*int(cell['parameters']['WIDTH'],2)
    walk('sys_top')
    if stock:
        stock_counts=counts
        stock_instances={k:v['type'] for k,v in cells.items() if not k.startswith('$')}
    if mode=='hdmi':
        assert counts==stock_counts, (counts-stock_counts,stock_counts-counts)
        assert stock_instances=={k:v['type'] for k,v in cells.items() if not k.startswith('$')}
    print('Recursive partial synthesis',dict(sorted(counts.items())))
    assert counts['altsyncram']==(8 if mode=='analog' else 0)
    if mode=='analog':
        lut=modules['component_lut']
        for i,n in enumerate([729,648,648,576,648,576,576,512]):
            cell=lut['cells'][f'bank[{i}].ram']
            c=cell['connections']
            p=cell['parameters']
            assert p['ram_block_type']=='M10K' and p['operation_mode']=='DUAL_PORT'
            for side in 'ab':
                address=c['address_'+side]
                assert len(address)==len(set(address))==int(p['widthad_'+side],2)==(9 if i==7 else 10)
                assert all(isinstance(bit,int) for bit in address)
                assert int(p['numwords_'+side],2)==n and int(p['width_'+side],2)==36
            for idx,name in enumerate(['wr_clk','clk']):
                assert c['clock'+str(idx)]==lut['ports'][name]['bits']
            print('bank',i,n,'x36',c['address_a'],c['address_b'])
    if native:
        def net(key):return top['netnames'][key]['bits']
        def port(name,key):return cells[name]['connections'][key]
        assert port('emu','HPS_BUS')[44:46]==net('vs_fix')+net('f1')
        assert port('interrupts','irq')[:1]==net('vs_fix') and net('gp_in')[20]=='0'
        assert port('vgaclk_ddr','outclock')==net('clk_vid')
        assert port('vgaclk_ddr','dataout')==net('LED_USER')
        assert port('vgaclk_ddr','datain_h')==['0'] and port('vgaclk_ddr','datain_l')==['1']
        assert port('emu','FB_LL')==port('emu','FB_VBL')==['0']
        assert net('vga_fb')==net('vga_scaler')==['0']
        assert port('emu','DDRAM_CLK')==port('sysmem','ram1_clk')
        if mode=='analog':
            assert port('lut_control','sys_clk')==port('emu','HPS_BUS')[36:37]
            assert port('lut_control','vid_clk')==net('clk_vid')==port('vga_out','clk')
            assert port('vga_out','wr_clk')==net('clk_sys')!=net('clk_vid')
        for key in ('vbuf','ram2'):
            for op in ('read','write'): assert port('sysmem',key+'_'+op)==['0']
        for key in ('HDMI_TX_D','HDMI_TX_CLK','HDMI_TX_DE','HDMI_TX_HS','HDMI_TX_VS','HDMI_SCLK','HDMI_LRCLK','HDMI_MCLK','HDMI_I2S'):
            assert set(net(key))=={'0'}
        for key in ('i2s_data','i2s_lrclk','i2s_bclk'): assert isinstance(port('audio_out',key)[0],int)
    if native:
        # Every possible request from a removed client is a literal zero in
        # the optimized graph, independent of clocks, addresses and HPS state.
        for key in ['read','write','address','burstcount','byteenable','writedata']:
            for client in ['ram2','vbuf']:
                bits=port('sysmem',client+'_'+key)
                if key=='burstcount':assert bits==['1']+['0']*7
                else:assert set(bits)=={'0'}
    print('PASS',mode)
