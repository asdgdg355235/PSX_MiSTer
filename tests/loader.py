"""Compile the existing Main config regression using PSX as the extended core."""
from pathlib import Path
import subprocess
import sys
import tempfile

main, profile = (Path(x).resolve() for x in sys.argv[1:])
assert '"PSX;SS3E000000:400000;"' in Path("PSX.sv").read_text()
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    original = (main/"tests/component/component_config_test.cpp").read_text()
    assert 'MegaDrive_component.cfg' in original
    test = tmp/"psx.cpp"
    test.write_text(original.replace("MegaDrive","PSX").replace('../../component_', 'component_'))
    subprocess.run(["c++","-std=c++14","-Wall","-Wextra","-Werror","-I.","-Ilib/miniz",
        "-Ilib/libchdr/include","component_file.cpp","component_config.cpp",test,
        "-o",tmp/"config"],cwd=main,check=True)
    subprocess.run([tmp/"config",profile],check=True)
    print("PASS PSX_component.cfg, extended enable, persistence, invalid profiles and unsupported cores")
