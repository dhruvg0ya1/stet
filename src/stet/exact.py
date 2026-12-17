"""Exact numbers.

Every number in a question is worked out here, never typed by a model and never rounded on the way. Whole numbers and
fractions use the standard library. Roots, logs and pi need SymPy, which is imported only when a question asks for one,
so most questions can be checked in a browser without downloading it.
"""

from __future__ import annotations

import math
import re
from fractions import Fraction
from typing import Any

RATIONAL = (int, Fraction)


def is_rational(x: Any) -> bool:
    return isinstance(x, RATIONAL) and not isinstance(x, bool)


def sym():
    """SymPy, loaded on first use."""
    import sympy

    return sympy


def is_symbolic(x: Any) -> bool:
    return type(x).__module__.split(".")[0] == "sympy"


def tidy(x: Any) -> Any:
    """Fraction(6, 2) becomes 3; a float that is really a short decimal becomes exact; a SymPy rational becomes a Fraction."""
    if isinstance(x, (bool, int)):
        return x
    if isinstance(x, Fraction):
        return x.numerator if x.denominator == 1 else x
    if isinstance(x, float):
        if math.isfinite(x):
            f = Fraction(repr(x))
            if f.denominator <= 10**6:
                return tidy(f)
        return x
    if is_symbolic(x):
        s = sym()
        if getattr(x, "is_Boolean", False):
            return bool(x)
        if x.is_Rational:
            return tidy(Fraction(int(x.p), int(x.q)))
        y = s.nsimplify(s.simplify(x)) if x.is_number and not x.is_Float else x
        return tidy(Fraction(int(y.p), int(y.q))) if y.is_Rational else y
    if isinstance(x, (list, tuple)):
        return type(x)(tidy(v) for v in x)
    return x


def div(a: Any, b: Any) -> Any:
    """a / b without floats."""
    if is_rational(a) and is_rational(b):
        return tidy(Fraction(a) / Fraction(b))
    return a / b


def power(a: Any, b: Any) -> Any:
    """a ** b, exact, with a limit so a stray exponent cannot fill the memory."""
    b = tidy(b)
    if isinstance(b, int) and is_rational(a):
        if abs(b) > 4096:
            raise ValueError("exponent too large")
        return tidy(Fraction(a) ** b)
    if isinstance(b, Fraction) and is_rational(a) and a >= 0:
        root = _exact_root(Fraction(a), b.denominator)
        if root is not None:
            return tidy(root**b.numerator)
        return sym().Pow(sym().Rational(Fraction(a).numerator, Fraction(a).denominator), sym().Rational(b.numerator, b.denominator))
    return a**b


def _int_root(n: int, k: int) -> int | None:
    if n < 0:
        return None
    r = math.isqrt(n) if k == 2 else round(n ** (1 / k))
    for c in (r - 1, r, r + 1):
        if c >= 0 and c**k == n:
            return c
    return None


def _exact_root(x: Fraction, k: int) -> Fraction | None:
    p, q = _int_root(x.numerator, k), _int_root(x.denominator, k)
    return Fraction(p, q) if p is not None and q else None


def sqrt(x: Any) -> Any:
    x = tidy(x)
    if is_rational(x):
        if x < 0:
            raise ValueError("square root of a negative number")
        r = _exact_root(Fraction(x), 2)
        if r is not None:
            return tidy(r)
        return sym().sqrt(sym().Rational(Fraction(x).numerator, Fraction(x).denominator))
    return sym().sqrt(x)


def log(x: Any, base: Any) -> Any:
    """log of x to the given base, exact whenever x is a power of the base."""
    x, base = tidy(x), tidy(base)
    if is_rational(x) and is_rational(base) and x > 0 and base > 0 and base != 1:
        for k in range(-64, 65):
            if Fraction(base) ** k == Fraction(x):
                return k
        for q in (2, 3, 4, 5, 6):
            for p in range(-40, 41):
                if p % q and Fraction(x) ** q == Fraction(base) ** p:
                    return Fraction(p, q)
    s = sym()
    return s.log(s.nsimplify(x)) / s.log(s.nsimplify(base))


def pi() -> Any:
    return sym().pi


def distinct(values: Any) -> list[Any]:
    """Each different value once, in order. Quick for plain numbers, careful for roots and the like."""
    seen: set[Any] = set()
    out: list[Any] = []
    rest: list[Any] = []
    for v in values:
        v = tidy(v)
        if v is None:
            continue
        if is_rational(v) and not isinstance(v, bool):
            if Fraction(v) not in seen:
                seen.add(Fraction(v))
                out.append(v)
        elif not any(same(v, u) for u in rest):
            rest.append(v)
            out.append(v)
    return out


def same(a: Any, b: Any) -> bool:
    """Are two answers the same value? Compared by value, so 1/2, 0.5 and 50/100 are one answer."""
    a, b = tidy(a), tidy(b)
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if is_rational(a) and is_rational(b):
        return Fraction(a) == Fraction(b)
    if isinstance(a, str) or isinstance(b, str):
        return isinstance(a, str) and isinstance(b, str) and _plain(a) == _plain(b)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b, strict=True))
    if isinstance(a, (list, tuple)) or isinstance(b, (list, tuple)):
        return False
    if is_symbolic(a) or is_symbolic(b):
        s = sym()
        try:
            d = s.N(s.sympify(a) - s.sympify(b), 50)
            return bool(abs(d) < s.Float("1e-35"))
        except (TypeError, ValueError):
            return False
    if isinstance(a, float) or isinstance(b, float):
        return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-12)
    return a == b


def _plain(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().casefold()


def group_indian(n: int) -> str:
    """12345678 becomes 1,23,45,678."""
    s, sign = str(abs(n)), "-" if n < 0 else ""
    if len(s) <= 3:
        return sign + s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return sign + ",".join(parts) + "," + tail


def _terminates(f: Fraction) -> bool:
    d = f.denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    return d == 1


def decimal(f: Fraction) -> str:
    """The exact decimal of a fraction that ends."""
    places = 0
    while (f * 10**places).denominator != 1:
        places += 1
        if places > 12:
            raise ValueError("does not end")
    n = int(f * 10**places)
    s = str(abs(n)).rjust(places + 1, "0")
    out = s[:-places] + "." + s[-places:] if places else s
    return ("-" if n < 0 else "") + out


def show(x: Any, style: str = "") -> str:
    """How a number is printed. Styles: '' picks for you, 'tex' for maths mode, 'frac' keeps a fraction a fraction, 'in' adds Indian commas, '2f' rounds."""
    x = tidy(x)
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, str):
        return x
    if isinstance(x, (list, tuple)):
        return ", ".join(show(v, style) for v in x)
    rounded = re.fullmatch(r"(\d)f", style)
    if rounded:
        return f"{float(x):.{int(rounded[1])}f}"
    if isinstance(x, int):
        return group_indian(x) if style == "in" or (style == "" and abs(x) >= 100000) else str(x)
    if isinstance(x, Fraction):
        if style == "frac":
            return f"{x.numerator}/{x.denominator}"
        if style == "texfrac":
            return f"{'-' if x < 0 else ''}\\frac{{{abs(x.numerator)}}}{{{x.denominator}}}"
        if style != "tex" and _terminates(x) and x.denominator <= 10000:
            return decimal(x)
        if style == "tex":
            if _terminates(x) and x.denominator in (2, 4, 5, 8, 10, 20, 25, 50, 100):
                return decimal(x)
            sign = "-" if x < 0 else ""
            return f"{sign}\\frac{{{abs(x.numerator)}}}{{{x.denominator}}}"
        return f"{x.numerator}/{x.denominator}"
    if is_symbolic(x):
        return sym().latex(x) if style == "tex" else str(x).replace("**", "^").replace("*", "")
    if isinstance(x, float):
        return f"{x:.6g}"
    return str(x)


_NUM = r"-?\d[\d,]*(?:\.\d+)?"


def read_value(text: str) -> Any:
    """Best reading of the value in a printed option: '₹1,200', '33 1/3%', '7 : 3', '2/5', '5(√3 + 1)'. None when it is words."""
    t = text.strip().replace("−", "-").replace("–", "-").replace("\u00a0", " ")
    t = re.sub(r"^\(?[A-Ea-e1-5][).:]\s*", "", t)
    t = re.sub(r"\\(?:text|mathrm)\{[^}]*\}", " ", t).replace("$", "").replace("\\", "")
    t = re.sub(r"(?i)\b(?:rs\.?|inr|usd)\s*", "", t).replace("₹", "").replace("€", "").replace("£", "")
    t = t.strip(" .")
    ratio = re.fullmatch(rf"({_NUM})\s*:\s*({_NUM})(?:\s*:\s*({_NUM}))?", t)
    if ratio:
        parts = [Fraction(p.replace(",", "")) for p in ratio.groups() if p]
        base = next((p for p in reversed(parts) if p), None)
        return ("ratio", *[tidy(p / base) for p in parts]) if base else None
    mixed = re.fullmatch(rf"({_NUM})\s+(\d+)/(\d+)\s*(%|[A-Za-z .²³/]*)", t)
    if mixed and int(mixed[3]):
        whole = Fraction(mixed[1].replace(",", ""))
        part = Fraction(int(mixed[2]), int(mixed[3]))
        return tidy(whole + part if whole >= 0 else whole - part)
    frac = re.fullmatch(rf"({_NUM})\s*/\s*({_NUM})\s*(%|[A-Za-z .²³/]*)", t)
    if frac and Fraction(frac[2].replace(",", "")):
        return tidy(Fraction(frac[1].replace(",", "")) / Fraction(frac[2].replace(",", "")))
    plain = re.fullmatch(rf"({_NUM})\s*(%|°|[A-Za-z][A-Za-z .²³/]*)?", t)
    if plain:
        return tidy(Fraction(plain[1].replace(",", "")))
    if re.search(r"√|sqrt|π|\bpi\b", t):
        return _read_surd(t)
    return None


def _read_surd(t: str) -> Any:
    s = re.sub(r"√\s*\(", "sqrt(", t)
    s = re.sub(r"√\s*(\d+(?:\.\d+)?)", r"sqrt(\1)", s)
    s = s.replace("π", "pi").replace("^", "**").replace("×", "*")
    s = re.sub(r"(?<=[\d)])\s*(?=sqrt|pi|\()", "*", s)
    s = re.sub(r"(?<=pi)\s*(?=\d|sqrt|\()", "*", s)
    s = re.sub(r"[A-Za-z. ²³]+$", "", s) if not s.rstrip().endswith("pi") else s
    if not re.fullmatch(r"[\d\s.+\-*/()]*(?:(?:sqrt|pi)[\d\s.+\-*/()]*)+", s):
        return None
    try:
        from stet.sandbox import evaluate

        return evaluate(s, {})
    except Exception:  # noqa: BLE001 - unreadable text is simply "not a number"
        return None
