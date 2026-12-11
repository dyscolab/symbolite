"""piecewise, where and Boolean negation across backends."""

import pickle

import pytest

import symbolite.abstract as libabstract
from symbolite import Real, real, substitute, translate
from symbolite.abstract import Boolean
from symbolite.core.lang import Assign, Block
from symbolite.impl import get_all_implementations
from symbolite.ops import as_code

BACKENDS = get_all_implementations()
NUMERICAL = {
    name: lib
    for name, lib in BACKENDS.items()
    if name not in {"libsympy", "liblatex", "libpythoncode"}
}

x = Real("x")
EXPR = real.piecewise((0, x < 0), (x, x < 1), 1)


def reference(value: float) -> float:
    if value < 0:
        return 0
    if value < 1:
        return value
    return 1


def test_pairs_can_be_any_two_item_iterable():
    assert EXPR == real.piecewise([0, x < 0], [x, x < 1], 1)
    pairs = {0: x < 0, x: x < 1}.items()
    assert EXPR == real.piecewise(*pairs, 1)
    assert real.where(x > 0, x, 0) == real.piecewise((x, x > 0), 0)


def test_from_call_args_rebuilds_the_flat_form():
    assert real.piecewise.from_call_args(0, x < 0, x, x < 1, 1) == EXPR
    with pytest.raises(TypeError):
        real.piecewise.from_call_args(0, x < 0)


@pytest.mark.parametrize(
    ("args", "match"),
    [
        ((), "at least one"),
        ((x,), "at least one"),
        ((0, x < 0, 1), "pairs followed by"),  # flat form
        ((0, x < 0, x, x < 1, 1), "pairs followed by"),  # flat form
        (([0, x < 0], [x, x < 1]), "otherwise value, not a"),  # no otherwise
        (((0, x < 0), x, x < 1, 1), "pairs followed by"),
        (((0, x < 0, 1), 1), "argument 0 is not a pair"),
        (((x < 0, 0), 1), "not \\(condition, value\\)"),
        (((0, x), 1), "must be a Boolean"),
        (((0, 1), 1), "must be a Boolean"),
        (((x < 1, x < 0), 1), "value of piece 0"),
        (((None, x < 0), 1), "value of piece 0"),
        (((0, x < 0), x < 1), "otherwise value of"),
        (((0, x < 0), None), "otherwise value of"),
        (("ab", 1), "pairs followed by"),
    ],
)
def test_invalid_arguments(args, match):
    with pytest.raises(TypeError, match=match):
        real.piecewise(*args)


def test_error_messages_show_expressions():
    with pytest.raises(TypeError, match="got x$"):
        real.piecewise((0, x), 1)


def test_translating_to_abstract_keeps_the_expression():
    assert translate(EXPR, libabstract) == EXPR


def test_substitute_keeps_the_structure():
    y = Real("y")
    assert substitute(EXPR, {x: y}) == real.piecewise((0, y < 0), (y, y < 1), 1)


def test_pickle():
    assert pickle.loads(pickle.dumps(EXPR)) == EXPR


def test_as_code():
    assert as_code(EXPR) == "real.piecewise(0, x < 0, x, x < 1, 1)"


@pytest.mark.parametrize("libsl", NUMERICAL.values(), ids=NUMERICAL.keys())
@pytest.mark.parametrize("value", [-2.0, 0.0, 0.5, 1.0, 3.0])
def test_numerical(libsl, value):
    direct = translate(substitute(EXPR, {x: value}), libsl)
    assert float(direct) == pytest.approx(reference(value))

    out = Real("out")
    block = Block((x,), (out,), (Assign(out, EXPR),))
    compiled = translate(block, libsl)(value)
    assert float(compiled) == pytest.approx(reference(value))


@pytest.mark.parametrize("name", [n for n in ("libnumpy", "libjax") if n in NUMERICAL])
def test_elementwise(name):
    np = pytest.importorskip("numpy")
    libsl = NUMERICAL[name]
    values = np.array([-2.0, 0.0, 0.5, 1.0, 3.0])
    result = translate(substitute(EXPR, {x: values}), libsl)
    np.testing.assert_allclose(
        np.asarray(result), [reference(v) for v in values], rtol=1e-6
    )


def test_numpy_returns_a_scalar_for_scalars():
    libnumpy = pytest.importorskip("symbolite.impl.libnumpy")
    result = translate(substitute(EXPR, {x: 0.5}), libnumpy)
    assert result.shape == ()
    assert not hasattr(result, "ndim") or result.ndim == 0


def test_sympy_keeps_one_piecewise():
    sy = pytest.importorskip("sympy")
    libsympy = BACKENDS["libsympy"]
    result = translate(EXPR, libsympy)
    assert isinstance(result, sy.Piecewise)
    (sx,) = result.free_symbols
    assert result == sy.Piecewise((0, sx < 0), (sx, sx < 1), (1, True))
    for value in [-2, 0, sy.Rational(1, 2), 1, 3]:
        assert result.subs(sx, value) == reference(value)


def test_latex_cases():
    from symbolite.impl import liblatex

    text = translate(EXPR, liblatex).text
    assert text.startswith("\\begin{cases}")
    assert text.endswith("\\end{cases}")
    assert text.count("\\text{if }") == 2
    assert "1 & \\text{otherwise}" in text


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        (~(x < 1), "\\lnot \\left(x < 1\\right)"),
        (~Boolean("a"), "\\lnot a"),
        ((x > 0) & (x < 1), "x > 0 \\land x < 1"),
        (
            (x > 0) & (x < 1) | (x > 2),
            "\\left(x > 0 \\land x < 1\\right) \\lor x > 2",
        ),
        ((x > 0) ^ (x > 1), "x > 0 \\veebar x > 1"),
    ],
)
def test_latex_boolean(expr, expected):
    from symbolite.impl import liblatex

    assert translate(expr, liblatex).text == expected


@pytest.mark.parametrize("libsl", NUMERICAL.values(), ids=NUMERICAL.keys())
@pytest.mark.parametrize("value", [True, False])
def test_not(libsl, value):
    a = Boolean("a")
    direct = translate(substitute(~a, {a: value}), libsl)
    assert bool(direct) is (not value)

    out = Boolean("out")
    block = Block((a,), (out,), (Assign(out, ~a),))
    assert bool(translate(block, libsl)(value)) is (not value)


def test_not_sympy_and_code():
    sy = pytest.importorskip("sympy")
    a = Boolean("a")
    result = translate(~a, BACKENDS["libsympy"])
    (sa,) = result.free_symbols
    assert result == sy.Not(sa)
    assert as_code(~a) == "boolean.not_(a)"


def test_numba_block_with_arrays():
    np = pytest.importorskip("numpy")
    if "libnumba" not in NUMERICAL:
        pytest.skip("numba not installed")
    libnumba = NUMERICAL["libnumba"]
    s = Boolean("s")
    expr = real.piecewise((x * 2, s), 1.0)
    out = Real("out")
    block = translate(Block((x, s), (out,), (Assign(out, expr),)), libnumba)
    np.testing.assert_allclose(block(np.arange(3.0), True), [0.0, 2.0, 4.0])
    np.testing.assert_allclose(block(np.arange(3.0), False), 1.0)
    values = np.array([-2.0, 0.5, 3.0])
    block = translate(Block((x,), (out,), (Assign(out, EXPR),)), libnumba)
    np.testing.assert_allclose(block(values), [0.0, 0.5, 1.0])
