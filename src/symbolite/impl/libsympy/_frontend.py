"""
symbolite.impl.libsympy._frontend
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Convert SymPy expressions into symbolite expressions.

:copyright: 2023 by Symbolite Authors, see AUTHORS for more details.
:license: BSD, see LICENSE for more details.
"""

from collections.abc import Callable
from fractions import Fraction
from functools import reduce
from typing import Any

import sympy as sy

from ...abstract import boolean, real
from ...core import Unsupported
from ...core.value import Name
from ...ops._translate_from import KEEP
from ...ops._translate_from import Frontend as _Frontend


def _nary(function: Callable[[Any, Any], Any]) -> Callable[..., Any]:
    """Apply a binary function to any number of arguments, from the left."""

    def build(*args: Any) -> Any:
        return reduce(function, args)

    return build


_mul = _nary(real.mul)


def _scaled(*args: Any) -> Any:
    """Product of all the arguments but the last, which divides it."""
    *factors, denominator = args
    return real.truediv(_mul(*factors), denominator)


def _reciprocal(function: Callable[..., Any]) -> Callable[..., Any]:
    def build(*args: Any) -> Any:
        return real.truediv(1, function(*args))

    return build


def _flat_piecewise(*args: Any) -> Any:
    """From (value, condition, ..., value, True), with an even number of arguments."""
    if len(args) == 2:
        return args[0]
    return real.piecewise.from_call_args(*args[:-1])


_CONSTANTS: dict[Any, Any] = {
    sy.pi: real.pi,
    sy.E: real.e,
    sy.oo: real.inf,
    -sy.oo: real.neg(real.inf),
    sy.nan: real.nan,
    sy.true: True,
    sy.false: False,
}

# Sums, products, powers and Piecewise need more than their class: see operation.
_FUNCTIONS: dict[type[Any], Callable[..., Any]] = {
    sy.Abs: real.abs,
    sy.acos: real.acos,
    sy.acosh: real.acosh,
    sy.asin: real.asin,
    sy.asinh: real.asinh,
    sy.atan: real.atan,
    sy.atan2: real.atan2,
    sy.atanh: real.atanh,
    sy.ceiling: real.ceil,
    sy.cos: real.cos,
    sy.cosh: real.cosh,
    sy.erf: real.erf,
    sy.erfc: real.erfc,
    sy.exp: real.exp,
    sy.floor: real.floor,
    sy.gamma: real.gamma,
    sy.log: real.log,
    sy.loggamma: real.lgamma,
    sy.Max: real.max,
    sy.Min: real.min,
    # Both take the sign of the divisor, unlike real.fmod.
    sy.Mod: real.mod,
    sy.sin: real.sin,
    sy.sinh: real.sinh,
    sy.tan: real.tan,
    sy.tanh: real.tanh,
    sy.Eq: real.eq,
    sy.Ne: real.ne,
    sy.Lt: real.lt,
    sy.Le: real.le,
    sy.Gt: real.gt,
    sy.Ge: real.ge,
    sy.And: _nary(boolean.and_),
    sy.Or: _nary(boolean.or_),
    sy.Xor: _nary(boolean.xor),
    sy.Not: boolean.not_,
}


class Frontend(_Frontend[Any]):
    """Interpretation of SymPy expressions, for translate_from."""

    def __init__(self) -> None:
        self._symbols: dict[str, Any] = {}

    def root(self, expr: Any) -> Any:
        if isinstance(expr, str):
            # sympify would evaluate it.
            raise TypeError("expected a SymPy expression, not a string")
        root = sy.sympify(expr)
        if not isinstance(root, sy.Basic):
            raise TypeError(f"expected a SymPy expression, got {expr!r}")
        return root

    def check_key(self, key: Any) -> None:
        if not isinstance(key, sy.Basic):
            raise TypeError(
                f"the keys of symbols must be SymPy expressions, got {key!r}"
            )

    def key(self, node: Any) -> Any:
        return node

    def atom(self, node: Any) -> Any:
        if node.is_Symbol:
            return self._symbol(node)
        if node.is_Integer:
            return int(node)
        if node.is_Rational:
            return Fraction(int(node.p), int(node.q))
        if node.is_Float:
            return float(node)
        if node.args:
            return KEEP
        if node in _CONSTANTS:
            return _CONSTANTS[node]
        raise Unsupported(f"SymPy's {node} has no symbolite equivalent")

    def _symbol(self, node: Any) -> real.Real:
        if node.is_extended_real is False:
            raise Unsupported(
                f"the SymPy symbol {node} is not real; "
                "use the symbols argument to choose what replaces it"
            )
        first = self._symbols.setdefault(node.name, node)
        if first != node:
            raise ValueError(
                f"different SymPy symbols are named {node.name!r} (they may have "
                "different assumptions, such as real=True); "
                "use the symbols argument to tell them apart"
            )
        # As a string, a dot in the name would be read as a namespace.
        return real.Real(Name(node.name, ""))

    def operation(self, node: Any) -> tuple[Callable[..., Any], tuple[Any, ...]]:
        args = node.args
        if node.is_Add:
            return _nary(real.add), args
        if node.is_Mul:
            first, *rest = args
            if first.is_Rational and not first.is_Integer and rest:
                # x/3 instead of (1/3)*x, which reads worse and rounds 1/3.
                numerator = () if first.p == 1 else (sy.Integer(first.p),)
                return _scaled, (*numerator, *rest, sy.Integer(first.q))
            return _mul, args
        if node.is_Pow:
            return self._power(*args)
        if isinstance(node, sy.Piecewise):
            if args[-1].cond is not sy.true:
                raise Unsupported(
                    f"{node} has no value when all its conditions are false; "
                    "end it with a (value, True) piece"
                )
            return _flat_piecewise, tuple(x for piece in args for x in piece.args)
        if node.func in _FUNCTIONS:
            return _FUNCTIONS[node.func], args
        raise Unsupported(
            f"SymPy's {node.func.__name__} has no symbolite equivalent; "
            "rewrite the expression or use the symbols argument to replace it"
        )

    @staticmethod
    def _power(base: Any, exponent: Any) -> tuple[Callable[..., Any], tuple[Any, ...]]:
        # SymPy writes 1/x as x**-1, which NumPy rejects for integer arrays.
        reciprocal = bool(exponent.is_Rational and exponent.is_negative)
        if reciprocal:
            exponent = -exponent
        function: Callable[..., Any]
        operands: tuple[Any, ...]
        if exponent == sy.S.Half:
            function, operands = real.sqrt, (base,)
        elif reciprocal and exponent == 1:
            return _scaled, (sy.S.One, base)
        else:
            function, operands = real.pow_op, (base, exponent)
        return (_reciprocal(function) if reciprocal else function), operands
