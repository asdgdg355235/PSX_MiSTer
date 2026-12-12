set -eu
verilator --cc --exe --build --top-module native_vs_guard --Mdir "$OUT/timeout" sys/native_vs_guard.v "$PWD/tests/analog/timeout.cpp"
"$OUT/timeout/Vnative_vs_guard"
