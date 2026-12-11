"""
symbolite.impl.libnumpy.real
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Translate symbolite.abstract.real
into values and functions defined in NumPy.

:copyright: 2023 by Symbolite Authors, see AUTHORS for more details.
:license: BSD, see LICENSE for more details.
"""

from __future__ import annotations

import operator as op
from functools import reduce
from typing import Any

import numpy as np

from ...core import Unsupported

# Comparison methods (not operator)
eq = op.eq
ne = op.ne

# Comparison
lt = op.lt
le = op.le
gt = op.gt
ge = op.ge

# Emulating numeric types
add = op.add
sub = op.sub
mul = op.mul
matmul = op.matmul
truediv = op.truediv
floordiv = op.floordiv
mod = op.mod
pow = op.pow
lshift = op.lshift
rshift = op.rshift
and_ = op.and_
xor = op.xor
or_ = op.or_


def _rev(func: Any) -> Any:
    def _internal(a: Any, b: Any) -> Any:
        return func(b, a)

    return _internal


# Reflective versions
radd = _rev(op.add)
rsub = _rev(op.sub)
rmul = _rev(op.mul)
rmatmul = _rev(op.matmul)
rtruediv = _rev(op.truediv)
rfloordiv = _rev(op.floordiv)
rmod = _rev(op.mod)
rpow = _rev(op.pow)
rlshift = _rev(op.lshift)
rrshift = _rev(op.rshift)
rand = _rev(op.and_)
rxor = _rev(op.xor)
ror = _rev(op.or_)

# Unary operators
neg = op.neg
pos = op.pos
invert = op.inv

abs = np.abs
acos = np.arccos
acosh = np.arccosh
asin = np.arcsin
asinh = np.arcsinh
atan = np.arctan
atan2 = np.arctan2
atanh = np.arctanh
ceil = np.ceil
comb = Unsupported
copysign = np.copysign
cos = np.cos
cosh = np.cosh
degrees = np.degrees
erf = Unsupported
erfc = Unsupported
exp = np.exp
expm1 = np.expm1
fabs = np.fabs
factorial = Unsupported
floor = np.floor
fmod = np.fmod
frexp = np.frexp
gamma = Unsupported


def hypot(*coordinates: Any, _hypot=np.hypot, _abs=np.abs) -> Any:
    """Match math.hypot's zero-or-more-coordinate public contract."""
    if not coordinates:
        return 0.0
    if len(coordinates) == 1:
        return _abs(coordinates[0])

    result = coordinates[0]
    for coordinate in coordinates[1:]:
        result = _hypot(result, coordinate)
    return result


isfinite = np.isfinite
isinf = np.isinf
isnan = np.isnan
isqrt = Unsupported
ldexp = np.ldexp
lgamma = Unsupported
log = np.log
log10 = np.log10
log1p = np.log1p
log2 = np.log2


def max(*values: Any, _reduce=reduce, _maximum=np.maximum) -> Any:
    """Elementwise largest of one or more values."""
    return _reduce(_maximum, values)


def piecewise(*args: Any, _select=np.select) -> Any:
    """Elementwise first value whose condition is true.

    Takes flat (value, condition, ..., otherwise) arguments.
    Every value is evaluated, as in numpy.select.
    """
    out = _select(list(args[1:-1:2]), list(args[0:-1:2]), args[-1])
    return out[()] if out.ndim == 0 else out


def min(*values: Any, _reduce=reduce, _minimum=np.minimum) -> Any:
    """Elementwise smallest of one or more values."""
    return _reduce(_minimum, values)


modf = np.modf
nextafter = np.nextafter
pow = np.power
radians = np.radians
remainder = np.remainder
sin = np.sin
sinh = np.sinh
sqrt = np.sqrt
tan = np.tan
tanh = np.tanh
trunc = np.trunc
ulp = Unsupported

e = np.e
inf = np.inf
pi = np.pi
nan = np.nan
tau = 2 * np.pi

Real = Unsupported

del np, reduce, Unsupported
