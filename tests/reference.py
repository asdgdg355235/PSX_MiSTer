"""Stream the pinned converter's 12-bit triples in RGB888 order."""
from mister_gamma.component import Geometry, read_lut
import numpy as np
import sys
table=read_lut(sys.argv[1])
green, blue=np.indices((256,256)).reshape(2,-1)
for red in range(256):
    rgb=np.column_stack((np.full_like(green,red),green,blue))
    values=Geometry.from_rgb(rgb).interpolate(table)
    assert values.shape==(65536,3) and values.min()>=0 and values.max()<=4095
    sys.stdout.buffer.write(values.astype(np.uint16).tobytes())
