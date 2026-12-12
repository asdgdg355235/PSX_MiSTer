"""Generate the two synthetic MCLs also used by run_component."""
import sys
from pathlib import Path
import numpy as np
from mister_gamma.component import VERTICES, write_lut

out = Path(sys.argv[1])
write_lut(out/'identity.mcl', VERTICES*16)
stress = np.random.default_rng(23456).integers(0,4096,(4913,3))
stress[0], stress[-1] = (0,4095,0), (4095,0,4095)
write_lut(out/'stress.mcl', stress)
