"""Run the shuffled all-address test on both implementations with Icarus/cocotb."""
from pathlib import Path
import tempfile
from cocotb_tools.runner import get_runner, get_results

root = Path(__file__).resolve().parents[1]
for primitive in (False, True):
    with tempfile.TemporaryDirectory() as tmp:
        print("RAM model", "altsyncram" if primitive else "inferred", flush=True)
        runner = get_runner("icarus")
        sources = [root / "sys/component_lut.sv"]
        if primitive:
            sources.append(root / "tests/altsyncram_model.sv")
        runner.build(sources=sources, hdl_toplevel="component_lut", build_dir=tmp,
                     timescale=("1ns", "1ps"), defines={"MISTER_COMPONENT_M10K": 1} if primitive else {})
        result = runner.test(hdl_toplevel="component_lut", test_module="random_banks", test_dir=tmp)
        assert get_results(result) == (2, 0), result
