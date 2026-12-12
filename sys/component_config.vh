// Evaluate in each compilation unit. Dual SDRAM owns the analog pins.
`ifdef MISTER_COMPONENT_LUT
`ifndef MISTER_DUAL_SDRAM
`define PSX_COMPONENT_ACTIVE
`endif
`endif
