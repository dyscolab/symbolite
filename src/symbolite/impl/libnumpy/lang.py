"""
symbolite.impl.libnumpy.lang
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

NumPy-backed implementations for language primitives.

:copyright: 2023 by Symbolite Authors, see AUTHORS for more details.
:license: BSD, see LICENSE for more details.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any

from ..libstd.lang import *


def to_fraction(value: Fraction, libsl: Any) -> float:
    """NumPy arrays cannot hold fractions."""
    return float(value)
