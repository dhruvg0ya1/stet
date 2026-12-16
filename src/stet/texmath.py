"""Reads a printed line of working and tests it.

A solution can be right at both ends and wrong in the middle. So each line is evaluated exactly as it is printed: both sides of
every =, with each letter set to the value it has in this question. A line this parser cannot read is reported as "not read",
never as correct.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from stet import exact
from stet.sandbox import HELPERS


class Unreadable(ValueError):
    pass


@dataclass(frozen=True)
class Line:
    left: str
    relation: str
    right: str
    holds: bool | None
    left_value: Any = None
    right_value: Any = None


_REL = {
    "=": "=", "\\approx": "≈", "\\le": "≤", "\\leq": "≤", "\\leqslant": "≤", "\\ge": "≥", "\\geq": "≥", "\\geqslant": "≥",
    "<": "<", ">": ">", "\\lt": "<", "\\gt": ">", "\\ne": "≠", "\\neq": "≠",
}  # fmt: skip
_SPLIT = re.compile(r"\\\\|\\Rightarrow|\\implies|\\therefore|\\iff|\\Longrightarrow|\\to\b|;|\\qquad|\\quad")
_DROP = re.compile(
    r"\\left|\\right|\\displaystyle|\\,|\;|\\:|\\!|\\ |~|&|\\big[lr]?|\\Big[lr]?|\\bigg[lr]?|\\Bigg[lr]?|\^\{?\\circ\}?|₹|\\₹|\\rupee|\\mathrm\{[^{}]*\}|\\textrm\{[^{}]*\}"
)
_TOKEN = re.compile(r"\\[A-Za-z]+|\\%|\\\{|\\\}|\d+(?:\{?,\}?\d{2,3})*(?:\.\d+)?|\.\d+|[A-Za-z](?:_(?:\{[^{}]*\}|[A-Za-z0-9]))?|[-+*/^(){}\[\]=<>!,|:']")
_FUNCS = {"\\log", "\\ln"}


def _clean(tex: str) -> str:
    s = re.sub(r"\\text\s*\{([^{}]*)\}", lambda m: " " if not re.fullmatch(r"\s*(or|and|,)\s*", m[1]) else " ; ", tex)
    s = s.replace("\\dfrac", "\\frac").replace("\\tfrac", "\\frac").replace("\\cfrac", "\\frac")
    s = s.replace("−", "-").replace("×", "\\times").replace("÷", "\\div").replace("·", "\\cdot").replace("≤", "\\le").replace("≥", "\\ge")
    return _DROP.sub(" ", s)


def _tokens(s: str) -> list[str]:
    out, i = [], 0
    while i < len(s):
        if s[i].isspace():
            i += 1
            continue
        m = _TOKEN.match(s, i)
        if not m:
            raise Unreadable(f"cannot read '{s[i]}'")
        out.append(m[0])
        i = m.end()
    return out


class _Parser:
    def __init__(self, tokens: list[str], env: dict[str, Any]):
        self.t, self.i, self.env = tokens, 0, env

    def peek(self) -> str | None:
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self, want: str | None = None) -> str:
        tok = self.peek()
        if tok is None or (want and tok != want):
            raise Unreadable(f"expected {want or 'more'}")
        self.i += 1
        return tok

    def sum(self) -> Any:
        sign = 1
        while self.peek() in ("+", "-"):
            sign *= -1 if self.take() == "-" else 1
        v = self.product()
        v = v * sign
        while self.peek() in ("+", "-"):
            op = self.take()
            w = self.product()
            v = v + w if op == "+" else v - w
        return v

    def product(self) -> Any:
        v = self.power()
        while True:
            p = self.peek()
            if p in ("\\times", "\\cdot", "*"):
                self.take()
                v = v * self.signed()
            elif p in ("\\div", "/") or p == ":":
                self.take()
                v = exact.div(v, self.signed())
            elif p is not None and (p in ("(", "[", "{", "\\frac", "\\sqrt", "\\pi", "\\binom") or p in _FUNCS or re.match(r"[A-Za-z]", p)) or p is not None and re.match(r"[\d.]", p) and self.i and self.t[self.i - 1] in (")", "}", "]"):
                v = v * self.power()
            else:
                return v

    def signed(self) -> Any:
        if self.peek() == "-":
            self.take()
            return -self.power()
        return self.power()

    def power(self) -> Any:
        v = self.atom()
        while self.peek() in ("^", "!", "\\%"):
            tok = self.take()
            if tok == "^":
                v = exact.power(v, self.argument())
            elif tok == "!":
                v = HELPERS["factorial"](exact.tidy(v))
            else:
                v = exact.div(v, 100)
        return v

    def argument(self) -> Any:
        if self.peek() == "{":
            self.take()
            v = self.sum()
            self.take("}")
            return v
        if self.peek() == "-":
            self.take()
            return -self.atom()
        tok = self.peek()
        if tok and re.fullmatch(r"\d{2,}", tok):  # x^12 without braces means x^1 then 2; nobody writes that on purpose
            raise Unreadable("exponent without braces")
        return self.atom()

    def atom(self) -> Any:
        tok = self.take()
        if re.match(r"[\d.]", tok):
            return exact.tidy(Fraction(re.sub(r"[{},]", "", tok)))
        if tok in ("(", "[", "{"):
            v = self.sum()
            if tok == "(" and self.peek() == ",":
                raise Unreadable("a list")
            self.take({"(": ")", "[": "]", "{": "}"}[tok])
            return v
        if tok == "|":
            v = self.sum()
            self.take("|")
            return abs(v)
        if tok == "\\frac":
            return exact.div(self.argument(), self.argument())
        if tok == "\\binom":
            return HELPERS["comb"](exact.tidy(self.argument()), exact.tidy(self.argument()))
        if tok == "\\sqrt":
            if self.peek() == "[":
                self.take()
                n = self.sum()
                self.take("]")
                return exact.power(self.argument(), exact.div(1, n))
            return exact.sqrt(self.argument())
        if tok == "\\pi":
            return exact.pi()
        if tok == "\\log":
            base: Any = 10
            if self.peek() == "_":
                self.take()
            return exact.log(self.power(), self.env.get("__base__", base))
        if re.match(r"[A-Za-z]", tok):
            name = tok.replace("{", "").replace("}", "")
            if name in self.env:
                return self.env[name]
            raise Unreadable(f"'{name}' has no value here")
        raise Unreadable(f"cannot read '{tok}'")


_LOG = re.compile(r"\\log\s*_\s*(\{[^{}]*\}|[A-Za-z0-9])\s*(\{(?:[^{}]|\{[^{}]*\})*\}|\([^()]*\)|[A-Za-z0-9.]+)")


def value(tex: str, env: dict[str, Any] | None = None) -> Any:
    """The value of one side of an equation."""
    env = dict(env or {})
    s = _clean(tex)
    n = 0
    while True:  # logs with a base are worked out first and replaced by a letter
        m = _LOG.search(s)
        if not m:
            break
        base = value(m[1].strip("{}"), env)
        arg = value(m[2][1:-1] if m[2][0] in "{(" else m[2], env)
        n += 1
        env[f"L_{n}"] = exact.log(arg, base)
        s = s[: m.start()] + f" (L_{n}) " + s[m.end() :]
    tokens = _tokens(s)
    if not tokens:
        raise Unreadable("nothing there")
    p = _Parser(tokens, env)
    v = p.sum()
    if p.peek() is not None:
        raise Unreadable(f"stopped at '{p.peek()}'")
    return exact.tidy(v)


def _compare(a: Any, rel: str, b: Any) -> bool:
    if rel == "=":
        return exact.same(a, b)
    if rel == "≠":
        return not exact.same(a, b)
    d = float(exact.sym().N(a - b)) if exact.is_symbolic(a) or exact.is_symbolic(b) else float(a - b)
    if rel == "≈":
        return abs(d) <= max(0.02 * max(abs(float(a)), abs(float(b))), 0.006)
    return {"<": d < 0, ">": d > 0, "≤": d <= 0, "≥": d >= 0}[rel]


def lines(tex: str, env: dict[str, Any] | None = None) -> list[Line]:
    """Every relation in a printed line, tested. holds is None when a side could not be read."""
    out: list[Line] = []
    for part in _SPLIT.split(_clean(tex)):
        pieces = re.split(r"(\\leqslant|\\geqslant|\\approx|\\leq|\\geq|\\neq|\\le\b|\\ge\b|\\ne\b|\\lt\b|\\gt\b|=|<|>)", part)
        if len(pieces) < 3:
            continue
        sides = [p.strip(" ,.") for p in pieces[0::2]]
        rels = [_REL[r] for r in pieces[1::2]]
        vals: list[Any] = []
        for s in sides:
            try:
                vals.append(value(s, env))
            except (Unreadable, ValueError, ZeroDivisionError, ArithmeticError, TypeError, IndexError):
                vals.append(None)
        for k, rel in enumerate(rels):
            a, b = vals[k], vals[k + 1]
            ok = None if a is None or b is None else _compare(a, rel, b)
            out.append(Line(sides[k], rel, sides[k + 1], ok, a, b))
    return out
