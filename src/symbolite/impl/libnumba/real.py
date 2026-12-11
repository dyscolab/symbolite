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
from numba.core import types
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


# A chain of conditional expressions on scalars, as in the right-hand side,
# and of numpy.where when some argument is an array, as in vectorized outputs.
@overload(piecewise)
def _piecewise_ovl(*args):
    if len(args) == 1:
        return lambda *args: args[0]
    if any(isinstance(a, types.Array) for a in args):
        return lambda *args: np.where(args[1], args[0], piecewise(*args[2:]))
    return lambda *args: args[0] if args[1] else piecewise(*args[2:])


del overload
