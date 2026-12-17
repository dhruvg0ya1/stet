"""The eight boxes on the marks sheet.

Every question gets the same eight marks, whatever section it comes from. A mark is one of:

  pass   the box holds, and the evidence is attached
  query  something a person should look at
  fail   the question cannot go out like this
  blank  the box does not apply, or its evidence has not been collected yet

One fail strikes the question. Queries add up to a risk score, and a question over the line waits for a person.
"""

from __future__ import annotations

import ast
import math
import re
from dataclasses import asdict, dataclass, field
from typing import Any

from stet import clones, exact, wording
from stet.puzzle import Puzzle, follows, judge
from stet.question import LABELS, Question, fill, key_index, option_values, params, values
from stet.sandbox import Refused, TooSlow, call, params_used
from stet.texmath import lines

BOXES = [
    ("key", "Answer key", "Does the key survive a calculation that never saw it?"),
    ("reader", "Second reader", "Does someone who sees only the question get the same answer?"),
    ("single", "One answer", "Is there exactly one right answer?"),
    ("wording", "Wording", "Could a careful student read it another way?"),
    ("options", "Wrong options", "Does every wrong option come from a mistake a student would make?"),
    ("working", "Working", "Does every line of the solution hold?"),
    ("repeat", "Repeats", "Have we already asked this in other clothes?"),
    ("level", "Level", "Is it as hard as it says?"),
]
BOX_IDS = [b[0] for b in BOXES]
WAITS_AT = 0.30


@dataclass
class Mark:
    box: str
    status: str
    note: str
    risk: float = 0.0
    evidence: dict[str, Any] = field(default_factory=dict)

    def dict(self) -> dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v not in (None, {}, [])}


def passed(box: str, note: str, **evidence: Any) -> Mark:
    return Mark(box, "pass", note, 0.0, evidence)


def query(box: str, note: str, risk: float, **evidence: Any) -> Mark:
    return Mark(box, "query", note, risk, evidence)


def failed(box: str, note: str, **evidence: Any) -> Mark:
    return Mark(box, "fail", note, 1.0, evidence)


def blank(box: str, note: str) -> Mark:
    return Mark(box, "blank", note)


# ---------------------------------------------------------------- maths


def _searches(source: str) -> bool:
    """Does the proof look through candidates, or only evaluate a formula?"""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    return any(isinstance(n, (ast.For, ast.While, ast.comprehension)) for n in ast.walk(tree))


def proof_values(q: Question, given: dict[str, Any] | None = None, **limits: Any) -> list[Any]:
    """Every answer the proof accepts."""
    out = call(q["proof"], given or params(q), **limits)
    found = out if isinstance(out, list) else [out]
    flat = [x for v in found for x in (v if isinstance(v, list | tuple) else [v])]  # a set of one-item tuples is still one answer
    return exact.distinct(flat)


def _nudges(v: Any) -> list[Any]:
    if isinstance(v, int):
        return [v + 1, v + 2, v + 6, max(1, v - 1), v * 2]
    return [v + 1, v * 2]


def ignored_numbers(q: Question, first: list[Any]) -> list[str]:
    """Given numbers that can change without the proof's answer changing. A copied-in answer shows up here as every number."""
    base = params(q)
    stuck = []
    for name in base:
        moved = False
        for v in _nudges(base[name]):
            try:
                now = proof_values(q, {**base, name: v}, seconds=2.0)
            except Exception:  # noqa: BLE001 - falling over on a changed number also counts as noticing it
                moved = True
                break
            if len(now) != len(first) or any(not exact.same(a, b) for a, b in zip(now, first, strict=False)):
                moved = True
                break
        if not moved:
            stuck.append(name)
    return stuck


def maths_key(q: Question) -> tuple[Mark, list[Any]]:
    if not q.get("proof"):
        return blank("key", "There is no proof to run."), []
    try:
        found = proof_values(q)
    except Refused as e:
        return failed("key", f"The proof was refused: {e}."), []
    except TooSlow:
        return query("key", "The proof ran out of time, so the key is unproved.", 0.35), []
    except Exception as e:  # noqa: BLE001 - any crash inside the proof means there is no proof
        return failed("key", f"The proof broke: {type(e).__name__}: {e}."), []
    if not found:
        return failed("key", "The proof finds no answer that fits the question as worded."), []
    key = values(q).get("answer")
    i = key_index(q)
    printed_key = option_values(q)[i] if i is not None and q.get("options") else key
    shown = [exact.show(v) for v in found]
    how = "search" if _searches(q["proof"]) else "formula"
    if len(found) > 1:
        return query("key", f"The proof accepts {len(found)} answers: {', '.join(shown[:6])}.", 0.5, found=shown, how=how), found
    if not exact.same(found[0], key) or not exact.same(found[0], printed_key):
        wrong = exact.show(printed_key if not exact.same(found[0], printed_key) else key)
        return failed("key", f"The proof gets {shown[0]}. The key says {wrong}.", found=shown, key=wrong, how=how), found
    stuck = ignored_numbers(q, found)
    if stuck and len(stuck) == len(q.get("params") or {}):
        return failed("key", "The proof gives the same answer whatever the numbers are, so it proves nothing.", found=shown, stuck=stuck), found
    note = f"A separate program, which never sees the key, also gets {shown[0]}."
    if how == "search":
        note = f"A search through every candidate leaves {shown[0]} and nothing else."
    return passed("key", note, found=shown, how=how, stuck=stuck), found


def maths_single(q: Question, found: list[Any]) -> Mark:
    """One answer, by the writer's proof and then by a program another model wrote from the printed words alone."""
    m = _single(q, found)
    two = (q.get("evidence") or {}).get("second_proof") or {}
    if m.status != "pass" or not two.get("found"):
        return m
    if two["agrees"] and two["count"] == 1:
        return passed("single", f"{m.note} A second program, written by another model from the printed words alone, agrees.", **m.evidence)
    rest = [v for v in two["found"] if v != exact.show(found[0])] or two["found"]
    if two["agrees"]:
        return query("single", f"Taken word for word, the question also allows {', '.join(rest[:3])}. That came from a program another model wrote from the print alone.", 0.35, **m.evidence)
    return query("single", f"A program written by another model from the printed words alone gets {', '.join(two['found'][:3])}.", 0.35, **m.evidence)


def _single(q: Question, found: list[Any]) -> Mark:
    if len(found) > 1:
        return failed("single", f"{len(found)} different answers fit the question: {', '.join(exact.show(v) for v in found[:6])}.", answers=[exact.show(v) for v in found[:12]])
    if not q.get("options"):
        return passed("single", "One value fits, and it is typed in, so there are no options to clash.") if found else blank("single", "Nothing to compare yet.")
    vals = option_values(q)
    texts = [fill(o["text"], values(q)) for o in q["options"]]
    for i in range(len(vals)):
        for j in range(i):
            if (vals[i] is not None and vals[j] is not None and exact.same(vals[i], vals[j])) or texts[i].strip() == texts[j].strip():
                return failed("single", f"Options {LABELS[j]} and {LABELS[i]} are the same value.", pair=[LABELS[j], LABELS[i]])
    if not found:
        return blank("single", "No proved answer to compare the options with.")
    hits = [LABELS[i] for i, v in enumerate(vals) if v is not None and exact.same(v, found[0])]
    if not hits:
        return failed("single", f"None of the options is {exact.show(found[0])}.", answer=exact.show(found[0]))
    if len(hits) > 1:
        return failed("single", f"Options {' and '.join(hits)} are both right.", right=hits)
    return passed("single", f"Only option {hits[0]} matches.", right=hits)


def maths_options(q: Question) -> Mark:
    if not q.get("options"):
        return blank("options", "Typed answer, so there are no options.")
    env, key = values(q), key_index(q)
    vals = option_values(q, env)
    earned, loose, broken = [], [], []
    for i, o in enumerate(q["options"]):
        if i == key:
            continue
        if not o.get("slip") or not o.get("expr"):
            loose.append(LABELS[i])
            continue
        shown_value = exact.read_value(fill(o["text"], env))
        if shown_value is not None and not isinstance(shown_value, tuple) and not exact.same(shown_value, vals[i]):
            broken.append(LABELS[i])
        else:
            earned.append(LABELS[i])
    if broken:
        return failed("options", f"Option {', '.join(broken)} does not print the number its own mistake gives.", broken=broken)
    if loose:
        return query("options", f"Nobody can say which mistake leads to option {', '.join(loose)}.", 0.1 * len(loose), loose=loose)
    return passed("options", f"Each of {', '.join(earned)} is what a named mistake comes to when it is worked out.", earned=earned)


def _letters(step: dict[str, Any], env: dict[str, Any]) -> dict[str, Any]:
    out = dict(env)
    from stet.sandbox import evaluate

    for k, expr in (step.get("where") or {}).items():
        out[k] = evaluate(str(expr), env)
    return out


CLUMSY = re.compile(r"\\d?frac\{(-?\d+)\}\{\1\}|(?<![\d.}])1\s?[a-z](?![a-z])|[+-]\s*-\s*\d|\\d?frac\{\d+\}\{1\}")


def _plain(tex: str) -> str:
    return re.sub(r"\\d?frac\{([^}]*)\}\{([^}]*)\}", r"\1/\2", tex)


def maths_working(q: Question) -> Mark:
    steps = (q.get("solution") or {}).get("steps") or []
    if not steps:
        return failed("working", "There is no working.")
    env = values(q)
    read = unread = 0
    wrong = []
    clumsy = None
    for n, s in enumerate(steps, 1):
        if not s.get("tex"):
            continue
        odd = CLUMSY.search(fill(s["tex"], env, tex=True))
        if odd and not clumsy:
            clumsy = (n, odd[0])
        try:
            letters = _letters(s, env)
        except Exception as e:  # noqa: BLE001 - a letter nobody can work out makes the line unreadable
            return failed("working", f"Step {n} uses a letter whose value cannot be worked out: {e}.", step=n)
        for ln in lines(fill(s["tex"], env, tex=True), letters):
            if ln.holds is None:
                unread += 1
            elif ln.holds:
                read += 1
            else:
                wrong.append({"step": n, "line": f"{ln.left} {ln.relation} {ln.right}", "left": exact.show(ln.left_value), "right": exact.show(ln.right_value)})
    if wrong:
        w = wrong[0]
        return failed("working", f"Step {w['step']} does not hold: the left side is {w['left']}, the right side is {w['right']}.", wrong=wrong, read=read)
    last = " ".join(fill(s["say"] + " " + (s.get("tex") or ""), env) for s in steps[-2:])
    answer = exact.show(env["answer"])
    lands = answer in last or exact.show(env["answer"], "tex") in last or exact.show(env["answer"], "in") in last
    if not read:
        return query("working", "No line of the working could be tested.", 0.2, unread=unread)
    if not lands:
        return query("working", f"All {read} tested lines hold, but the last step does not say {answer}.", 0.1, read=read, unread=unread)
    if clumsy:
        return query("working", f"Every line holds, but step {clumsy[0]} prints {_plain(clumsy[1])}, which nobody would write by hand.", 0.1, read=read, unread=unread)
    note = f"{'Both' if read == 2 else f'All {read}'} printed equations hold when they are worked out as printed." if read > 1 else "The printed equation holds when it is worked out as printed."
    return passed("working", note, read=read, unread=unread)


# ---------------------------------------------------------------- logic sets


def puzzle_marks(item: Question, q: Question, puzzle: Puzzle, worlds: list[dict[str, Any]]) -> dict[str, Mark]:
    """Key, one answer, wrong options and working for one question of a set."""
    names = item["world"].get("labels") or {}
    out: dict[str, Mark] = {}
    try:
        r = judge(puzzle, q, worlds)
    except Exception as e:  # noqa: BLE001 - a question the solver cannot read has no proof
        return {"key": failed("key", f"The solver could not read this question: {type(e).__name__}: {e}.")}
    n = r["worlds"]
    arr = f"{n} arrangement{'s' if n != 1 else ''}"
    if r.get("problem"):
        return {"key": failed("key", "No arrangement fits the clues together with this question's extra condition.")}
    if q.get("options"):
        i = key_index(q)
        right = [LABELS[k] for k in r["right"]]
        if not right:
            why = f"This has {len(r.get('values', []))} possible answers across {arr}: {', '.join(r.get('values', [])[:5])}." if len(r.get("values", [])) > 1 else "None of the options is right."
            out["single"] = failed("single", why, worlds=n, values=r.get("values"))
            out["key"] = failed("key", f"The key says {q['key']}, but the clues do not settle it." if len(r.get("values", [])) > 1 else f"The key says {q['key']}. The clues rule it out.", worlds=n)
        else:
            out["key"] = (
                passed("key", f"The solver listed every arrangement that fits ({n}). {q['key']} is right in {'it' if n == 1 else 'the way the question asks'}.", worlds=n, kind=r["kind"])
                if i in r["right"]
                else failed("key", f"The solver gets {' and '.join(right)}. The key says {q['key']}.", right=right, worlds=n)
            )
            out["single"] = passed("single", f"Only option {right[0]} works across {arr}.", right=right) if len(right) == 1 else failed("single", f"Options {' and '.join(right)} are both right.", right=right)
        cases = {}
        for k, o in enumerate(r["options"]):
            if k == i:
                continue
            if o.get("case"):
                cases[LABELS[k]] = {names.get(v, v): names.get(w, w) for v, w in o["case"].items()}
        out["options"] = passed("options", "For each wrong option there is an arrangement on file that breaks it." if cases else f"Each wrong option is ruled out by the {arr}.", cases=cases) if i in r["right"] else blank("options", "Wait for a right key first.")
    else:
        want = exact.read_value(str(q["answer"]))
        want = want if want is not None else q["answer"]
        if "_answer" not in r:
            out["single"] = failed("single", f"The clues allow {len(r['values'])} answers: {', '.join(r['values'][:6])}.", values=r["values"])
            out["key"] = failed("key", "The clues do not settle this question.", worlds=n)
        else:
            ok = exact.same(r["_answer"], want)
            out["key"] = passed("key", f"The solver listed every arrangement that fits ({n}) and gets {r['answer']} each time.", worlds=n, kind=r["kind"]) if ok else failed("key", f"The solver gets {r['answer']}. The key says {q['answer']}.", worlds=n)
            out["single"] = passed("single", f"The answer is {r['answer']} in all of the {arr}." if n > 1 else "One arrangement, one answer.")
        out["options"] = blank("options", "Typed answer, so there are no options.")
    out["working"] = puzzle_working(item, q, puzzle)
    return out


def puzzle_working(item: Question, q: Question, puzzle: Puzzle) -> Mark:
    """Each deduction is tried against only the clues it quotes and what was shown before it."""
    given = (q.get("ask") or {}).get("given")
    shared = [(s, None) for s in (item.get("solution") or {}).get("steps") or []]
    own = [(s, given) for s in (q.get("solution") or {}).get("steps") or []]
    if not own and not shared:
        return failed("working", "There is no working.")
    before: list[str] = []
    tested = 0
    for n, (s, g) in enumerate([*shared, *own], 1):
        claim = s.get("claim")
        if not claim:
            continue
        where = f"opening step {n}" if n <= len(shared) else f"step {n - len(shared)}"
        try:
            world = follows(puzzle, claim, s.get("uses") or [], before, g)
        except (Refused, TooSlow, SyntaxError, TypeError, KeyError, IndexError) as e:
            return query("working", f"The claim in {where} could not be tested: {e}.", 0.2, step=n)
        if world is not None:
            return failed("working", f"The claim in {where} does not follow from the clues it quotes.", step=n, case=world, claim=claim)
        tested += 1
        before.append(claim)
    if not tested:
        return query("working", "No deduction in the working could be tested.", 0.2)
    return passed("working", f"{tested} deductions, each one forced by the clues it quotes.", tested=tested)


# ---------------------------------------------------------------- reading


SUPPORTS = "supported"
STANCES = {
    "supported": "the passage says this",
    "contradicted": "the passage says the opposite",
    "not stated": "the passage never says this",
    "too strong": "the passage says less than this",
    "half right": "one half is in the passage, the other is not",
    "off the point": "true of the passage, but not what was asked",
}


def reading_marks(item: Question, q: Question) -> dict[str, Mark]:
    """Every option is judged against numbered lines of the passage."""
    sents = item.get("sentences") or []
    opts, i = q.get("options") or [], key_index(q)
    out: dict[str, Mark] = {}
    bad = [LABELS[k] for k, o in enumerate(opts) if any(not 1 <= n <= len(sents) for n in o.get("lines") or [])]
    if bad:
        return {"key": failed("key", f"Option {', '.join(bad)} quotes a line that is not in the passage.")}
    if i is None:
        return {"key": failed("key", "There is no key.")}
    key = opts[i]
    want = q.get("want", SUPPORTS)
    cut = q.get("cut") or {}
    if not key.get("lines"):
        out["key"] = failed("key", "Nothing in the passage is quoted for the keyed option.")
    else:
        where = _where(key["lines"])
        if cut and cut.get("still_right") is True:
            out["key"] = query("key", f"With {where} taken out, readers still pick {q['key']}. The quoted lines are not what decides it.", 0.15, lines=key["lines"], cut=cut)
        elif cut:
            out["key"] = passed("key", f"Rests on {where}. Take them out and readers stop choosing {q['key']}.", lines=key["lines"], cut=cut)
        else:
            out["key"] = passed("key", f"Rests on {where}.", lines=key["lines"])
    rivals = [LABELS[k] for k, o in enumerate(opts) if k != i and o.get("stance") == want]
    out["single"] = failed("single", f"The passage also bears out option {', '.join(rivals)}.", rivals=rivals) if rivals else passed("single", "No other option is borne out by the passage.")
    named = [LABELS[k] for k, o in enumerate(opts) if k != i and o.get("stance") in STANCES and o.get("why")]
    missing = [LABELS[k] for k, o in enumerate(opts) if k != i and LABELS[k] not in named]
    out["options"] = passed("options", f"Each of {', '.join(named)} goes wrong in a way the passage shows.", flaws={LABELS[k]: opts[k]["stance"] for k in range(len(opts)) if k != i}) if not missing else query("options", f"No reason is given against option {', '.join(missing)}.", 0.1 * len(missing))
    steps = (q.get("solution") or {}).get("steps") or []
    quotes = [m for s in steps for m in re.findall(r"“([^”]{6,})”", s["say"])]
    text = _flat(" ".join(sents))
    lost = [x for x in quotes if _flat(x) not in text]
    if not steps:
        out["working"] = failed("working", "There is no working.")
    elif lost:
        out["working"] = failed("working", "The explanation quotes words that are not in the passage.", lost=lost)
    else:
        out["working"] = passed("working", f"{len(quotes)} quotation{'s' if len(quotes) != 1 else ''}, each found word for word in the passage." if quotes else "Each reason points to numbered lines.", quotes=len(quotes))
    return out


def _flat(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def _where(ns: list[int]) -> str:
    ns = sorted(set(ns))
    return f"line {ns[0]}" if len(ns) == 1 else f"lines {', '.join(map(str, ns[:-1]))} and {ns[-1]}"


# ---------------------------------------------------------------- shared boxes


def reader_mark(q: Question) -> Mark:
    """What the second readers answered. They were shown the question and nothing else."""
    rs = [r for r in (q.get("evidence") or {}).get("readers") or [] if r.get("answer") not in (None, "")]
    if not rs:
        return blank("reader", "Nobody has read this one yet.")
    agree = [r for r in rs if r.get("agrees")]
    closed = (q.get("evidence") or {}).get("closed_book")
    if len(agree) == len(rs):
        other = (q.get("evidence") or {}).get("closed_book_other") or {}
        blind = (closed or {}).get("right", 0) + other.get("right", 0)
        tries = (closed or {}).get("of", 0) + other.get("of", 0)
        if closed and blind >= 0.8 * tries:
            return query("reader", f"{'Both' if len(rs) == 2 else f'All {len(rs)}'} readers agree, but it was also picked {blind} times in {tries} without the passage. The options give it away.", 0.32, readers=rs, closed_book=closed)
        extra = f" Without the passage it was picked {blind} times in {tries}." if closed else ""
        return passed("reader", f"{_count(len(rs))} who saw only the question got the same answer.{extra}", readers=rs, closed_book=closed)
    others = sorted({str(r["answer"]) for r in rs if not r.get("agrees")})
    if len(agree) * 2 > len(rs):
        return query("reader", f"{len(agree)} of {len(rs)} readers agree with the key. The other answer was {', '.join(others)}.", 0.35, readers=rs)
    return failed("reader", f"Only {len(agree)} of {len(rs)} readers got the key. They answered {', '.join(others)}.", readers=rs)


def _count(n: int) -> str:
    return {1: "One reader", 2: "Two readers", 3: "Three readers", 4: "Four readers", 5: "Five readers"}.get(n, f"{n} readers")


def wording_mark(notes: list[wording.Note]) -> Mark:
    heavy = {"none-of-these", "unfilled", "no-question", "hidden-number"}
    if not notes:
        return passed("wording", "None of the phrases that usually cause trouble are here.")
    risk = min(0.45, sum(0.3 if n.code in heavy else 0.08 for n in notes))
    first = notes[0]
    more = f" ({len(notes) - 1} more)" if len(notes) > 1 else ""
    return query("wording", f"“{first.phrase}”: {first.why}{more}", risk, notes=[asdict(n) for n in notes])


def repeat_mark(entry: clones.Entry, bank: clones.Bank | None, siblings: set[str] = frozenset()) -> Mark:  # type: ignore[assignment]
    if bank is None or not bank.entries:
        return blank("repeat", "There is nothing to compare it with yet.")
    found = bank.nearest(entry, siblings)
    hits = [m for m in found if clones.is_repeat(m)]
    ev = {"nearest": [asdict(m) for m in found], "compared": len(bank.entries)}
    if hits:
        m = hits[0]
        why = {"behaviour": "Give both the same numbers and they always give the same answer", "words": f"They share {m.score:.0%} of their three-word runs", "meaning": f"Their meaning is {m.score:.0%} alike"}[m.layer]
        say = f"This reads a lot like {m.other}. {why}." if m.layer == "meaning" else f"This is {m.other} again. {why}."
        return Mark("repeat", "fail" if m.layer == "behaviour" or m.score > 0.8 and m.layer == "words" else "query", say, 1.0 if m.layer == "behaviour" else 0.35, ev)
    top = max((m.score for m in found if m.layer != "behaviour"), default=0.0)
    return passed("repeat", f"Nothing like it among {len(bank.entries):,} questions. The closest scores {top:.2f}.", **ev)


def level_mark(q: Question) -> Mark:
    """The level we asked for, the level readers gave without being told, and how often small models from other labs solved it."""
    asked, lv = q.get("lod"), (q.get("evidence") or {}).get("level") or {}
    rated, small = lv.get("rated"), lv.get("small_models") or {}
    if not rated:
        return blank("level", "Nobody has rated it yet.")
    if rated == asked:
        split = sorted(set(lv.get("ratings") or []))
        return passed("level", f"Asked for level {asked}. Two readers who were not told split between {split[0]} and {split[-1]}, and the harder one counts." if len(split) > 1 else f"Asked for level {asked}, and that is what it was called by readers who were not told.", **lv)
    final = lv.get("final") or asked
    solved = f"small models from other labs got it right {small.get('right')} times in {small.get('of')}"
    if final != asked:
        say = f"Asked for level {asked}. The readers said {rated} and {solved}, so it is printed as level {final}."
        return passed("level", say, **lv) if final == rated else query("level", say, 0.12, **lv)
    say = f"Asked for level {asked}, but it reads {'easier' if rated < asked else 'harder'}: {rated}."
    if small.get("of", 0) >= 3:
        say += f" {solved[0].upper()}{solved[1:]}, which does not settle it, so the level stays."
    return query("level", say, 0.12 if abs(rated - asked) == 1 else 0.35, **lv)


def check_maths(q: Question, bank: clones.Bank | None = None, vector: Any = None) -> list[Mark]:
    try:
        values(q)
        option_values(q)
    except Exception as e:  # noqa: BLE001 - a question that cannot be printed cannot be checked
        return [failed("key", f"The numbers cannot be worked out: {type(e).__name__}: {e}."), *[blank(b, "Waiting for the numbers.") for b in BOX_IDS[1:]]]
    key, found = maths_key(q)
    marks = [key, reader_mark(q), maths_single(q, found), wording_mark(wording.maths(q)), maths_options(q), maths_working(q), repeat_mark(clones.Bank.entry(q, vector), bank), level_mark(q)]
    return marks


def check_puzzle(item: Question, bank: clones.Bank | None = None) -> list[list[Mark]]:
    """One row of marks for each question in the set."""
    puzzle = Puzzle(item["world"])
    rows = []
    try:
        worlds = puzzle.solve().worlds
    except (Refused, TooSlow) as e:
        worlds, problem = [], str(e)
    else:
        problem = "No arrangement fits all the clues." if not worlds else ""
    for q in item["questions"]:
        if problem:
            rows.append([failed("key", problem), *[blank(b, "Waiting for a set that works.") for b in BOX_IDS[1:]]])
            continue
        m = puzzle_marks(item, q, puzzle, worlds)
        notes = wording.words(q["stem"], [o["text"] for o in q.get("options") or []], key_index(q))
        entry = clones.Entry(q["id"], q["stem"], clones.shingles(item["setup"] + " " + q["stem"]))
        kin = {x["id"] for x in item["questions"]}
        m.update(reader=reader_mark(q), wording=wording_mark(notes), repeat=repeat_mark(entry, bank, kin), level=level_mark({**q, "lod": q.get("lod", item["lod"])}))
        rows.append([m.get(b, blank(b, "Not reached.")) for b in BOX_IDS])
    return rows


def check_reading(item: Question, bank: clones.Bank | None = None) -> list[list[Mark]]:
    rows = []
    for q in item["questions"]:
        m = reading_marks(item, q)
        notes = wording.words(q["stem"], [o["text"] for o in q.get("options") or []], key_index(q))
        entry = clones.Entry(q["id"], q["stem"], clones.shingles(" ".join(o["text"] for o in q.get("options") or []) + " " + q["stem"]))
        kin = {x["id"] for x in item["questions"]}
        m.update(reader=reader_mark(q), wording=wording_mark(notes), repeat=repeat_mark(entry, bank, kin), level=level_mark({**q, "lod": q.get("lod", item["lod"])}))
        rows.append([m.get(b, blank(b, "Not reached.")) for b in BOX_IDS])
    return rows


def check_verbal(q: Question, source: str, bank: clones.Bank | None = None) -> list[Mark]:
    """Para jumbles, odd sentences and summaries. The author's own paragraph is the reference."""
    book = _flat(source)
    used = q.get("sentences") or [q["paragraph"]]
    known = [len(clones.shingles(s) & clones.shingles(source)) / max(1, len(clones.shingles(s))) for s in used]
    m: dict[str, Mark] = {}
    if q["kind"] == "jumble":
        right = [q["sentences"][int(c) - 1] for c in q["answer"]]
        at = [book.find(" ".join(_flat(s).split()[-5:])) for s in right]
        placed = [a for a in at if a >= 0]
        if len(placed) >= 3 and placed == sorted(placed):
            m["key"] = passed("key", "This is the order the author wrote them in.", reference="source order")
        else:
            m["key"] = query("key", "The sentences were edited, so the author's order cannot be confirmed by matching.", 0.15)
        m["working"] = passed("working", f"{len(q['solution']['steps'])} joins, each with the word that fixes it.") if len(q["solution"]["steps"]) >= 3 else query("working", "A join has no reason given.", 0.15)
    elif q["kind"] == "odd":
        m["key"] = passed("key", "The other four follow one another in the author's text.", reference="source paragraph")
        m["working"] = passed("working", "The reason names what the four do together.")
    else:
        m["key"] = passed("key", "Checked against the author's paragraph, printed in full above the options.", reference="paragraph")
        m["working"] = passed("working", "Each wrong option says what it lost, added or twisted.")
        m["options"] = passed("options", "Each wrong option says what it lost, added or twisted.")
    if min(known) < 0.5:
        m["key"] = query("key", "One sentence is not the author's. Check it against the source.", 0.2, known=[round(k, 2) for k in known])
    votes = (q.get("evidence") or {}).get("readers") or []
    rivals = sorted({str(r["rival"]) for r in votes if r.get("rival")})
    m["single"] = query("single", f"A reader would also defend {', '.join(rivals)}.", 0.15 * len(rivals), rivals=rivals) if rivals else passed("single", "No reader could defend a second answer.")
    m["reader"] = reader_mark(q)
    m["wording"] = wording_mark(wording.words(q["stem"], [o["text"] for o in q.get("options") or []], key_index(q)))
    m["repeat"] = repeat_mark(clones.Entry(q["id"], " ".join(used), clones.shingles(" ".join(used))), bank)
    m["level"] = level_mark(q)
    return [m.get(b, blank(b, "Typed answer, so there are no options.")) for b in BOX_IDS]


def verdict(marks: list[Mark]) -> dict[str, Any]:
    """stands, waits (for a person) or struck. Risk is 1 - the product of what each query leaves standing."""
    fails = [m.box for m in marks if m.status == "fail"]
    risk = 1 - math.prod(1 - m.risk for m in marks if m.status == "query")
    risk = round(1.0 if fails else risk, 3)
    unread = [m.box for m in marks if m.status == "blank" and m.box in ("key", "reader")]
    if fails:
        word = "struck"
    elif risk >= WAITS_AT or unread:
        word = "waits"
    else:
        word = "stands"
    return {"verdict": word, "risk": risk, "because": fails or [m.box for m in marks if m.status == "query"] or unread}


__all__ = ["BOXES", "BOX_IDS", "Mark", "check_maths", "check_puzzle", "check_reading", "check_verbal", "params_used", "verdict"]
