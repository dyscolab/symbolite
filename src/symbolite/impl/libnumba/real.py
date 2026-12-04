"""
symbolite.impl.libnumba.real
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Translate symbolite.abstract.real
into values and functions defined in NumPy/Numba.

:copyright: 2023 by Symbolite Authors, see AUTHORS for more details.
:license: BSD, see LICENSE for more details.
"""

from __future__ import annotations

import numpy as np
from numba.core.extending import overload

from ..libnumpy.real import *


# Numba cannot compile the loops over values of different types in libnumpy.
@overload(max)
def _max_ovl(*values):
    if len(values) == 1:
        return lambda *values: values[0]
    return lambda *values: np.maximum(values[0], max(*values[1:]))


@overload(min)
def _min_ovl(*values):
    if len(values) == 1:
        return lambda *values: values[0]
    return lambda *values: np.minimum(values[0], min(*values[1:]))


del overload
