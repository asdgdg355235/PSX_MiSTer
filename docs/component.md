# PSX native component output

`PSX_Analog` targets the MiSTer Pi with one SDRAM module and the A/V Pro board. The FPGA device is `5CSEBA6U23I7`. This source release still needs Quartus and hardware validation. No PSX programming file accompanies it.

| Project | Native component table | Display |
|---|---|---|
| PSX | Absent | Original single-SDRAM project with HDMI |
| PSX_DualSDRAM | Absent | Original dual-SDRAM project with HDMI |
| PSX_Analog | Enabled by default | Native analog, HDMI transmitter I²C retained |
| PSX_Analog without MISTER_COMPONENT_LUT | Absent | Same analog project, original pixel latency |

The analog project keeps `MISTER_FB` because `emu` requires the framebuffer ports. It clamps display routing locally, even if a saved configuration requests DDR3 Framebuffer, FB Color, VRAMViewer, 480i to 480p Hack, Sync 480i for HDMI or HDMI deinterlacing. The GPU continues native line fetching. Fast-forward, scaled VGA, Direct Video and HDMI output are unavailable. The joystick slot stays in place. The core leaves the saved status bits alone.

## Video and upload

`PSX.sv` passes the output of `video_aspect` through the original `gamma_corr`. On each rising pixel enable, gamma captures a new input and emits the preceding captured pixel on two lanes. The legacy lane keeps gamma. The correction lane takes the corresponding pre-gamma RGB888 sample. Both receive scanlines and the same native OSD overlay. The GPU still owns texture filtering, 15-bit dithering, 24-bit display, cropping and interlace.

Only a valid, enabled table on the native YPbPr route selects corrected pixels. RGB and legacy component bypass use the matched seven-stage encoder, four video clocks later than stock. YC bypasses this stage. A GunCon on SNAC needs the same relative sync timing, so the XOR tap gets four video registers before its original system-clock sample, except on YC. The feature-off project omits the delay. No extra frame or line memory is required.

The 29,494-byte MCL3 v1 file contains a 16-byte header and 4,913 Y/Pb/Pr triples, each stored as three little-endian words with 12 significant bits. Eight parity banks hold 176,868 bits. The uploader uses the 33.8688 MHz system clock. The native video PLL drives the read ports. A request crosses two registers and takes effect on rising native VS. Acknowledgement stays asserted while previously selected pixels drain. Reset blocks an old request even if the system PLL stops before the video PLL. A video PLL configuration write blanks the encoder and leaves the table intact.

The loader uses 0x6D for capability (0xC301) and retained-table control, 0x6E for status, 0x6F for BEGIN, 0x70 for DATA, 0x71 for CRC commit and 0x72 for invalidation. A complete transfer has 154 DATA chunks. The existing CD decoder keeps 0x34 and 0x35. Only an outstanding WAIT_VSYNC command can get a recovery acknowledgement from the independent 50 MHz guard.

| DAC channel | Upper six | Lower two |
|---|---|---|
| Pr | VGA_R | SDIO_DAT[3:2] |
| Y | VGA_G | SDIO_CLK, SDIO_CMD |
| Pb | VGA_B | SDIO_DAT[1:0] |

`vgaclk_ddr` drives LED_USER from the native video clock with high-phase data 0 and low-phase data 1. SD ownership and the analog-disable signals still govern the pins. The outputs use eight simultaneous bits per channel without PWM. Component black is Pr/Y/Pb = 128/0/128. The audio PLL and internal I²S, sigma-delta and S/PDIF paths remain connected. HDMI clock, picture and serial audio outputs are inactive.

## Independent regression

Start in the feature checkout. Use absolute paths to the pinned references. The script creates OUT and records commands and logs. Provide Verilator, Icarus Verilog, GHDL with synthesis, Yosys with Intel ALM support, SBY, ABC, Z3, Tcl, C/C++, Python, pyslang, cocotb and NumPy. The converter's Python dependencies must be importable.

```bash
export STOCK="$PWD/../psx-stock"
git worktree add --detach "$STOCK" 94c0dec69e6c062b0790851d1ea0e68974f80726
export MAIN="$PWD/../Main_MiSTer"              # 11eb99665f0393b57f6a8885d8ce713d899d0b9d
export CONVERTER="$PWD/../Misterfpga-ICC-profile-converter"  # da95c45992dc3e0f54cd56b89460b368515d5146
export SATURN="$PWD/../Saturn_MiSTer"         # c4cb2c2b4d39d409049b432bf7d72958e6a2d355
export OUT="$PWD/../psx-run"
# Optional additional fixture
# export PROFILE=/path/to/Toshiba36A42-IO8.mcl
bash tests/run_all.sh
bash tests/gpu.sh >"$OUT/direct-ghdl.log" 2>&1
```

The fast raster test feeds GHDL-synthesized GPU video logic to Verilator and compares both actual aspect/gamma paths. The longer GHDL test uses a simulation-only initial reset on the video synchronizers. Both replace the vendor dither RAM with a synchronous model and inject line data. The DDR and sound tests extract specific VHDL processes. The host tests mock the HPS transfer and external services. Stock-relative slang diagnostics include inherited errors. These tests cover interfaces. They do not run a complete console, a CD image or the ARM executable.

## Future FPGA workflow

Use this section only during the separate Quartus validation task. The preparation command creates three detached worktrees without invoking the compiler.

```bash
python3 tests/prepare_builds.py ../psx-builds "$(git rev-parse HEAD)"
```

Keep seed 1, processors ALL, the common optimization assignments and the original ordinary QSF. Omit the LUT macro entirely for off. With Quartus Prime Lite 17.0.0 Build 595 and Cyclone V support, run each group separately. Finish and archive one build before starting the next. Stop on a failed stage, preserve the log and collect the available evidence with the archive script.

```bash
set -eo pipefail
scripts="$PWD/tests"
builds="$(realpath ../psx-builds)"
for mode in on stock off; do
  (
    cd "$builds/$mode"
    if [ "$mode" = stock ]; then
      quartus_sh --flow compile PSX 2>&1 | tee compile.log
      PSX_PROJECT=PSX quartus_sta -t "$scripts/local_reports.tcl" 2>&1 | tee nominal.log
      sha256sum output_files/PSX.{sof,rbf} > programming.sha256
    else
      quartus_sh --flow compile PSX_Analog 2>&1 | tee compile.log
      bash tests/analog/postfit.sh
    fi
    python3 "$scripts/archive_reports.py" . "$builds/$mode-reports.tar.gz"
  )
done
```

Verify all 4,913 vertices after mapping. Banks 0 through 7 need depths 729, 648, 648, 576, 648, 576, 576 and 512, all 36 bits wide. Both addresses have ten bits except bank 7, which needs nine. Count physical blocks per bank and inspect upper address connections. Check the three remaining PLLs, CDC synchronizers and DAC pins. Compare on minus off for incremental LUT cost. Compare off against the original with HDMI separately.

The analog revision uses the generated divide-by-eight video counter. The ordinary revision retains its original divide-by-five constraint. Check `nominal-clocks.rpt` before using either scenario. The model checks clock names, source, phase and ratio, then changes only the video VCO in the timing model. Review derived uncertainty and setup, hold, recovery, removal, transfers and unconstrained paths at every operating corner. The inherited LED and VGA false paths and absent external SDIO DAC delays leave board timing open. Measure the 24 data signals against the forwarded clock.

## Installation after validation

Keep the stock MiSTer executable and ordinary PSX core. The following layout assumes separately validated programming files.

```text
/media/fat/
├── MiSTer
├── MiSTer_groovy
├── MiSTer_component
├── MiSTer.ini
├── _Console/
│   ├── NES-component-on.rbf
│   ├── MegaDrive-component-on.rbf
│   ├── Saturn-analog-component-on.rbf
│   └── PSX-analog-component-on.rbf
├── config/
│   └── PSX_component.cfg
└── gamma/
    └── Toshiba36A42-IO8.mcl
```

The first field of CONF_STR is PSX. Main reads this field before parsing the INI. The following section also matches the ordinary core with the same internal name. Without a name override the loader saves the profile path and enable bit in `config/PSX_component.cfg`. Let Main create the file.

```ini
[PSX]
main=MiSTer_component
vga_mode=ypbpr
vga_scaler=0
forced_scandoubler=0
direct_video=0
```

Select the MCL file in the component menu. Check the Active status after VS. Toggle the table, reload the core and verify the saved selection. Turn off **Dither 24 Bit for VGA** for color measurements. Keep the separate PlayStation **Dithering** option at the desired game setting.

1. Use a display or capture instrument compatible with the current raster. Cold boot through the BIOS, change regions and check the first picture, blanking and neutral black.
2. Run grayscale, primary and chroma ramps. Scope all lower bits against the upper six and LED_USER. Check both sync outputs, storage ownership, analog disable and profile changes.
3. Switch among 256, 320, 368, 512 and 640 widths in PAL and NTSC. Check 240p/480i and 288p/576i where supported, both fields, cropping, OSD, 15-bit gradients, texture filtering, 24-bit FMV and Render 24 Bit.
4. Test CHD and CUE/BIN, a disc change and upload during activity. Read and write both cards. Save, change scene, restore and check VRAM, audio and controls.
5. Compare SPU stereo, XA and CD-DA with the ordinary core. Check I²S, analog and S/PDIF. Test DualShock, SNAC, GunCon aim and Justifier IRQ with separate and composite sync.
6. Restore the original PSX INI settings or remove the per-core override and reload the ordinary HDMI project. Confirm HDMI, framebuffer choices, fast-forward and the stock MiSTer executable.
