"""Convert SymPy expressions into symbolite expressions."""

import math
from fractions import Fraction

import pytest

try:
    import sympy as sy
except ModuleNotFoundError as error:
    if error.name != "sympy":
        raise
    pytest.skip("SymPy is not installed", allow_module_level=True)

from symbolite import Real, Symbol, real, substitute, translate, translate_from
from symbolite.abstract import boolean
from symbolite.core import Unsupported
from symbolite.core.value import Name
from symbolite.impl import get_all_implementations, libstd, libsympy
from symbolite.ops import as_code

x, y = sy.symbols("x y", real=True)
X, Y = Real("x"), Real("y")
VALUES = {X: 0.625, Y: 0.375}


def from_sympy(expr, symbols=None):
    return translate_from(expr, libsympy, symbols)


EXPRESSIONS = [
    x - y,
    x / y,
    x / 3,
    x + sy.Rational(1, 3),
    x ** sy.Rational(1, 3),
    x ** sy.Rational(-3, 2),
    -2 * x * y / 3,
    x**3,
    x**-2,
    x**y,
    sy.sqrt(x),
    1 / sy.sqrt(x),
    sy.pi * x + sy.E,
    sy.Abs(x - 1),
    sy.acos(x),
    sy.acosh(x + 1),
    sy.asin(x),
    sy.asinh(x),
    sy.atan(x),
    sy.atan2(y, x),
    sy.atanh(x),
    sy.ceiling(x),
    sy.cos(x),
    sy.cosh(x),
    sy.exp(-x),
    sy.floor(x),
    sy.log(x),
    sy.log(x, 10),
    sy.loggamma(x),
    sy.Max(x, y, 2),
    sy.Min(x, y, 2),
    sy.Mod(-x, y),
    sy.sin(x),
    sy.sinh(x),
    sy.tan(x),
    sy.tanh(x),
    sy.Eq(x, y),
    sy.Ne(x, y),
    x < y,
    x <= y,
    x > y,
    x >= y,
    (x > 0) & (y > 0) & (x < y),
    (x < 0) | (y < 0) | (x > y),
    sy.Xor(x > 0, y > 0),
    sy.Piecewise((x, x > 1), (y, x > y), (0, True)),
    sy.diff(x**2 * sy.sin(x * y), x),
]


def _reference(expr):
    value = expr.subs({x: VALUES[X], y: VALUES[Y]})
    return bool(value) if value in (sy.true, sy.false) else float(value)


@pytest.mark.parametrize("expr", EXPRESSIONS, ids=str)
def test_round_trip(expr):
    assert translate(from_sympy(expr), libsympy) == expr


@pytest.mark.parametrize(
    "expr",
    [
        *EXPRESSIONS,
        sy.erf(x),
        sy.erfc(x),
        sy.gamma(x),
        sy.Not(sy.And(x > 0, y > 0), evaluate=False),
    ],
    ids=str,
)
def test_value(expr):
    result = translate(substitute(from_sympy(expr), VALUES), libstd)
    assert result == pytest.approx(_reference(expr))


@pytest.mark.parametrize("name", ["libnumpy", "libjax"])
@pytest.mark.parametrize(
    "expr",
    [
        sy.sin(x / 3),
        sy.sin(x + sy.Rational(1, 3)),
        x ** sy.Rational(1, 3),
        1 / x,
        x**-2,
    ],
    ids=str,
)
def test_arrays(name, expr):
    np = pytest.importorskip("numpy")
    implementations = get_all_implementations()
    if name not in implementations:
        pytest.skip(f"{name} is not installed")
    values = np.array([1, 2, 4])
    result = translate(substitute(from_sympy(expr), {X: values}), implementations[name])
    assert np.asarray(result).dtype.kind == "f"
    expected = [float(expr.subs(x, int(v))) for v in values]
    np.testing.assert_allclose(result, expected, rtol=1e-5)


@pytest.mark.parametrize(
    "expr,expected",
    [
        (sy.Integer(2), 2),
        (3, 3),
        (sy.Float(0.1), 0.1),
        (sy.Rational(1, 3), Fraction(1, 3)),
        (sy.pi, real.pi),
        (sy.E, real.e),
        (sy.oo, real.inf),
        (-sy.oo, real.neg(real.inf)),
        (sy.nan, real.nan),
        (sy.true, True),
        (sy.false, False),
    ],
)
def test_constants(expr, expected):
    result = from_sympy(expr)
    assert type(result) is type(expected)
    assert result == expected


@pytest.mark.parametrize(
    "assumptions", [{}, {"real": True}, {"positive": True}, {"integer": True}]
)
def test_symbols_are_real(assumptions):
    symbol = sy.Symbol("x", **assumptions)
    assert from_sympy(symbol) == X
    # Operations belong to the real namespace too: Symbol has its own.
    assert from_sympy(symbol > 1) == (X > 1)
    assert from_sympy(symbol > 1) != (Symbol("x") > 1)
    assert from_sympy(symbol**2) == X**2


@pytest.mark.parametrize("assumptions", [{"imaginary": True}, {"commutative": False}])
def test_symbols_that_are_not_real(assumptions):
    symbol = sy.Symbol("z", **assumptions)
    with pytest.raises(Unsupported, match="z is not real"):
        from_sympy(2 * symbol)
    assert from_sympy(2 * symbol, {symbol: X}) == 2 * X


def test_symbols_with_the_same_name():
    plain = sy.Symbol("x")
    with pytest.raises(ValueError, match="different SymPy symbols are named 'x'"):
        from_sympy(plain + x)
    assert from_sympy(x * sy.sin(x)) == X * real.sin(X)
    result = from_sympy(plain - x, {plain: Real("other")})
    assert translate(substitute(result, {X: 1, Real("other"): 5}), libstd) == 4


def test_dots_in_names_are_not_namespaces():
    result = from_sympy(sy.Symbol("real.pi"))
    assert result == Real(Name("real.pi", ""))
    assert result != real.pi


def test_symbols_with_the_same_name_mapped_to_one_object():
    plain = sy.Symbol("x")
    result = from_sympy(plain * sy.sin(x), {plain: X, x: X})
    assert result == X * real.sin(X)


def test_backends_without_a_frontend():
    with pytest.raises(Unsupported, match="importing from symbolite.impl.libstd"):
        translate_from(x, libstd)


def test_symbols_mapping():
    class Custom(Real):
        pass

    custom = Custom("custom")
    result = from_sympy(sy.sin(x), {x: custom})
    assert result == real.sin(custom)
    assert from_sympy(x, {x: custom}) is custom

    t = sy.Symbol("t")
    f = sy.Function("f")
    assert from_sympy(f(t), {f(t): X}) == X

    with pytest.raises(TypeError, match="must be SymPy expressions, got 'x'"):
        from_sympy(x, {"x": custom})


@pytest.mark.parametrize(
    "expr,match",
    [
        (sy.sec(x), "sec"),
        (sy.I * x, "I"),
        (sy.zoo, "zoo"),
        (sy.Function("f")(x), "f"),
        (sy.Integral(sy.sin(x), x), "Integral"),
        (sy.IndexedBase("v")[0], "Indexed"),
        (sy.Piecewise((x, x > 1)), "all its conditions are false"),
    ],
    ids=str,
)
def test_unsupported(expr, match):
    with pytest.raises(Unsupported, match=match):
        from_sympy(expr)


def test_inputs_that_are_not_expressions():
    with pytest.raises(TypeError, match="not a string"):
        from_sympy("x + 1")
    for obj in (None, [x]):
        with pytest.raises(TypeError, match="expected a SymPy expression, got"):
            from_sympy(obj)
    with pytest.raises(Unsupported, match="Matrix"):
        from_sympy(sy.Matrix([x]))


@pytest.mark.parametrize(
    "expr,code",
    [
        (x / 3, "x / 3"),
        (1 / x, "1 / x"),
        (1 / sy.sqrt(x), "1 / real.sqrt(x)"),
        (x**-2, "1 / x ** 2"),
    ],
)
def test_divisions(expr, code):
    assert as_code(from_sympy(expr)) == code


def test_not():
    expr = sy.Not(sy.And(x > 0, y > 0), evaluate=False)
    assert from_sympy(expr) == boolean.not_((X > 0) & (Y > 0))


def test_unevaluated_piecewise_with_one_piece():
    assert from_sympy(sy.Piecewise((x, True), evaluate=False)) == X


@pytest.mark.parametrize("symbols", [None, {x: Real("z")}])
def test_deep_expression(symbols):
    expr = x
    for _ in range(3000):
        expr = sy.sin(expr, evaluate=False)
    value = 0.5
    result = substitute(from_sympy(expr, symbols), {X: value, Real("z"): value})
    for _ in range(3000):
        value = math.sin(value)
    assert translate(result, libstd) == pytest.approx(value)
