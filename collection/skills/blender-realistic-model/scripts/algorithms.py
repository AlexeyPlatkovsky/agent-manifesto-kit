"""Numerical helpers for Blender builds. No scene access or file operations."""
import numpy as np


def resample_profile(points, count):
    """Resample a polyline at equal arc intervals, preserving both ends."""
    p = np.asarray(points, dtype=float)
    if p.ndim != 2 or len(p) < 2 or count < 2:
        raise ValueError("Supply at least two points and two output samples")
    d = np.r_[0., np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    if d[-1] == 0:
        raise ValueError("Zero-length profile")
    d, idx = np.unique(d, return_index=True)
    samples = np.linspace(0, d[-1], count)
    return np.column_stack([np.interp(samples, d, axis) for axis in p[idx].T])


def reduce_normals(rgb, factor=2):
    """Box-filter encoded tangent normals in [0,1] and restore unit length."""
    a = np.asarray(rgb, dtype=np.float32)
    if a.ndim != 3 or a.shape[-1] != 3 or not isinstance(factor, int) or factor < 1:
        raise ValueError("Expected H x W x 3 data and a positive integer factor")
    h, w, _ = a.shape
    if h % factor or w % factor:
        raise ValueError("Both dimensions must be divisible by factor")
    v = a.reshape(h//factor, factor, w//factor, factor, 3).mean(axis=(1, 3))*2-1
    length = np.linalg.norm(v, axis=-1, keepdims=True)
    n = np.divide(v, length, out=np.zeros_like(v), where=length>1e-7)
    n[length[..., 0] <= 1e-7] = (0, 0, 1)
    return n*.5+.5


def two_link_joint(base, target, pole, upper, lower):
    """Solve for an intermediate joint. All positions use one coordinate space."""
    base, target, pole = (np.asarray(x, dtype=float) for x in (base, target, pole))
    d = np.linalg.norm(target-base)
    if min(upper, lower) <= 0 or d == 0 or not abs(upper-lower) <= d <= upper+lower:
        raise ValueError("Invalid lengths, coincident endpoints or unreachable target")
    axis = (target-base)/d
    x = (upper**2-lower**2+d**2)/(2*d)
    y = np.sqrt(max(0., upper**2-x**2))
    center = base+x*axis
    if y == 0:
        return center
    perp = pole-base-np.dot(pole-base, axis)*axis
    length = np.linalg.norm(perp)
    if length < 1e-10*max(upper, lower):
        raise ValueError("Choose a pole away from the chain axis")
    return center+y*perp/length


def contact_offset(phase, stance, travel, lift):
    """Return a root-relative offset and planted flag for constant-speed travel."""
    if not 0 < stance < 1:
        raise ValueError("Stance fraction must lie strictly between 0 and 1")
    phase %= 1.
    t = max(0., (phase-stance)/(1.-stance))
    ease = t**3*(10+t*(-15+6*t))
    offset = (ease-phase+stance/2)*np.asarray(travel) + np.sin(np.pi*t)**2*np.asarray(lift)
    return offset, phase <= stance
