"""
symbolite.impl.libpythoncode.boolean
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Code-emitting counterparts for ``symbolite.abstract.boolean``.

:copyright: 2023 by Symbolite Authors, see AUTHORS for more details.
:license: BSD, see LICENSE for more details.
"""

from __future__ import annotations

from ...abstract import boolean as abstract_boolean
from ._codeexpr import CodeExpr, as_function, validate_identifier

and_ = as_function(abstract_boolean.and_)
xor = as_function(abstract_boolean.xor)
or_ = as_function(abstract_boolean.or_)
not_ = as_function(abstract_boolean.not_)


def Boolean(name: str) -> CodeExpr:
    return CodeExpr(validate_identifier(name, role="value name"))


__all__ = ["Boolean", "and_", "not_", "or_", "xor"]
