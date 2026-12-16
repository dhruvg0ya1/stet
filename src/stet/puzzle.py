"""The logic-set solver.

A DILR set is stored twice: the English a student reads, and the same clues as small expressions over a few variables. The
solver lists every arrangement that fits the clues. Everything else follows from that list: whether a question has one answer,
what "must be true" means, what each clue is worth, and whether a line of the solution really follows from the clues it quotes.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from typing import Any

from stet import exact
from stet.sandbox import Refused, TooSlow, function, names_in

World = dict[str, Any]


def domain(spec: Any) -> list[Any]:
    """'1..6' or '0..100 step 5' or a plain list."""
    if isinstance(spec, str):
        m = re.fullmatch(r"\s*(-?\d+)\s*\.\.\s*(-?\d+)\s*(?:step\s+(\d+))?\s*", spec)
        if not m:
            raise Refused(f"cannot read the range '{spec}'")
        return list(range(int(m[1]), int(m[2]) + 1, int(m[3] or 1)))
    return [exact.tidy(v) for v in spec]


class _Expand(ast.NodeTransformer):
    """Replaces derived names by their definitions, and who(4) by the variable that equals 4."""

    def __init__(self, derived: dict[str, ast.expr], groups: list[list[str]]):
        self.derived, self.groups = derived, groups

    def visit_Name(self, node: ast.Name) -> ast.AST:
        return self.derived.get(node.id, node)

    def visit_Call(self, node: ast.Call) -> ast.AST:
        self.generic_visit(node)
        if isinstance(node.func, ast.Name) and node.func.id == "who":
            if not self.groups or not node.args:
                raise Refused("who() needs a group of variables that are all different")
            group = self.groups[0]
            if len(node.args) > 1 and isinstance(node.args[1], ast.Constant):
                group = self.groups[int(node.args[1].value)]
            out: ast.expr = ast.Constant(None)
            for name in reversed(group):
                test = ast.Compare(ast.Name(name, ast.Load()), [ast.Eq()], [node.args[0]])
                out = ast.IfExp(test, ast.Constant(name), out)
            return out
        return node


@dataclass
class Rule:
    """One clue: its formal text and a compiled test."""

    expr: str
    names: list[str]
    test: Any


@dataclass
class Found:
    worlds: list[World]
    nodes: int = 0
    branches: int = 0
    capped: bool = False

    @property
    def count(self) -> int:
        return len(self.worlds)


@dataclass
class Puzzle:
    spec: dict[str, Any]
    max_nodes: int = 3_000_000
    _cache: dict[str, Rule] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.domains = {k: domain(v) for k, v in self.spec["vars"].items()}
        self.groups = [list(g) for g in self.spec.get("different") or []]
        self.peers: dict[str, set[str]] = {v: set() for v in self.domains}
        for g in self.groups:
            for a in g:
                self.peers[a] |= set(g) - {a}
        self.derived: dict[str, ast.expr] = {}
        for name, expr in self.spec.get("derive") or []:
            self.derived[name] = self._tree(expr)
        self.rules = [self.rule(r["expr"]) for r in self.spec.get("rules") or []]

    def _tree(self, expr: str) -> ast.expr:
        tree = ast.parse(expr.strip(), mode="eval").body
        return ast.fix_missing_locations(_Expand(self.derived, self.groups).visit(tree))

    def rule(self, expr: str) -> Rule:
        if expr not in self._cache:
            full = ast.unparse(self._tree(expr))
            names = sorted(names_in(full))
            unknown = [n for n in names if n not in self.domains]
            if unknown:
                raise Refused(f"unknown name {', '.join(unknown)} in '{expr}'")
            self._cache[expr] = Rule(expr, names, function(full, names))
        return self._cache[expr]

    def solve(self, rules: list[Rule] | None = None, limit: int = 100_000) -> Found:
        """Every world that keeps all the rules, up to `limit`."""
        rules = self.rules if rules is None else rules
        doms = {v: list(d) for v, d in self.domains.items()}
        watch: dict[str, list[Rule]] = {v: [] for v in doms}
        for r in rules:
            for n in r.names:
                watch[n].append(r)
            if not r.names and not r.test():
                return Found([])
        found = Found([])
        for r in rules:
            if len(r.names) == 1:
                n = r.names[0]
                doms[n] = [x for x in doms[n] if r.test(x)]
        self._search({}, doms, watch, found, limit)
        return found

    def _search(self, world: World, doms: dict[str, list], watch: dict[str, list[Rule]], found: Found, limit: int) -> None:
        if len(world) == len(self.domains):
            found.worlds.append({v: world[v] for v in self.domains})
            found.capped = len(found.worlds) >= limit
            return
        var = min((v for v in doms if v not in world), key=lambda v: (len(doms[v]), -len(watch[v])))
        if len(doms[var]) > 1:
            found.branches += 1
        for value in doms[var]:
            found.nodes += 1
            if found.nodes > self.max_nodes:
                raise TooSlow("too many arrangements to list")
            world[var] = value
            nxt = self._narrow(var, value, world, doms, watch)
            if nxt is not None:
                self._search(world, nxt, watch, found, limit)
            del world[var]
            if found.capped:
                return

    def _narrow(self, var: str, value: Any, world: World, doms: dict[str, list], watch: dict[str, list[Rule]]) -> dict[str, list] | None:
        nxt = dict(doms)
        nxt[var] = [value]
        for p in self.peers[var]:
            if p not in world:
                left = [x for x in nxt[p] if x != value]
                if not left:
                    return None
                nxt[p] = left
            elif world[p] == value:
                return None
        for r in watch[var]:
            open_ = [n for n in r.names if n not in world]
            if not open_:
                if not r.test(*[world[n] for n in r.names]):
                    return None
            elif len(open_) == 1:
                n = open_[0]
                keep = []
                for x in nxt[n]:
                    world[n] = x
                    if r.test(*[world[m] for m in r.names]):
                        keep.append(x)
                del world[n]
                if not keep:
                    return None
                nxt[n] = keep
        return nxt

    def example(self, rules: list[Rule], extra: list[str]) -> World | None:
        """One world that keeps the rules and the extra conditions, or None."""
        found = self.solve([*rules, *[self.rule(e) for e in extra]], limit=1)
        return found.worlds[0] if found.worlds else None

    def read(self, expr: str, world: World) -> Any:
        r = self.rule(expr)
        return exact.tidy(r.test(*[world[n] for n in r.names]))


ASKS = {
    "value": "the same in every arrangement",
    "must": "true in every arrangement",
    "could": "true in at least one arrangement",
    "cannot": "true in no arrangement",
    "count": "how many different values it can take",
    "max": "the largest it can be",
    "min": "the smallest it can be",
}


def judge(puzzle: Puzzle, question: dict[str, Any], worlds: list[World] | None = None) -> dict[str, Any]:
    """Works a question out from the list of arrangements. Returns the right options by index, and why each option stands or falls."""
    ask = question["ask"]
    kind = ask.get("kind", "value")
    if worlds is None:
        worlds = puzzle.solve().worlds
    if ask.get("given"):
        worlds = [w for w in worlds if puzzle.read(ask["given"], w)]
    out: dict[str, Any] = {"kind": kind, "worlds": len(worlds), "right": [], "options": []}
    if not worlds:
        out["problem"] = "no arrangement fits"
        return out
    options = question.get("options") or []
    if kind in ("must", "could", "cannot"):
        for i, o in enumerate(options):
            truth = [bool(puzzle.read(o["expr"], w)) for w in worlds]
            n = sum(truth)
            good = {"must": n == len(truth), "could": n > 0, "cannot": n == 0}[kind]
            case = next((w for w, t in zip(worlds, truth, strict=True) if t is (kind == "cannot")), None)
            out["options"].append({"true_in": n, "of": len(truth), "right": good, "case": case if kind != "could" else None})
            if good:
                out["right"].append(i)
        return out
    seen: list[Any] = []
    for w in worlds:
        v = puzzle.read(ask["expr"], w)
        if not any(exact.same(v, s) for s in seen):
            seen.append(v)
    if kind == "count":
        seen = [len(seen)]
    elif kind in ("max", "min"):
        seen = [(max if kind == "max" else min)(seen)]
    out["values"] = [exact.show(v) for v in seen[:12]]
    if len(seen) == 1:
        out["answer"] = exact.show(seen[0])
        out["_answer"] = seen[0]
    for i, o in enumerate(options):
        v = puzzle.read(o["expr"], worlds[0]) if o.get("expr") else exact.read_value(o["text"])
        good = any(exact.same(v, s) for s in seen)
        out["options"].append({"value": exact.show(v) if v is not None else o["text"], "right": good and len(seen) == 1, "possible": good})
        if good and len(seen) == 1:
            out["right"].append(i)
    return out


def follows(puzzle: Puzzle, claim: str, uses: list[int], before: list[str], given: str | None = None) -> World | None:
    """Does the claim follow from the clues it quotes (numbered from 1) and what was shown before it? None if it does; otherwise an arrangement that breaks it."""
    rules = [puzzle.rules[i - 1] for i in uses]
    extra = [*before, f"not ({claim})"]
    if given:
        extra.insert(0, given)
    return puzzle.example(rules, extra)


def worth(puzzle: Puzzle, limit: int = 5000) -> list[dict[str, Any]]:
    """What each clue does: how many arrangements there would be without it."""
    out = []
    for i in range(len(puzzle.rules)):
        rest = [r for j, r in enumerate(puzzle.rules) if j != i]
        try:
            f = puzzle.solve(rest, limit=limit)
            out.append({"clue": i + 1, "without": f.count, "capped": f.capped})
        except TooSlow:
            out.append({"clue": i + 1, "without": limit, "capped": True})
    return out
