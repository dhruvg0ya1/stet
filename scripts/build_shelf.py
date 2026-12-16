"""Drafts the reference shelf with a model, then throws out any card whose own test fails.

python scripts/build_shelf.py claude-cli:claude-sonnet-5-5
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from stet.desk import S, arr, obj, render
from stet.llm import Tape, connect, plain
from stet.shelf import Card, try_card

ROOT = Path(__file__).resolve().parents[1]
PLAN = {
    "percentages": ["pct-one-base: shares taken of different totals", "pct-change: percentage change and its base", "pct-successive: one change after another", "pct-reverse: undoing a percentage change", "pct-expenditure: price up, quantity down, spending held", "pct-whole-count: a percentage of people has to be a whole number"],
    "profit-and-loss": ["pl-basics: profit per cent is on cost", "pl-markup-discount: marked price, discount and profit together", "pl-same-sp: two items sold at the same price, one at a gain and one at an equal per cent loss", "pl-false-weight: gain from a short weight", "pl-cost-equals-sale: cost of x items equals sale of y items", "pl-free-goods: buy x get y free as a discount"],
    "simple-interest-compound-interest": ["ci-growth: amount under compound interest", "ci-si-two: compound minus simple interest for two years", "ci-si-three: compound minus simple interest for three years", "ci-year-ratio: interest of one year against the next", "ci-instalments: equal instalments and present value"],
    "averages-mixtures-alligations": ["avg-weighted: average of two groups joined", "avg-swap: one member replaced by another", "avg-alligation: ratio in which two strengths are mixed", "mix-replace: drawing off and topping up again and again"],
    "averages-ratio-proportion": ["ratio-parts: splitting in a ratio", "ratio-shift: adding the same amount to both terms", "ratio-chain: joining a to b and b to c", "ratio-capital: profit shared by capital and time"],
    "time-and-work": ["work-rate: daily share of a job", "work-together: two people on one job", "work-man-days: men, days and hours", "work-leak: filling pipe against a leak", "work-turns: working on alternate days"],
    "time-speed-distance": ["tsd-average: average speed over equal distances", "tsd-meet-root: times after a meeting", "tsd-relative: closing and opening speed", "tsd-train-length: a train passing a pole, a platform, another train", "tsd-stream: boat upstream and downstream", "tsd-circle: first meeting on a circular track, anywhere and at the start", "tsd-escalator: steps on a moving escalator"],
    "linear-equations": ["eq-whole-solutions: whole-number solutions of ax + by = c", "eq-system: when two lines meet once, never, or always"],
    "quadratic-equations": ["quad-vieta: sum and product of roots", "quad-discriminant: how many real roots", "quad-vertex: largest or smallest value", "quad-whole-roots: when both roots are whole numbers", "quad-common-root: two quadratics sharing a root"],
    "inequalities": ["ineq-am-gm: smallest sum for a fixed product", "ineq-modulus-sum: least value of |x - a| + |x - b|", "ineq-signs: sign of a product of factors", "ineq-flip: multiplying an inequality by a negative or an unknown"],
    "logarithms-surds-indices": ["log-rules: logs of products and powers", "log-base: changing the base", "log-domain: what a log accepts", "idx-same-base: equal powers of one base", "surd-conjugate: clearing a root from below", "surd-nested: a root inside a root"],
    "progressions-and-series": ["ap-sum: nth term and sum of an AP", "ap-middle: middle term and average of an AP", "gp-sum: sum of a GP", "gp-forever: sum of an endless GP", "ap-shared: terms common to two APs", "series-telescope: terms that cancel in a chain", "series-powers: sums of squares and cubes"],
    "functions-graphs-and-statistics": ["fn-additive: f(x + y) = f(x) f(y) or f(x) + f(y)", "fn-cycle: a rule applied again and again that returns", "fn-symmetry: f(a - x) against f(x)"],
    "number-systems": ["num-cycle: last digits and remainders repeat", "num-two-remainders: a number with two given remainders", "num-divisor-count: how many divisors", "num-trailing-zeros: zeros at the end of a factorial", "num-nine-eleven: digit tests for 9 and 11", "num-hcf-lcm: product of HCF and LCM", "num-digit-form: writing a number by its digits", "num-square-diff: a number as a difference of two squares"],
    "geometry": ["geo-cevian-area: areas on either side of a cevian", "geo-similar-area: areas of similar triangles", "geo-bisector: where an angle bisector cuts the opposite side", "geo-median: length of a median", "geo-altitude-right: altitude to the hypotenuse", "geo-inradius: area, perimeter and inradius", "geo-circumradius: sides, area and circumradius", "geo-tangents: tangents from one point", "geo-power-point: two chords through one point", "geo-cyclic: opposite angles of a cyclic quadrilateral", "geo-polygon: angles of a regular polygon", "geo-triangle-sides: when three lengths make a triangle"],
    "mensuration": ["men-solids: volumes of cylinder, cone and sphere", "men-scale: lengths, areas and volumes when a shape is scaled", "men-recast: one solid melted into others"],
    "coordinate-geometry": ["crd-area: area from corner points", "crd-distance-line: distance from a point to a line", "crd-lattice: whole-number points on a segment"],
    "probability-combinatorics": ["cnt-repeats: arrangements with repeated letters", "cnt-circle: seating round a table", "cnt-share: sharing identical things", "cnt-none: counting by taking away the opposite", "cnt-gaps: keeping some apart", "prob-equal: favourable over total", "prob-at-least: at least one"],
    "venn-diagrams": ["set-two: two sets", "set-three: three sets", "set-least-overlap: smallest possible overlap", "set-exactly: exactly one, exactly two, all three"],
    "logic": ["lr-must-could: must be true, could be true, cannot be true", "lr-most-tied: start from the most restricted item", "lr-cases: splitting into cases and killing them", "di-row-column: filling a table from row and column totals", "lr-matches: number of matches in a knockout and a league", "lr-truth-lie: truth tellers and liars", "lr-flow: what goes into a junction comes out"],
    "reading": ["rc-inference: what must follow from the passage", "rc-main-idea: the claim the whole passage serves", "rc-purpose: why the author mentions something", "rc-tone: the author's attitude", "rc-too-strong: options that say more than the passage", "rc-weaken: what would weaken the argument", "va-jumble-links: openers, pronouns and connectors in a para jumble", "va-odd-one: the sentence that does not belong", "va-summary: what a good summary keeps and drops"],
}  # fmt: skip
CARD = obj({"cards": arr({"id": S, "title": S, "says": S, "when": S, "slips": {"type": "array", "items": S}, "test": obj({"vars": arr({"name": S, "range": S}), "given": S, "claim": S})})})


def main() -> None:
    model = Tape(ROOT / "runs" / "shelf.jsonl", connect(sys.argv[1]) if len(sys.argv) > 1 else None, name=sys.argv[1].split(":", 1)[-1] if len(sys.argv) > 1 else "claude-sonnet-5-5")
    topics = list(PLAN)
    jobs = [topics[i : i + 2] for i in range(0, len(topics), 2)]

    def ask(group: list[str], note: str = "") -> list[dict]:
        rows = [f"- {c}" for t in group for c in PLAN[t]]
        r = model.ask(render("write_cards.md", list="\n".join(rows)) + note, CARD, "You are a careful maths and verbal teacher who writes short reference notes.")
        where = {c.split(":")[0]: t for t in group for c in PLAN[t]}
        out = []
        for c in plain(r.data)["cards"]:
            if c["id"] not in where:
                continue
            t = c["test"]
            test = {"vars": {v["name"]: v["range"] for v in t["vars"]}, "given": t["given"], "claim": t["claim"]} if t["claim"] else None
            out.append({"id": c["id"], "topic": where[c["id"]], "title": c["title"], "says": c["says"], "when": c["when"], "slips": c["slips"], "test": test})
        return out

    with ThreadPoolExecutor(4) as ex:
        cards = [c for part in ex.map(ask, jobs) for c in part]
    good, bad = [], []
    for c in cards:
        try:
            broke = try_card(Card(c["id"], c["topic"], c["title"], c["says"], c["when"], tuple(c["slips"]), c["test"]))
        except Exception as e:  # noqa: BLE001
            broke = {"error": f"{type(e).__name__}: {e}"}
        (bad if broke else good).append((c, broke))
    for c, broke in bad:
        print("BROKE", c["id"], broke, c["test"])
    out = ROOT / "shelf" / "cards.json"
    out.write_text(json.dumps([c for c, _ in good], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    asked = {c.split(":")[0] for t in PLAN.values() for c in t}
    print(len(good), "cards kept,", len(bad), "broke,", "missing:", sorted(asked - {c["id"] for c, _ in good}))


if __name__ == "__main__":
    main()
