#!/bin/bash
set -euo pipefail
python3 tests/fixtures.py "$OUT"
verilator --cc --exe --build -Wno-fatal --top-module pixels --Mdir "$OUT/pixels" sys/component_{lut,video}.sv sys/vga_out.sv tests/pixels.sv "$PWD/tests/exhaustive_lut.cpp"
files=("$CONVERTER/docs/component17/monitor3.mcl" "$OUT/identity.mcl" "$OUT/stress.mcl")
if [ -n "${PROFILE:-}" ];then files+=("$PROFILE");fi
for f in "${files[@]}";do
    python3 -c 'import hashlib,sys,zlib;d=open(sys.argv[1],"rb").read();c=zlib.crc32(d[16:]);assert c==int.from_bytes(d[12:16],"little");print(sys.argv[1],hashlib.sha256(d).hexdigest(),hex(c))' "$f"
    python3 tests/reference.py "$f" | "$OUT/pixels/Vpixels" "$f"
done
