"""Exercise the packaged Android interpreter and the reflected Freedoom game mode."""

import sys

import numpy as np

import ue
from doom.common import MODE


def verify(_args: list[str]) -> dict[str, str | float]:
    nonce = ue.get_param("AndroidProbe")
    if not nonce:
        raise ValueError("AndroidProbe launch nonce is required")
    if sys.platform != "android" or sys.version_info[:2] != (3, 14):
        raise RuntimeError(f"Expected Android CPython 3.14, found {sys.platform} {sys.version}")
    if ue.find_object(MODE) is None:
        raise RuntimeError(f"ScriptCore did not register {MODE}")
    transform = ue.Transform()
    transform.translation = ue.Vector(3.0, 4.0, 0.0)
    magnitude = float(np.linalg.norm(transform.translation))
    if magnitude != 5.0:
        raise RuntimeError(f"Unexpected UnrealPy/NumPy vector magnitude: {magnitude}")
    return {
        "nonce": nonce,
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "class": MODE,
        "vector_length": magnitude,
    }
