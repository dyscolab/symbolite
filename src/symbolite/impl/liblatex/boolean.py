"""
symbolite.impl.liblatex.boolean
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

LaTeX counterparts for ``symbolite.abstract.boolean``.

:copyright: 2023 by Symbolite Authors, see AUTHORS for more details.
:license: BSD, see LICENSE for more details.
"""

from __future__ import annotations

from typing import Any

from ._latexexpr import LatexExpr, _coerce, nest_sub_and_super_scripts

# Comparisons have precedence -5. Logical operators bind more loosely, and a
# combination nested in another one is always parenthesized, so that
# a \land b \lor c is never ambiguous.
_LOGICAL = -7


def _wrap(expr: LatexExpr, below: int) -> str:
    if expr.precedence < below:
        return f"\\left({expr.text}\\right)"
    return expr.text


def _binary(symbol: str) -> Any:
    def _operator(left: Any, right: Any) -> LatexExpr:
        a, b = _coerce(left), _coerce(right)
        return LatexExpr(f"{_wrap(a, -5)} {symbol} {_wrap(b, -5)}", _LOGICAL)

    return _operator


and_ = _binary("\\land")
or_ = _binary("\\lor")
xor = _binary("\\veebar")


def not_(value: Any) -> LatexExpr:
    # Parenthesize anything but a name or a literal: \lnot (a < b).
    return LatexExpr(f"\\lnot {_wrap(_coerce(value), 100)}", 2)


def Boolean(name: str) -> LatexExpr:
    return LatexExpr(nest_sub_and_super_scripts(name))


__all__ = ["Boolean", "and_", "not_", "or_", "xor"]
