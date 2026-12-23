"""Motion laws of the sliding covers (same as ../base.py). BACK: front visor on the way back (lost motion used up on the other side)."""
import math, os
import numpy as np
from scipy.interpolate import PchipInterpolator
BACK = bool(int(os.environ.get("VISOR_BACK", "0")))
_s = PchipInterpolator([-10, 44, 47, 50, 55, 60, 70, 80, 90, 95, 100, 105], [0, 0, .6, 1.8, 3.4, 5.0, 8.3, 11.8, 15.8, 18.1, 20.6, 23.4])
D = np.array([0, .2, math.sqrt(1 - .04)]); U = np.array([.3, .75, .6]); U = U / np.linalg.norm(U); RATIO, LAG = .39, 19.0
AX = (-8.0, 6.0); SIGN = -1.0
def shutter(t): return float(max(0, _s(min(t, 105)))) if t > 44 else 0.0
def cuff(t): return RATIO * shutter(t)
def visor(t): return min(max(0, 50 - LAG), t / 2) if BACK and t > 0 else (max(0.0, t / 2 - LAG) if t >= 0 else t / 2)
def _m(v): M = np.eye(4); M[:3, 3] = v; return M
def sliders(t):
    a = math.radians(SIGN * visor(t)); c, s = math.cos(a), math.sin(a); y, z = AX
    return dict(shutter=_m(shutter(t) * D), cuff=_m(cuff(t) * U), visor=np.array([[1, 0, 0, 0], [0, c, -s, y - c * y + s * z], [0, s, c, z - s * y - c * z], [0, 0, 0, 1.0]]))
