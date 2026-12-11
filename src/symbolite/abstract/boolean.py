"""
symbolite.abstract.boolean
~~~~~~~~~~~~~~~~~~~~~~~~~~

Objects and functions for boolean operations.

:copyright: 2023 by Symbolite Authors, see AUTHORS for more details.
:license: BSD, see LICENSE for more details.
"""

from __future__ import annotations

from typing import Self

from ..core import Value
from ..core.function import BinaryOperator, UnaryFunction
from ..core.symbolite_object import get_symbolite_info


class Boolean(Value[bool]):
    """Symbolic scalar predicate or elementwise Boolean mask.

    Only a direct Python bool literal permits truth conversion. Named values
    and expressions require explicit evaluation, even after substitution.

    See Symbol and Value for more information.
    """

    def __bool__(self) -> bool:
        """Return a literal truth value without evaluating symbolic expressions."""
        value = get_symbolite_info(self).value
        if isinstance(value, bool):
            return value
        return super().__bool__()

    def __and__(self, other: Self) -> Boolean:
        """Implements bitwise and using the & operator."""
        return and_(self, other)

    def __or__(self, other: Self) -> Boolean:
        """Implements bitwise or using the | operator."""
        return or_(self, other)

    def __xor__(self, other: Self) -> Boolean:
        """Implements bitwise xor using the ^ operator."""
        return xor(self, other)

    def __rand__(self, other: Self) -> Boolean:
        """Implements reflected bitwise and using the & operator."""
        return and_(other, self)

    def __ror__(self, other: Self) -> Boolean:
        """Implements reflected bitwise or using the | operator."""
        return or_(other, self)

    def __rxor__(self, other: Self) -> Boolean:
        """Implements reflected bitwise xor using the ^ operator."""
        return xor(other, self)

    def __invert__(self) -> Boolean:
        """Implements logical negation using the ~ operator."""
        return not_(self)


BinOp = BinaryOperator[Boolean, Boolean, Boolean]

and_ = BinOp("and_", "boolean", precedence=-2, fmt="{} & {}", output_type=Boolean)
xor = BinOp("xor", "boolean", precedence=-3, fmt="{} ^ {}", output_type=Boolean)
or_ = BinOp("or_", "boolean", precedence=-4, fmt="{} | {}", output_type=Boolean)

del BinOp

not_ = UnaryFunction[Boolean, Boolean]("not_", "boolean", output_type=Boolean)
