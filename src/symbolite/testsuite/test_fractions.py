"""Translation of Fraction values."""

from fractions import Fraction
from types import SimpleNamespace

import pytest

from symbolite import Real, real, substitute, translate
from symbolite.abstract.lang import Assign, Block
from symbolite.impl import get_all_implementations, libstd

THIRD = Fraction(1, 3)
IMPLEMENTATIONS = get_all_implementations()
ARRAY_BACKENDS = [
    name for name in ("libnumpy", "libjax", "libnumba") if name in IMPLEMENTATIONS
]

x = Real("x")


@pytest.mark.parametrize("name", ARRAY_BACKENDS)
@pytest.mark.parametrize(
    "expr,expected",
    [
        (THIRD * x, 2 / 3),
        (x + THIRD, 2 + 1 / 3),
        (x**THIRD, 2 ** (1 / 3)),
        (real.sin(THIRD * x), 0.618369803069737),
    ],
)
def test_arrays_keep_a_float_dtype(name, expr, expected):
    np = pytest.importorskip("numpy")
    libsl = IMPLEMENTATIONS[name]
    values = np.array([2.0])
    direct = translate(substitute(expr, {x: values}), libsl)
    assert np.asarray(direct).dtype.kind == "f"
    np.testing.assert_allclose(direct, [expected], rtol=1e-6)

    out = Real("out")
    compiled = translate(Block((x,), (out,), (Assign(out, expr),)), libsl)
    np.testing.assert_allclose(compiled(values), direct, rtol=1e-6)


@pytest.mark.parametrize("name", ARRAY_BACKENDS)
def test_literals_are_floats(name):
    result = translate(THIRD, IMPLEMENTATIONS[name])
    assert type(result) is float
    assert result == 1 / 3


def test_libstd_stays_exact():
    result = translate(real.mul(THIRD, 3), libstd)
    assert type(result) is Fraction
    assert result == 1


def test_libsympy_stays_exact():
    sy = pytest.importorskip("sympy")
    libsympy = IMPLEMENTATIONS["libsympy"]
    sx = sy.Symbol("x", real=True)
    assert translate(x**THIRD + THIRD, libsympy) == sx ** sy.Rational(
        1, 3
    ) + sy.Rational(1, 3)


@pytest.mark.parametrize(
    "backend", [SimpleNamespace(), SimpleNamespace(lang=SimpleNamespace())]
)
def test_the_converter_is_optional(backend):
    assert translate(THIRD, backend) is THIRD
