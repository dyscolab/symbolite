"""
symbolite.ops._translate_from
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Build symbolite expressions from the expression trees of other libraries.

This is the counterpart of translate. A backend mirrors the names that symbolite
declares, but each foreign library has its own vocabulary, so a Frontend states
explicitly what every foreign node means.

:copyright: 2023 by Symbolite Authors, see AUTHORS for more details.
:license: BSD, see LICENSE for more details.
"""

import types
from abc import ABC, abstractmethod
from collections.abc import Callable, Hashable, Mapping
from typing import Any

from ..core import Unsupported
from ._traversal import KEEP, Layer, _fold


class Frontend[N](ABC):
    """Interpretation of the nodes of a foreign expression tree.

    A backend module supports importing by defining a subclass named Frontend.
    The methods look at one node at a time: translate_from does the traversal. They
    raise Unsupported for nodes without a symbolite equivalent. An instance is used
    for a single import, so it can keep state about it.
    """

    def root(self, expr: Any) -> N:
        """Validate the expression to import, and return its root node."""
        return expr

    def check_key(self, key: Any) -> None:
        """Raise TypeError if key can never match a node in the ``symbols`` mapping."""

    def key(self, node: N) -> Hashable | None:
        """What identifies node in the ``symbols`` mapping, or None if nothing does."""
        return None

    @abstractmethod
    def atom(self, node: N) -> Any:
        """The value of a symbol, number or constant, or KEEP for an operation."""

    @abstractmethod
    def operation(self, node: N) -> tuple[Callable[..., Any], tuple[N, ...]]:
        """The function that builds an operation, and the foreign operands it takes."""


def translate_from(
    expr: Any, libsl: types.ModuleType, symbols: Mapping[Any, Any] | None = None
) -> Any:
    """Convert an expression of another library into a symbolite expression.

    This is the opposite of translate.

    Parameters
    ----------
    expr
        expression of the library behind ``libsl``, such as a SymPy expression.
    libsl
        implementation module. It must support importing, as libsympy does.
    symbols
        what replaces each symbol of ``expr``, or any other subexpression, such as
        ``f(t)`` in SymPy. Other symbols become a ``Real`` with the same name.

    Raises
    ------
    Unsupported
        if ``libsl`` does not support importing, or if a part of the expression has
        no symbolite equivalent. In SymPy, this includes ``sec(x)``, the imaginary
        unit, symbols that are not real and a ``Piecewise`` without a default value.
    ValueError
        if different symbols have the same name.

    Notes
    -----
    The result has the form in which the library stores the expression: SymPy
    stores ``x - y`` as ``x + -1 * y``.

    SymPy symbols become ``Real`` whatever their assumptions, and ``translate``
    writes a ``Real`` as ``sympy.Symbol(name, real=True)``. SymPy does not consider
    it equal to ``sympy.Symbol(name)``: differentiate or substitute the result of a
    round trip with respect to the symbol with ``real=True``. Rational numbers stay
    exact, and SymPy floats become Python floats, whatever their precision.

    The traversal is iterative, so deep expressions do not hit the recursion limit.

    Examples
    --------
    >>> import sympy
    >>> from symbolite import Real, translate_from
    >>> from symbolite.impl import libsympy
    >>> from symbolite.ops import as_code
    >>> x, k = sympy.symbols("x k")
    >>> as_code(translate_from(sympy.diff(k * sympy.sin(x), x), libsympy))
    'k * real.cos(x)'
    >>> as_code(translate_from(k * x, libsympy, {k: Real("rate")}))
    'rate * x'
    """
    frontend_class = getattr(libsl, "Frontend", None)
    if frontend_class is None:
        raise Unsupported(f"importing from {libsl.__name__} is not supported")
    frontend: Frontend[Any] = frontend_class()
    replacements = {} if symbols is None else symbols
    for key in replacements:
        frontend.check_key(key)

    def visit(node: Any) -> Any:
        if replacements:
            key = frontend.key(node)
            if key is not None and key in replacements:
                return replacements[key]
        return frontend.atom(node)

    def project(node: Any) -> Layer:
        function, operands = frontend.operation(node)
        return Layer("foreign", function, operands)

    return _fold(
        frontend.root(expr),
        lambda _node, layer, children: layer.data(*children),
        visit,
        project_node=project,
    )


__all__ = ["KEEP", "Frontend", "translate_from"]
