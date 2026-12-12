"""Check independent port clocks and dense parity banks in the mapped Yosys JSON."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

top = json.loads(Path(sys.argv[1]).read_text())["modules"]["component_resource"]
counts = Counter(cell["type"] for cell in top["cells"].values())
assert counts["altsyncram"] == 8 and counts["MISTRAL_MUL18X18"] == 9
assert not any("MLAB" in cell for cell in counts)
depths = []
for name, cell in top["cells"].items():
    if cell["type"] != "altsyncram":
        continue
    ports, params = cell["connections"], cell["parameters"]
    assert ports["clock0"] == top["ports"]["wr_clk"]["bits"]
    assert ports["clock1"] == top["ports"]["clk"]["bits"]
    assert ports["clock0"] != ports["clock1"]
    assert params["ram_block_type"] == "M10K" and params["address_reg_b"] == "CLOCK1"
    assert int(params["width_a"],2)==int(params["width_b"],2)==36
    bank = int(re.search(r"bank\[(\d+)\]", name)[1])
    depth = (729,648,648,576,648,576,576,512)[bank]
    for side in ("a", "b"):
        width = 9 if bank == 7 else 10
        bits = ports["address_" + side]
        assert int(params["widthad_" + side],2) == len(bits) == len(set(bits)) == width
        assert all(isinstance(bit, int) for bit in bits), (name, bits)
        assert int(params["numwords_" + side],2) == depth
    depths.append(depth)
assert sorted(depths)==[512,576,576,576,648,648,648,729]
print("Bank depths",sorted(depths),"payload bits",36*sum(depths))
print("256x40 depth-tiling estimate before device packing",sum((depth+255)//256 for depth in depths))
print(dict(sorted(counts.items())))

if len(sys.argv) > 2:
    inferred = json.loads(Path(sys.argv[2]).read_text())["modules"]["component_lut"]
    memories = {n: c for n, c in inferred["cells"].items() if c["type"] == "$mem_v2"}
    assert len(memories) == 8
    for bank, depth in enumerate((729,648,648,576,648,576,576,512)):
        cell = memories[f"bank[{bank}].mem"]
        params, conn = cell["parameters"], cell["connections"]
        width = 9 if bank == 7 else 10
        assert int(params["WIDTH"],2) == 36 and int(params["SIZE"],2) == depth
        assert int(params["ABITS"],2) == width
        for port, clock in (("RD","clk"), ("WR","wr_clk")):
            assert int(params[port+"_CLK_ENABLE"], 2) == 1
            assert conn[port+"_CLK"] == inferred["ports"][clock]["bits"]
            bits = conn[port+"_ADDR"]
            assert len(bits) == len(set(bits)) == width and all(isinstance(v, int) for v in bits)
    print("PASS inferred dual-clock memories match primitive port widths, clock sources and depths")
