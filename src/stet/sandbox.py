"""Runs the small programs a model writes.

A model's code is untrusted input, so nothing is handed to Python before it has been read node by node against a short
allow-list: arithmetic, loops, comprehensions, functions. No imports, no attributes that start with an underscore, no files,
no network, nothing that reaches the interpreter. Division is rewritten to exact fractions, and every turn of every loop costs one
tick of a fixed budget, so a loop that never ends is stopped here and does not need a separate process to kill it.
"""

from __future__ import annotations

import ast
import itertools
import math
import time
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from typing import Any

from stet import exact

MAX_TICKS = 20_000_000
MAX_SECONDS = 12.0


class Refused(ValueError):
    """The code asked for something outside the allow-list."""


class TooSlow(RuntimeError):
    """The code used up its budget."""


# Helpers a proof may call. Small on purpose: each one is something a person could do on the scribble pad.


def digits(n: int) -> list[int]:
    return [int(d) for d in str(abs(int(n)))]


def divisors(n: int) -> list[int]:
    n = abs(int(n))
    small = [d for d in range(1, math.isqrt(n) + 1) if n % d == 0]
    return small + [n // d for d in reversed(small) if d * d != n]


def is_prime(n: int) -> bool:
    n = int(n)
    if n < 2:
        return False
    return all(n % d for d in range(2, math.isqrt(n) + 1))


def is_square(n: Any) -> bool:
    n = exact.tidy(n)
    return isinstance(n, int) and n >= 0 and math.isqrt(n) ** 2 == n


def whole(x: Any) -> bool:
    """Is this a whole number?"""
    x = exact.tidy(x)
    return isinstance(x, int) and not isinstance(x, bool)


def arange(start: Any, stop: Any, step: Any = 1) -> list:
    """Fractions from start up to and including stop. For a search over halves, tenths and so on."""
    start, stop, step = Fraction(start), Fraction(stop), Fraction(step)
    if step <= 0 or (stop - start) / step > 2_000_000:
        raise Refused("range too long")
    n = math.floor((stop - start) / step)
    return [exact.tidy(start + step * i) for i in range(n + 1)]


def _range(*a: Any) -> range:
    r = range(*[int(v) for v in a])
    if len(r) > 5_000_000:
        raise Refused("range too long")
    return r


def _mod_power(a: Any, b: Any, m: Any = None) -> Any:
    """pow(), including the three-argument form that finds remainders of huge powers."""
    return exact.power(a, b) if m is None else pow(int(a), int(b), int(m))


def _round(x: Any, n: int = 0) -> Any:
    """Round half up, the way a person does it."""
    q = Fraction(x) * 10**n if exact.is_rational(exact.tidy(x)) else Fraction(float(x)) * 10**n
    r = Fraction(math.floor(q + Fraction(1, 2)), 10**n)
    return exact.tidy(r)


def _sum(xs: Any, start: Any = 0) -> Any:
    total = start
    for x in xs:
        total = total + x
    return exact.tidy(total)


HELPERS: dict[str, Any] = {
    "Fraction": Fraction, "gcd": math.gcd, "lcm": math.lcm, "comb": math.comb, "perm": math.perm,
    "factorial": lambda n: math.factorial(n) if n <= 400 else (_ for _ in ()).throw(Refused("factorial too large")),
    "floor": math.floor, "ceil": math.ceil, "isqrt": math.isqrt, "sqrt": exact.sqrt, "log": exact.log,
    "digits": digits, "divisors": divisors, "is_prime": is_prime, "is_square": is_square, "whole": whole, "arange": arange,
    "combinations": itertools.combinations, "permutations": itertools.permutations, "product": itertools.product,
    "combinations_with_replacement": itertools.combinations_with_replacement, "accumulate": itertools.accumulate,
    "Counter": Counter, "same": exact.same,
}  # fmt: skip

BUILTINS: dict[str, Any] = {
    "abs": abs, "all": all, "any": any, "bool": bool, "dict": dict, "divmod": divmod, "enumerate": enumerate, "filter": filter,
    "float": float, "frozenset": frozenset, "int": int, "len": len, "list": list, "map": map, "max": max, "min": min,
    "next": next, "pow": _mod_power, "range": _range, "reversed": reversed, "round": _round, "set": set, "sorted": sorted, "str": str, "sum": _sum,
    "tuple": tuple, "zip": zip, "isinstance": isinstance, "True": True, "False": False, "None": None,
}  # fmt: skip

_NODES = (
    ast.Module, ast.Expression, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.Assign, ast.AugAssign, ast.AnnAssign,
    ast.For, ast.While, ast.If, ast.Break, ast.Continue, ast.Pass, ast.Assert, ast.Expr, ast.BoolOp, ast.BinOp, ast.UnaryOp, ast.IfExp,
    ast.Dict, ast.Set, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp, ast.comprehension, ast.Compare, ast.Call,
    ast.Constant, ast.Subscript, ast.Starred, ast.Name, ast.List, ast.Tuple, ast.Slice, ast.Load, ast.Store, ast.Lambda,
    ast.keyword, ast.Attribute, ast.And, ast.Or, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow,
    ast.BitAnd, ast.BitOr, ast.BitXor, ast.Not, ast.USub, ast.UAdd, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE,
    ast.In, ast.NotIn, ast.Is, ast.IsNot, ast.JoinedStr, ast.FormattedValue,
)  # fmt: skip

_METHODS = {
    "append", "add", "extend", "insert", "pop", "remove", "count", "index", "sort", "reverse", "items", "keys", "values", "get",
    "union", "intersection", "difference", "issubset", "issuperset", "update", "copy", "numerator", "denominator", "join",
    "split", "startswith", "endswith", "isdigit", "setdefault", "discard", "most_common", "upper", "lower", "symmetric_difference",
}  # fmt: skip


class _Exact(ast.NodeTransformer):
    """a / b becomes an exact division, a ** b an exact power, 0.35 the fraction 7/20."""

    def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
        self.generic_visit(node)
        name = {ast.Div: "_div", ast.Pow: "_pow"}.get(type(node.op))
        if not name:
            return node
        return ast.copy_location(ast.Call(ast.Name(name, ast.Load()), [node.left, node.right], []), node)

    def visit_AugAssign(self, node: ast.AugAssign) -> ast.AST:
        if isinstance(node.op, (ast.Div, ast.Pow)) and isinstance(node.target, ast.Name):
            value = ast.BinOp(ast.Name(node.target.id, ast.Load()), node.op, node.value)
            return self.visit(ast.copy_location(ast.Assign([node.target], ast.copy_location(value, node)), node))
        self.generic_visit(node)
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        if isinstance(node.value, float):
            call = ast.Call(ast.Name("_dec", ast.Load()), [ast.Constant(repr(node.value))], [])
            return ast.copy_location(call, node)
        return node


def _inspect(tree: ast.AST, known: set[str]) -> None:
    for node in ast.walk(tree):
        if not isinstance(node, _NODES):
            raise Refused(f"{type(node).__name__} is not allowed here")
        if isinstance(node, ast.Attribute) and (node.attr.startswith("_") or node.attr not in _METHODS):
            raise Refused(f".{node.attr} is not allowed here")
        if isinstance(node, ast.Name) and node.id.startswith("_") and node.id != "_":
            raise Refused(f"the name {node.id} is not allowed here")
        if isinstance(node, ast.FunctionDef) and node.decorator_list:
            raise Refused("decorators are not allowed here")
        if isinstance(node, ast.Constant) and isinstance(node.value, int) and abs(node.value) > 10**40:
            raise Refused("number too long")
        if isinstance(node, ast.Constant) and isinstance(node.value, (bytes, complex)):
            raise Refused("that kind of value is not allowed here")


def _env() -> dict[str, Any]:
    return {
        **HELPERS, "__builtins__": BUILTINS, "_div": exact.div, "_pow": exact.power, "_pi": exact.pi,
        "_dec": lambda s: exact.tidy(Fraction(s)), "_tick": _budget(MAX_TICKS, MAX_SECONDS),
    }  # fmt: skip


class _Pi(ast.NodeTransformer):
    def visit_Name(self, node: ast.Name) -> ast.AST:
        if node.id == "pi" and isinstance(node.ctx, ast.Load):
            return ast.copy_location(ast.Call(ast.Name("_pi", ast.Load()), [], []), node)
        return node


@lru_cache(maxsize=4096)
def _compile(source: str, mode: str):
    try:
        tree = ast.parse(source.strip(), mode=mode)
    except SyntaxError as e:
        raise Refused(f"not valid Python: {e.msg}") from e
    _inspect(tree, set())
    tree = ast.fix_missing_locations(_Ticks().visit(_Exact().visit(_Pi().visit(tree))))
    return compile(tree, "<stet>", mode)


def names_in(source: str) -> set[str]:
    """The free names an expression uses."""
    tree = ast.parse(source.strip(), mode="eval")
    bound = {t.id for n in ast.walk(tree) if isinstance(n, ast.comprehension) for t in ast.walk(n.target) if isinstance(t, ast.Name)}
    return {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} - bound - set(HELPERS) - set(BUILTINS) - {"pi"}


class _Ticks(ast.NodeTransformer):
    """Puts a tick at the top of every loop, every comprehension and every function."""

    @staticmethod
    def _tick() -> ast.Call:
        return ast.Call(ast.Name("_tick", ast.Load()), [], [])

    def _body(self, node: Any) -> ast.AST:
        self.generic_visit(node)
        node.body.insert(0, ast.Expr(self._tick()))
        return node

    visit_For = visit_While = visit_FunctionDef = _body

    def visit_comprehension(self, node: ast.comprehension) -> ast.AST:
        self.generic_visit(node)
        node.ifs.insert(0, self._tick())
        return node


def _budget(ticks: int, seconds: float):
    """A counter the code under test cannot see, let alone reset."""
    left, stop = ticks, time.monotonic() + seconds

    def tick() -> bool:
        nonlocal left
        left -= 1
        if left < 0 or (not left & 4095 and time.monotonic() > stop):
            raise TooSlow("stopped: the search is too large")
        return True

    return tick


def _counted(maker: Any, tick: Any) -> Any:
    """An iterator that pays for each thing it hands out, so sorted(permutations(...)) cannot run away inside one call."""

    def made(*a: Any, **k: Any) -> Any:
        for x in maker(*a, **k):
            tick()
            yield x

    return made


def evaluate(expr: str, values: dict[str, Any]) -> Any:
    """The exact value of one expression, e.g. evaluate('a*(100+r)/100', {'a': 80, 'r': 25}) gives 100."""
    env = _env()
    # Names live in globals so that comprehensions inside the expression can see them.
    env.update(values)
    return exact.tidy(eval(_compile(expr, "eval"), env))  # noqa: S307 - the tree was inspected above


def predicate(expr: str):
    """A compiled expression that can be called many times, for the puzzle solver."""
    code = _compile(expr, "eval")
    env = _env()

    def run(values: dict[str, Any]) -> Any:
        scope = dict(env)
        scope.update(values)
        return eval(code, scope)  # noqa: S307 - the tree was inspected above

    return run


def function(expr: str, names: list[str]):
    """The expression as a plain function of `names`. Fast enough to call a million times."""
    tree = ast.parse(expr.strip(), mode="eval")
    _inspect(tree, set())
    body = _Exact().visit(_Pi().visit(tree)).body
    args = ast.arguments([], [ast.arg(n) for n in names], None, [], [], None, [])
    lam = ast.fix_missing_locations(ast.Expression(ast.Lambda(args, body)))
    env = _env()
    return eval(compile(lam, "<stet>", "eval"), env)  # noqa: S307 - the tree was inspected above


def call(source: str, params: dict[str, Any], name: str = "answer", ticks: int = MAX_TICKS, seconds: float = MAX_SECONDS) -> Any:
    """Defines the function in `source` and calls it with the question's numbers."""
    env = _env()
    env["_tick"] = tick = _budget(ticks, seconds)
    for maker in ("combinations", "permutations", "product", "combinations_with_replacement"):
        env[maker] = _counted(HELPERS[maker], tick)
    exec(_compile(source, "exec"), env)  # noqa: S102 - the tree was inspected above
    fn = env.get(name)
    if not callable(fn):
        raise Refused(f"the code has to define {name}()")
    wanted = fn.__code__.co_varnames[: fn.__code__.co_argcount]
    missing = [w for w in wanted if w not in params]
    if missing:
        raise Refused(f"{name}() asks for {', '.join(missing)}, which the question does not have")
    out = fn(**{w: params[w] for w in wanted})
    if hasattr(out, "__next__"):
        out = list(out)
    if isinstance(out, (set, frozenset)):
        out = sorted(out, key=lambda v: (str(type(v)), v))
    if isinstance(out, tuple):
        out = list(out)
    return exact.tidy(out)


def params_used(source: str, name: str = "answer") -> set[str]:
    """Which of its arguments the function reads."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()
    fn = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name), None)
    if fn is None:
        return set()
    args = {a.arg for a in fn.args.args}
    return {n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)} & args
