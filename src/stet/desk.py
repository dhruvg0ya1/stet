"""From a brief to a verdict.

  write    a model drafts the question, its proof, its wrong options and its working, using cards from the shelf
  check    code runs the proof and tests every line; other models read it blind
  repair   the writer gets the marks back and may try again, twice
  decide   stands, waits for a person, or struck

The writer never sees a pass mark before it earns one, and it cannot overrule a check.
"""

from __future__ import annotations

import ast
import copy
import json
import random
import re
import zlib
from collections.abc import Callable
from dataclasses import dataclass, field
from importlib import resources
from statistics import median
from typing import Any

from stet import exact
from stet.checks import BOXES, Mark, check_maths, check_puzzle, check_reading, check_verbal, verdict
from stet.clones import Bank
from stet.llm import Model, ModelError, plain
from stet.puzzle import Puzzle, worth
from stet.question import LABELS, Question, option_values, printed, values
from stet.sandbox import call

VERSION = "2026-12-17"


def prompt(name: str) -> str:
    return resources.files("stet.prompts").joinpath(name).read_text(encoding="utf-8")


def render(name: str, **kw: Any) -> str:
    out = prompt(name)
    for k, v in kw.items():
        out = out.replace("{" + k + "}", str(v))
    return out.replace("{{", "{").replace("}}", "}")


S = {"type": "string"}


def arr(props: dict[str, Any], **kw: Any) -> dict[str, Any]:
    return {"type": "array", "items": obj(props), **kw}


def obj(props: dict[str, Any]) -> dict[str, Any]:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


MATHS = obj(
    {
        "stem": S,
        "params": arr({"name": S, "value": S}),
        "let": arr({"name": S, "expr": S}),
        "answer": S,
        "unit": S,
        "right_text": S,
        "wrong": arr({"text": S, "expr": S, "slip": S}),
        "proof": S,
        "proof_note": S,
        "idea": S,
        "steps": arr({"say": S, "tex": S, "where": arr({"letter": S, "expr": S})}),
        "shortcut": S,
        "remember": S,
        "cards": {"type": "array", "items": S},
        "seconds": {"type": "integer"},
    }
)
READ = obj({"working": S, "answer": S, "missing": S, "other_reading": S, "other_answer": S, "level": {"type": "integer"}, "seconds": {"type": "integer"}})


@dataclass(frozen=True)
class Brief:
    id: str
    topic: str
    skill: str
    lod: int
    format: str = "mcq"


@dataclass
class Draft:
    """One attempt, with what the checks said about it."""

    question: Question
    marks: list[Mark]
    verdict: dict[str, Any]
    tape: str = ""


@dataclass
class Outcome:
    brief: Brief
    attempts: list[Draft] = field(default_factory=list)
    problem: str = ""
    usage: dict[str, float] = field(default_factory=lambda: {"calls": 0, "in": 0, "out": 0, "usd": 0.0, "s": 0.0})

    @property
    def final(self) -> Draft | None:
        """The best attempt: one that stands before one that does not, then the one read as hardest, then the latest."""
        rank = {"stands": 2, "waits": 1, "struck": 0}
        best = None
        for d in self.attempts:
            rated = min(_rated(d.question), self.brief.lod)
            score = (rank[d.verdict["verdict"]], rated if self.brief.lod == 3 else 0, -round(d.verdict.get("risk", 0), 1))
            if best is None or score >= best[0]:
                best = (score, d)
        return best[1] if best else None

    def spend(self, r: Any) -> None:
        for k, v in (("calls", 1), ("in", r.tokens_in), ("out", r.tokens_out), ("usd", r.cost_usd), ("s", r.seconds)):
            self.usage[k] = round(self.usage[k] + v, 6)


def settle(levels: list[int]) -> dict[str, Any]:
    """One level out of several. A split goes to the harder one, because strong models find everything easy."""
    return {"rated": int(median(levels) + 0.5), "ratings": levels} if levels else {}


def _rated(q: Question) -> int:
    return ((q.get("evidence") or {}).get("level") or {}).get("rated") or 0


def _number(text: str) -> Any:
    t = text.strip()
    return int(t) if t.lstrip("-").isdigit() else t


def code(text: str) -> str:
    """Models sometimes send a program on one line with the line breaks spelled out."""
    t = text.strip()
    if "\n" not in t and "\\n" in t:
        t = t.replace("\\n", "\n").replace("\\t", "    ").replace('\\"', '"')
    # Everything these modules offer is already on the proof's table, so the import lines can simply go.
    tables = "math|fractions|itertools|collections"
    short = [a for a in re.findall(rf"^\s*import (?:{tables}) as (\w+)\s*$", t, flags=re.M)]
    t = re.sub(rf"^(\s*)from (?:{tables}) import (.*)$", lambda m: "\n".join(f"{m[1]}{b} = {a}" for a, b in re.findall(r"(\w+) as (\w+)", m[2])), t, flags=re.M)
    t = re.sub(rf"^\s*import (?:{tables})(?: as \w+)?\s*$", "", t, flags=re.M)
    return re.sub(rf"\b(?:{'|'.join([tables, *short])})\.(?=[A-Za-z])", "", t).strip()


_NOT_VERBS = {"this", "its", "his", "hers", "ours", "yours", "theirs", "thus", "plus", "minus", "less", "unless", "as", "is", "was", "has"}
_AFTER = {"the", "a", "an", "to", "there", "only", "that", "it", "them", "with", "for", "on", "up", "out", "back", "all", "both", "at", "in"}


def _base(word: str) -> str | None:
    """'takes' -> 'take', 'stops' -> 'stop', 'applies' -> 'apply'; None when the word does not look like a verb with -s."""
    w = word.lower()
    if len(w) < 4 or not w.isalpha() or not w.endswith("s") or w.endswith(("ss", "us", "is")) or w in _NOT_VERBS:
        return None
    if w.endswith("ies"):
        return word[:-3] + "y"
    if w.endswith(("sses", "shes", "ches", "xes", "zes", "oes")):
        return word[:-2]
    return word[:-1]


def you_form(slip: str) -> str:
    """A slip has to finish "You get this if you ...". Writers sometimes give it as "takes the LCM ... and stops there", which would
    print as "if you takes". The leading verb, and a verb that follows "and" or "but", go back to the plain form."""
    words = slip.split(" ")
    first = _base(words[0]) if words else None
    if not first:
        return slip
    words[0] = first
    for i in range(1, len(words) - 1):
        if words[i] in ("and", "but", "then") and (b := _base(words[i + 1])) and (i + 2 == len(words) or words[i + 2].lower().strip(",.;:") in _AFTER):
            words[i + 1] = b
    return " ".join(words)


def assemble(b: Brief, d: dict[str, Any]) -> Question:
    """The model's answer, put into the stored shape with the options in a fixed shuffled order."""
    d = plain(d)
    q: Question = {
        "id": b.id, "section": "QA", "topic": b.topic, "skill": b.skill, "lod": b.lod, "format": b.format,
        "stem": d["stem"].strip(), "params": {p["name"]: _number(p["value"]) for p in d["params"]},
        "let": [[x["name"], x["expr"]] for x in d["let"]], "answer": d["answer"], "unit": d.get("unit", ""),
    }  # fmt: skip
    wrong = [{"text": w["text"], "expr": w["expr"], "slip": you_form(w["slip"].strip().rstrip("."))} for w in d["wrong"]]
    if b.format == "mcq":
        if len(wrong) < 3:
            raise ValueError(f"a multiple-choice question needs three wrong options, got {len(wrong)}")
        options = [{"text": d["right_text"], "expr": "answer"}, *wrong[:3]]
        random.Random(zlib.crc32(b.id.encode())).shuffle(options)
        q["options"] = options
        q["key"] = LABELS[next(i for i, o in enumerate(options) if o["expr"] == "answer")]
    else:
        q["slips"] = wrong[:3]
    q["proof"], q["proof_note"] = code(d["proof"]), d["proof_note"]
    q["solution"] = {
        "idea": d["idea"],
        "steps": [{"say": s["say"], "tex": s["tex"], **({"where": {w["letter"]: w["expr"] for w in s["where"]}} if s["where"] else {})} for s in d["steps"]],
        "shortcut": d["shortcut"],
        "remember": d["remember"],
    }
    q["cards"] = d["cards"]
    q["seconds"] = d["seconds"]
    return q


def put_key_at(q: Question, label: str) -> Question:
    """Moves the right option to a given letter, so the bank has as many A keys as D keys."""
    opts = q.get("options")
    if not opts or q["key"] == label:
        return q
    i, j = LABELS.index(q["key"]), LABELS.index(label)
    opts[i], opts[j] = opts[j], opts[i]
    q["key"] = label
    return q


def as_exam(q: Question) -> str:
    """The question as a candidate sees it, without the options: a reader has to produce the number, not pick it."""
    p = printed(q)
    tail = f"\n(The answer is a number{', in ' + q['unit'] if q.get('unit') else ''}.)"
    return p["stem"] + tail


def second_reading(q: Question, reader: Model, spend: Callable[[Any], None] | None = None) -> dict[str, Any]:
    """One blind attempt. The reader does not know the key, the options, the level asked for, or that there is a proof."""
    r = reader.ask(render("read_maths.md", question=as_exam(q), levels=prompt("levels.md")), READ, "You solve CAT questions carefully.")
    if spend:
        spend(r)
    d = plain(r.data)
    key = values(q)["answer"]
    got = exact.read_value(d["answer"])
    other = exact.read_value(d["other_answer"]) if d.get("other_answer") else None
    out = {"model": r.model, "answer": d["answer"], "agrees": bool(got is not None and exact.same(got, key)), "level": d["level"], "seconds": d["seconds"]}
    if d.get("missing"):
        out["missing"] = d["missing"]
    if d.get("other_reading") and other is not None and not exact.same(other, key):
        out["other_reading"], out["other_answer"] = d["other_reading"], d["other_answer"]
        if q.get("options"):
            hit = [LABELS[i] for i, v in enumerate(option_values(q)) if v is not None and exact.same(v, other)]
            if hit:
                out["other_option"] = hit[0]
    return out


def read_by_all(q: Question, readers: list[Model], spend: Callable[[Any], None] | None = None) -> None:
    rows = []
    for m in readers:
        try:
            rows.append(second_reading(q, m, spend))
        except ModelError as e:
            rows.append({"model": m.name, "answer": "", "agrees": False, "error": str(e)[:120]})
    levels = [r["level"] for r in rows if r.get("level")]
    q["evidence"] = {"readers": rows, "level": settle(levels)}


EXPLAIN = obj({"idea": S, "steps": arr({"say": S, "tex": S, "where": arr({"letter": S, "expr": S})}), "shortcut": S, "remember": S, "more": arr({"name": S, "expr": S})})


def put_solution(q: Question, d: dict[str, Any]) -> Question:
    """The same question with a new solution. Names the new solution needs are worked out before the answer."""
    d = plain(d)
    have = {*q["params"], *(n for n, _ in q["let"])}
    q["let"] = [*q["let"], *[[x["name"], x["expr"]] for x in d["more"] if x["name"] not in have]]
    q["solution"] = {
        "idea": d["idea"],
        "steps": [{"say": s["say"], "tex": s["tex"], **({"where": {w["letter"]: w["expr"] for w in s["where"]}} if s["where"] else {})} for s in d["steps"]],
        "shortcut": d["shortcut"],
        "remember": d["remember"],
    }
    return q


def explain_again(q: Question, note: str, writer: Model, spend: Callable[[Any], None] | None = None) -> tuple[Question, str]:
    """Sends a solution back to the writer with a coach's note. The question, its options and its proof are not touched."""
    env = values(q)
    names = "\n".join([*(f"- {n} = {exact.show(env[n])} (given)" for n in q["params"]), *(f"- {n} = {e} = {exact.show(env[n])}" for n, e in q["let"]), f"- answer = {q['answer']} = {exact.show(env['answer'])}"])
    r = writer.ask(render("explain_again.md", question=printed(q)["stem"], names=names, solution=json.dumps(q["solution"], ensure_ascii=False, indent=1), note=note), EXPLAIN, prompt("system_write.md"))
    if spend:
        spend(r)
    return put_solution(copy.deepcopy(q), r.data), r.key


PROVE = obj({"proof": S, "open": S})
PROVER = "You turn exam questions into programs, word for word."


def second_proof(q: Question, prover: Model, spend: Callable[[Any], None] | None = None) -> dict[str, Any]:
    """Another model writes its own program from the printed words alone. It has seen neither the first proof nor the key.

    The first proof was written by someone who knew what the question was meant to say. This one only knows what it says. If a
    condition is missing from the print, this is the program that finds two answers.
    """
    r = prover.ask(render("prove_again.md", question=as_exam(q)), PROVE, PROVER)
    if spend:
        spend(r)
    d = plain(r.data)
    out: dict[str, Any] = {"model": r.model, "proof": code(d["proof"]), "open": d["open"].strip()}
    try:
        got = call(out["proof"], {}, seconds=8.0)
    except Exception as e:  # noqa: BLE001 - a program that does not run tells us nothing about the question
        return {**out, "problem": f"{type(e).__name__}: {e}"[:160]}
    found = exact.distinct(got if isinstance(got, list) else [got])
    key = values(q)["answer"]
    return {**out, "found": [exact.show(v) for v in found[:8]], "count": len(found), "agrees": any(exact.same(v, key) for v in found)}


def complaints(marks: list[Mark]) -> str:
    names = {b[0]: b[1] for b in BOXES}
    rows = [f"- {names[m.box]} ({m.status}): {m.note}" for m in marks if m.status in ("fail", "query")]
    return "\n".join(rows) or "- nothing"


def write_maths(b: Brief, writer: Model, readers: list[Model], bank: Bank | None = None, cards: str = "", avoid: str = "", tries: int = 3, letter: str | None = None, insist: bool = False) -> Outcome:
    """The whole loop for one brief. With insist, a question that reads easier than the brief asked for goes back as well."""
    out = Outcome(b)
    ask = render("write_maths.md", topic=b.topic, skill=b.skill, lod=b.lod, format="multiple choice, four options" if b.format == "mcq" else "typed answer, a whole number", levels=prompt("levels.md"), hard=prompt("level_three.md") if b.lod == 3 else "", cards=cards or "(nothing on the shelf for this)", avoid=avoid or "(nothing yet)", example=prompt("example_maths.json"))
    for n in range(tries):
        try:
            r = writer.ask(ask, MATHS, prompt("system_write.md"))
            out.spend(r)
            q = assemble(b, r.data)
        except (ModelError, KeyError, StopIteration, TypeError, ValueError) as e:
            out.problem = f"{type(e).__name__}: {e}"[:300]
            continue
        if letter:
            put_key_at(q, letter)
        marks = check_maths(q, bank)
        if not any(m.status == "fail" for m in marks):  # blind readers cost money, so broken drafts never reach them
            read_by_all(q, readers, out.spend)
            q["evidence"]["second_proof"] = second_proof(q, readers[-1], out.spend)
            marks = check_maths(q, bank)
        v = verdict(marks)
        out.attempts.append(Draft(q, marks, v, r.key))
        easy = insist and 0 < _rated(q) < b.lod
        rough = any(m.box in ("working", "wording") and m.status == "query" for m in marks)
        if (v["verdict"] == "stands" and not easy and not rough) or n == tries - 1:
            break
        draft = {k: q[k] for k in ("stem", "params", "let", "answer", "options", "slips", "proof", "solution") if k in q}
        ask = render("repair_maths.md", topic=b.topic, skill=b.skill, lod=b.lod, format=b.format, draft=json.dumps(draft, ensure_ascii=False, indent=1), marks=complaints(marks) + _readers_say(q) + (f"\n- Too easy. Two readers who were not told the level called it {_rated(q)}.\n\n" + prompt("level_three.md") if easy and b.lod == 3 else ""))
    return out


def _readers_say(q: Question) -> str:
    rows = []
    for r in (q.get("evidence") or {}).get("readers") or []:
        if r.get("missing"):
            rows.append(f"- A blind reader says this is missing or clashes: {r['missing']}")
        if r.get("other_reading"):
            rows.append(f"- A blind reader saw a second reading: {r['other_reading']} It gives {r['other_answer']}.")
    return ("\n" + "\n".join(rows)) if rows else ""


# ---------------------------------------------------------------- logic sets

INT = {"type": "integer"}
PUZZLE = obj(
    {
        "title": S,
        "setup": S,
        "vars": arr({"name": S, "values": S, "label": S}),
        "different": {"type": "array", "items": {"type": "array", "items": S}},
        "derive": arr({"name": S, "expr": S}),
        "clues": arr({"text": S, "expr": S}),
        "opening": arr({"say": S, "claim": S, "uses": {"type": "array", "items": INT}}),
        "questions": arr(
            {
                "stem": S, "lod": INT, "kind": S, "expr": S, "given": S,
                "right": obj({"text": S, "expr": S}), "wrong": arr({"text": S, "expr": S}), "answer": S,
                "steps": arr({"say": S, "claim": S, "uses": {"type": "array", "items": INT}}),
            }
        ),
        "cards": {"type": "array", "items": S},
    }
)  # fmt: skip
TRANSLATION = obj({"clues": arr({"number": INT, "expr": S, "doubt": S}), "extra": {"type": "array", "items": S}})
READ_SET = obj({"answers": arr({"number": INT, "answer": S, "level": INT, "seconds": INT}), "doubt": S})


@dataclass
class SetDraft:
    item: Question
    rows: list[list[Mark]]
    verdicts: list[dict[str, Any]]
    tape: str = ""


def assemble_puzzle(b: Brief, d: dict[str, Any], letters: str) -> Question:
    d = plain(d)
    item: Question = {
        "id": b.id, "section": "DILR", "topic": b.topic, "skill": b.skill, "lod": b.lod, "title": d["title"].strip(), "setup": d["setup"].strip(),
        "world": {
            "vars": {v["name"]: v["values"] for v in d["vars"]},
            "labels": {v["name"]: v["label"] for v in d["vars"]},
            "different": [g for g in d["different"] if g],
            "derive": [[x["name"], x["expr"]] for x in d["derive"]],
            "rules": [{"text": c["text"], "expr": c["expr"]} for c in d["clues"]],
        },
        "solution": {"steps": [_claim(s) for s in d["opening"]]},
        "questions": [],
        "cards": d["cards"],
    }  # fmt: skip
    k = 0
    for n, x in enumerate(d["questions"], 1):
        ask = {"kind": x["kind"], **({"expr": x["expr"]} if x["expr"] else {}), **({"given": x["given"]} if x["given"] else {})}
        q: Question = {"id": f"{b.id}-{n}", "lod": max(1, min(3, x["lod"])), "stem": x["stem"].strip(), "ask": ask}
        if x["wrong"] and x["right"]["text"]:
            opts = [{"text": w["text"], "expr": w["expr"]} for w in x["wrong"][:3]]
            random.Random(zlib.crc32(q["id"].encode())).shuffle(opts)
            letter = letters[k % len(letters)]
            k += 1
            opts.insert(LABELS.index(letter), {"text": x["right"]["text"], "expr": x["right"]["expr"]})
            q.update(format="mcq", options=opts, key=letter)
        else:
            q.update(format="tita", answer=_number(x["answer"]))
        q["solution"] = {"steps": [_claim(s) for s in x["steps"]]}
        item["questions"].append(q)
    return item


def _claim(s: dict[str, Any]) -> dict[str, Any]:
    return {"say": s["say"], **({"claim": s["claim"], "uses": s["uses"]} if s["claim"].strip() else {})}


def set_text(item: Question) -> str:
    clues = "\n".join(f"{n}. {r['text']}" for n, r in enumerate(item["world"]["rules"], 1))
    return f"{item['setup']}\n\n{clues}"


def question_text(item: Question) -> str:
    rows = []
    for n, q in enumerate(item["questions"], 1):
        rows.append(f"Q{n}. {q['stem']}")
        rows += [f"   {LABELS[i]}. {o['text']}" for i, o in enumerate(q.get("options") or [])]
        if not q.get("options"):
            rows.append("   (typed answer)")
    return "\n".join(rows)


def _is_code(text: str) -> bool:
    """Translators add remarks in plain English. Those are not clues."""
    try:
        ast.parse(text.strip(), mode="eval")
    except SyntaxError:
        return False
    return bool(text.strip())


def translate_again(item: Question, reader: Model, spend: Callable[[Any], None]) -> dict[str, Any]:
    """A second model turns the English into clues without seeing the first translation. The solver compares the two lists of arrangements."""
    w = item["world"]
    names = "\n".join(f"- {n}: {w['labels'].get(n, n)}, one of {v}" for n, v in w["vars"].items())
    names += "".join(f"\n- {', '.join(g)} are all different" for g in w["different"])
    r = reader.ask(render("translate_puzzle.md", set=set_text(item), names=names), TRANSLATION, "You translate sentences into logic, exactly.")
    spend(r)
    d = plain(r.data)
    theirs = {**w, "derive": [], "rules": [{"text": "", "expr": c["expr"]} for c in d["clues"] if c["expr"].strip()] + [{"text": "", "expr": e} for e in d["extra"] if _is_code(e)]}
    out: dict[str, Any] = {"model": r.model, "doubts": [{"clue": c["number"], "says": c["doubt"]} for c in d["clues"] if c["doubt"].strip()], "rules": [x["expr"] for x in theirs["rules"]]}
    try:
        ours, other = Puzzle(w).solve().worlds, Puzzle(theirs).solve(limit=20000).worlds
    except Exception as e:  # noqa: BLE001 - a translation that does not run tells us nothing about the set
        return {**out, "same": None, "problem": f"{type(e).__name__}: {e}"[:200]}
    a, c = {tuple(x.values()) for x in ours}, {tuple(x.values()) for x in other}
    out.update(same=a == c, ours=len(a), theirs=len(c))
    if a != c:
        odd = next(iter((c - a) or (a - c)))
        out["differs_at"] = dict(zip(w["vars"], odd, strict=True))
        out["allowed_by"] = "theirs" if c - a else "ours"
    return out


def read_set(item: Question, readers: list[Model], spend: Callable[[Any], None]) -> list[str]:
    """Blind readers answer the whole set. Returns any doubts they raised about the wording."""
    doubts = []
    votes: list[list[dict[str, Any]]] = [[] for _ in item["questions"]]
    for m in readers:
        try:
            r = m.ask(render("read_puzzle.md", set=set_text(item), questions=question_text(item), levels=prompt("levels.md")), READ_SET, "You solve CAT sets carefully.")
        except ModelError as e:
            item.setdefault("unread", []).append(f"{m.name}: {e}"[:200])
            continue
        spend(r)
        d = plain(r.data)
        if d["doubt"].strip():
            doubts.append(d["doubt"].strip())
        for x in d["answers"]:
            if 1 <= x["number"] <= len(votes):
                q = item["questions"][x["number"] - 1]
                got = x["answer"].strip()
                agrees = got[:1].upper() == q["key"] if q.get("key") else exact.same(exact.read_value(got), exact.read_value(str(q["answer"])))
                votes[x["number"] - 1].append({"model": r.model, "answer": got, "agrees": bool(agrees), "level": x["level"], "seconds": x["seconds"]})
    for q, v in zip(item["questions"], votes, strict=True):
        levels = [x["level"] for x in v]
        q["evidence"] = {"readers": v, "level": settle(levels)}
    return doubts


def write_puzzle(b: Brief, writer: Model, readers: list[Model], bank: Bank | None = None, cards: str = "", tries: int = 3, n: int = 4, letters: str = "ABCD") -> tuple[list[SetDraft], dict[str, float], str]:
    """The same loop for a logic set. The set goes out whole or not at all, because its questions share the clues."""
    o = Outcome(b)
    drafts: list[SetDraft] = []
    ask = render("write_puzzle.md", topic=b.topic, skill=b.skill, lod=b.lod, n=n, levels=prompt("levels.md"), cards=cards or "(nothing)")
    for k in range(tries):
        try:
            r = writer.ask(ask, PUZZLE, prompt("system_write.md"))
            o.spend(r)
            item = assemble_puzzle(b, r.data, letters)
        except (ModelError, KeyError, TypeError, IndexError, ValueError) as e:
            o.problem = f"{type(e).__name__}: {e}"[:300]
            continue
        extra: list[str] = []
        try:
            rows = check_puzzle(item, bank)
            found = Puzzle(item["world"]).solve()
            idle = [w["clue"] for w in worth(Puzzle(item["world"]), limit=400) if w["without"] == found.count]
            if idle:
                extra.append(f"- Taking away clue {', '.join(map(str, idle))} changes nothing. Cut it or make it bite.")
            item["arrangements"] = found.count
        except Exception as e:  # noqa: BLE001 - a set the solver cannot read goes straight back to the writer
            rows = [[Mark("key", "fail", f"The solver could not read the set: {type(e).__name__}: {e}", 1.0)] for _ in item["questions"]]
        if not any(m.status == "fail" for row in rows for m in row):
            doubts = read_set(item, readers, o.spend)
            item["translation"] = translate_again(item, readers[-1], o.spend)
            rows = check_puzzle(item, bank)
            t = item["translation"]
            if t.get("same") is False:
                names = item["world"]["labels"]
                case = ", ".join(f"{names.get(a, a)} = {c}" for a, c in t["differs_at"].items())
                extra.append(f"- A second translator read the clues differently. This arrangement is allowed by {'their reading but not yours' if t['allowed_by'] == 'theirs' else 'your expressions but not their reading'}: {case}. Their clues were: {t['rules']}. Tighten the wording or correct the expression.")
            extra += [f"- A blind reader was unsure: {x}" for x in doubts]
        verdicts = [verdict(row) for row in rows]
        drafts.append(SetDraft(item, rows, verdicts, r.key))
        split = (item.get("translation") or {}).get("same") is False
        if (all(v["verdict"] == "stands" for v in verdicts) and not split) or k == tries - 1:
            break
        notes = [f"Question {i}:\n{complaints(row)}" for i, row in enumerate(rows, 1) if any(m.status in ("fail", "query") for m in row)]
        draft = {"title": item["title"], "setup": item["setup"], **item["world"], "opening": item["solution"]["steps"], "questions": item["questions"]}
        ask = render("repair_puzzle.md", topic=b.topic, skill=b.skill, lod=b.lod, draft=json.dumps(draft, ensure_ascii=False), marks="\n".join([*extra, *notes]))
    return drafts, o.usage, o.problem


# ---------------------------------------------------------------- reading

TRIM = obj({"keep": {"type": "array", "items": INT}, "breaks": {"type": "array", "items": INT}})
OPTION = {"text": S, "stance": S, "lines": {"type": "array", "items": INT}, "why": S}
READING = obj(
    {
        "questions": arr({"kind": S, "stem": S, "lod": INT, "right": obj(OPTION), "right_again": S, "wrong": arr(OPTION), "idea": S, "steps": {"type": "array", "items": S}, "remember": S}),
        "cards": {"type": "array", "items": S},
    }
)
READ_RC = obj({"answers": arr({"number": INT, "answer": S, "rival": S, "rival_why": S, "level": INT, "seconds": INT})})
GUESS = obj({"answers": arr({"number": INT, "answer": S, "why": S})})
ORDER = obj({"answers": arr({"number": INT, "first": S, "second": S, "third": S})})
ONE = obj({"answer": S})


def split_sentences(text: str) -> list[str]:
    """Sentences of ordinary prose. Good enough for essays; the passage is read by a person before it is used."""
    parts = re.split(r"(?<=[.!?])(?<!\b[A-Z]\.)(?<!\b(?:Mr|Dr|St|vs)\.)(?<!\bMrs\.)[”’\"]?\s+(?=[“‘\"A-Z])", text)
    return [p.strip() for p in parts if p.strip()]


def trim(paragraphs: list[str], editor: Model, spend: Callable[[Any], None], low: int = 430, high: int = 560) -> tuple[list[str], list[int]]:
    """Shortens an essay by leaving sentences out. The editor picks numbers, so it cannot rewrite the author."""
    sents = [s for p in paragraphs for s in split_sentences(p)]
    listing = "\n".join(f"{n}. {s}" for n, s in enumerate(sents, 1))
    r = editor.ask(render("trim_passage.md", low=low, high=high, sentences=listing), TRIM, "You edit by cutting. You never rewrite.")
    spend(r)
    keep = [n for n in r.data["keep"] if 1 <= n <= len(sents)]
    starts = [keep.index(b) for b in r.data["breaks"] if b in keep]
    return [sents[n - 1] for n in keep], sorted({0, *starts})


def passage_text(item: Question, numbered: bool = False, without: set[int] = frozenset()) -> str:  # type: ignore[assignment]
    out: list[str] = []
    starts = set(item.get("paras") or [0])
    for i, s in enumerate(item["sentences"]):
        if i in starts and i:
            out.append("\n\n")
        out.append("[cut] " if i + 1 in without else (f"({i + 1}) " if numbered else "") + s + " ")
    return "".join(out).strip()


def tempting(d: dict[str, Any], guesser: Model, spend: Callable[[Any], None], rounds: int = 3) -> list[dict[str, Any]]:
    """Which wrong options to keep. A reader who never saw the passage ranks them all, and the three it likes best stay.

    The right option comes in two wordings. The one the guesser likes less is used.
    """
    qs = plain(d)["questions"]
    score = [{"right": [0, 0], "wrong": [0] * len(q["wrong"])} for q in qs]
    for k in range(rounds * 2):
        version = k % 2
        sheet, where = [], []
        for n, q in enumerate(qs, 1):
            rows = [("right", version, q["right_again"] if version and q.get("right_again") else q["right"]["text"])] + [("wrong", i, w["text"]) for i, w in enumerate(q["wrong"])]
            random.Random(f"{k}:{q['stem']}").shuffle(rows)
            where.append(rows)
            sheet.append("\n".join([f"Q{n}. {q['stem']}", *[f"   {'ABCDEFGHIJ'[i]}. {r[2]}" for i, r in enumerate(rows)]]))
        r = guesser.ask(render("closed_book_order.md", questions="\n\n".join(sheet)) + f"\n\n(Sheet {k + 1})", ORDER, "You are guessing from the wording alone.")
        spend(r)
        for x in r.data["answers"]:
            if not 1 <= x["number"] <= len(qs):
                continue
            for points, choice in zip((3, 2, 1), (x["first"], x["second"], x["third"]), strict=True):
                i = "ABCDEFGHIJ".find(choice.strip()[:1].upper() or "?")
                if 0 <= i < len(where[x["number"] - 1]):
                    side, j, _ = where[x["number"] - 1][i]
                    score[x["number"] - 1][side][j] += points
    out = []
    for q, s in zip(qs, score, strict=True):
        best = sorted(range(len(q["wrong"])), key=lambda i: (-s["wrong"][i], i))[:3]
        out.append({"right": 1 if q.get("right_again") and s["right"][1] < s["right"][0] else 0, "wrong": sorted(best), "score": s})
    return out


def assemble_reading(b: Brief, source: dict[str, Any], sents: list[str], paras: list[int], d: dict[str, Any], letters: str, kept: list[dict[str, Any]] | None = None) -> Question:
    d = plain(d)
    item: Question = {"id": b.id, "section": "VARC", "topic": b.topic, "lod": b.lod, "title": source["title"], "source": {k: source[k] for k in ("title", "author", "publication", "url", "licence")}, "sentences": sents, "paras": paras, "questions": [], "cards": d["cards"]}
    for n, x in enumerate(d["questions"], 1):
        qid = f"{b.id}-{n}"
        pick = kept[n - 1] if kept else {"right": 0, "wrong": [0, 1, 2]}
        opts = [dict(x["wrong"][i]) for i in pick["wrong"]]
        random.Random(zlib.crc32(qid.encode())).shuffle(opts)
        letter = letters[(n - 1) % len(letters)]
        opts.insert(LABELS.index(letter), {**x["right"], **({"text": x["right_again"]} if pick["right"] else {})})
        want = x["right"]["stance"] if x["kind"] == "except" else "supported"
        item["questions"].append(
            {"id": qid, "format": "mcq", "kind": x["kind"], "lod": max(1, min(3, x["lod"])), "stem": x["stem"].strip(), "options": opts, "key": letter, "want": want, "solution": {"idea": x["idea"], "steps": [{"say": _curly(s)} for s in x["steps"]], "remember": x["remember"]}}
        )
        for o in opts:
            o["why"] = _curly(o["why"])
    return item


def _curly(s: str) -> str:
    return re.sub(r'"([^"]+)"', r"“\1”", s)


def rc_question(q: Question, n: int) -> str:
    return "\n".join([f"Q{n}. {q['stem']}", *[f"   {LABELS[i]}. {o['text']}" for i, o in enumerate(q["options"])]])


def read_passage(item: Question, readers: list[Model], guesser: Model, spend: Callable[[Any], None], guesses: int = 5) -> None:
    """Three tests with the key hidden: read it, answer it without the passage, and answer it with the deciding lines cut out."""
    qs = item["questions"]
    sheet = "\n\n".join(rc_question(q, n) for n, q in enumerate(qs, 1))
    votes: list[list[dict[str, Any]]] = [[] for _ in qs]
    for m in readers:
        r = m.ask(render("read_reading.md", passage=passage_text(item), questions=sheet, levels=prompt("levels.md")), READ_RC, "You solve CAT reading passages carefully.")
        spend(r)
        for x in plain(r.data)["answers"]:
            if 1 <= x["number"] <= len(qs):
                got = x["answer"].strip()[:1].upper()
                row = {"model": r.model, "answer": got, "agrees": got == qs[x["number"] - 1]["key"], "level": x["level"], "seconds": x["seconds"]}
                if x["rival"].strip()[:1].upper() in LABELS and x["rival"].strip()[:1].upper() != got:
                    row["rival"], row["rival_why"] = x["rival"].strip()[:1].upper(), x["rival_why"]
                votes[x["number"] - 1].append(row)
    hits = [0] * len(qs)
    told: list[list[str]] = [[] for _ in qs]
    for k in range(guesses):
        r = guesser.ask(render("closed_book.md", questions=sheet) + f"\n\n(Sheet {k + 1})", GUESS, "You are guessing from the wording alone.")
        spend(r)
        for x in r.data["answers"]:
            if 1 <= x["number"] <= len(qs) and x["answer"].strip()[:1].upper() == qs[x["number"] - 1]["key"]:
                hits[x["number"] - 1] += 1
                told[x["number"] - 1].append(plain(x["why"]))
    other = [0] * len(qs)
    outsider = next((m for m in readers if m.name != guesser.name), None)
    for k in range(guesses if outsider else 0):  # a model that had no part in choosing the options
        r = outsider.ask(render("closed_book.md", questions=sheet) + f"\n\n(Sheet {k + 1})", GUESS, "You are guessing from the wording alone.")
        spend(r)
        for x in r.data["answers"]:
            if 1 <= x["number"] <= len(qs) and x["answer"].strip()[:1].upper() == qs[x["number"] - 1]["key"]:
                other[x["number"] - 1] += 1
                told[x["number"] - 1].insert(0, plain(x["why"]))
    for n, (q, v) in enumerate(zip(qs, votes, strict=True)):
        levels = [x["level"] for x in v]
        q["evidence"] = {"readers": v, "closed_book": {"model": guesser.name, "right": hits[n], "of": guesses}, **({"closed_book_other": {"model": outsider.name, "right": other[n], "of": guesses}} if outsider else {}), "level": settle(levels), "gave_away": told[n][:4]}
        if q["kind"] in ("main", "weaken"):
            continue  # the whole passage carries these, so cutting a few lines proves nothing
        lines = set(q["options"][LABELS.index(q["key"])]["lines"])
        if q["kind"] == "except":
            continue
        kept = 0
        for k in range(3):
            r = guesser.ask(render("cut_lines.md", passage=passage_text(item, without=lines), question=rc_question(q, n + 1)) + f"\n\n(Sheet {k + 1})", ONE, "You answer only from what is printed.")
            spend(r)
            kept += r.data["answer"].strip()[:1].upper() == q["key"]
        q["cut"] = {"lines": sorted(lines), "still_chosen": kept, "of": 3, "still_right": kept >= 2}


def leak(q: Question) -> float:
    """How often somebody without the passage picks the key. 0.25 is chance."""
    both = [(q.get("evidence") or {}).get(k) or {} for k in ("closed_book", "closed_book_other")]
    of = sum(x.get("of", 0) for x in both)
    return sum(x.get("right", 0) for x in both) / of if of else 1.0


def write_reading(b: Brief, source: dict[str, Any], writer: Model, readers: list[Model], guesser: Model, bank: Bank | None = None, cards: str = "", tries: int = 3, n: int = 4, letters: str = "ABCD", sents: list[str] | None = None, paras: list[int] | None = None) -> tuple[list[SetDraft], dict[str, float], str]:
    """Questions on a passage. Each place in the set keeps the best question it has had, and the finished set is read afresh.

    The guessing that chooses between drafts and the guessing that is reported are therefore different guesses.
    """
    o = Outcome(b)
    drafts: list[SetDraft] = []
    if not sents or paras is None:
        sents, paras = trim(source["paragraphs"], writer, o.spend)
    shell: Question = {"sentences": sents, "paras": paras}
    base = render("write_reading.md", n=n, passage=passage_text(shell, numbered=True), lod=b.lod, levels=prompt("levels.md"), cards=cards or "(nothing)")
    ask = base
    rank = {"stands": 2, "waits": 1, "struck": 0}
    best: dict[int, tuple[tuple[Any, ...], Question]] = {}
    item: Question = {}
    for k in range(tries):
        try:
            r = writer.ask(ask, READING, prompt("system_write.md"))
            o.spend(r)
            kept = tempting(r.data, guesser, o.spend)
            item = assemble_reading(b, source, sents, paras, r.data, letters, kept)
        except (ModelError, KeyError, TypeError, IndexError, ValueError) as e:
            o.problem = f"{type(e).__name__}: {e}"[:300]
            continue
        for q, pick in zip(item["questions"], kept, strict=True):
            q["from"] = {"tape": r.key, "right": pick["right"], "wrong": pick["wrong"]}
        rows = check_reading(item, bank)
        if not any(m.status == "fail" for row in rows for m in row):
            read_passage(item, readers, guesser, o.spend)
            rows = check_reading(item, bank)
        verdicts = [verdict(row) for row in rows]
        drafts.append(SetDraft(item, rows, verdicts, r.key))
        notes = []
        for i, (q, row, v) in enumerate(zip(item["questions"], rows, verdicts, strict=True)):
            score = (rank[v["verdict"]], -leak(q), -v["risk"])
            if i not in best or score > best[i][0]:
                best[i] = (score, q)
            if best[i][0][0] == 2 and leak(best[i][1]) < 0.7:
                continue
            rivals = [f"- A blind reader would also defend {x['rival']}: {x['rival_why']}" for x in q.get("evidence", {}).get("readers", []) if x.get("rival")]
            told = [x for x in (q.get("evidence") or {}).get("gave_away") or [] if x]
            guessed = [f"- People who never saw the passage picked your key {leak(q):.0%} of the time. What gave it away, in their words: " + " / ".join(told[:3])] if leak(q) >= 0.7 else []
            notes.append("\n".join([f"Question {i + 1} ({q['kind']}):", complaints(row), *rivals, *guessed]))
        if not notes or k == tries - 1:
            break
        sent = json.dumps([{"stem": q["stem"], "key": q["key"], "options": [x["text"] for x in q["options"]]} for q in item["questions"]], ensure_ascii=False)
        ask = base + f"\n\nYOU HAVE TRIED BEFORE. THIS IS WHAT WAS PRINTED\n{sent}\n\nWHAT CAME BACK\n" + "\n".join(notes) + "\n\nSend all the questions again in the same order and of the same kinds. Those not listed above can stay as they are. For the listed ones, write a new question on a different part of the passage. Start from what a stranger would assume and make that a wrong option."
    if best:
        final: Question = {**item, "cards": [], "questions": [copy.deepcopy(best[i][1]) for i in sorted(best)]}
        read_passage(final, readers, guesser, o.spend)
        rows = check_reading(final, bank)
        drafts.append(SetDraft(final, rows, [verdict(row) for row in rows]))
    return drafts, o.usage, o.problem


# ---------------------------------------------------------------- verbal ability

VERBAL = obj(
    {
        "jumble": obj({"sentences": {"type": "array", "items": S}, "links": {"type": "array", "items": S}, "lod": INT}),
        "odd": obj({"sentences": {"type": "array", "items": S}, "odd": S, "why": S, "lod": INT}),
        "summary": obj({"paragraph": S, "right": S, "wrong": arr({"text": S, "why": S}), "lod": INT}),
    }
)
READ_VERBAL = obj({"answer": S, "rival": S, "rival_why": S, "level": INT, "seconds": INT})
VERBAL_STEMS = {
    "jumble": "The four sentences below, when properly ordered, make a coherent paragraph. Type the four numbers in the right order.",
    "odd": "Four of the five sentences below can be put together to make a coherent paragraph. Type the number of the sentence that does not belong.",
    "summary": "Choose the sentence that best captures the essence of the passage.",
}


def assemble_verbal(prefix: str, source: dict[str, Any], d: dict[str, Any], letter: str) -> list[Question]:
    d = plain(d)
    src = {k: source[k] for k in ("title", "author", "publication", "url", "licence")}
    out: list[Question] = []
    j = d["jumble"]
    order = list(range(len(j["sentences"])))
    rng = random.Random(zlib.crc32(f"{prefix}-j".encode()))
    while order == sorted(order):
        rng.shuffle(order)
    out.append({"id": f"{prefix}-1", "section": "VARC", "topic": "para-jumbles", "kind": "jumble", "format": "tita", "lod": j["lod"], "stem": VERBAL_STEMS["jumble"], "sentences": [j["sentences"][i] for i in order], "answer": "".join(str(order.index(i) + 1) for i in range(len(order))), "source": src, "solution": {"idea": "Find the sentence that needs nothing before it. Then follow the words that point backwards.", "steps": [{"say": _curly(x)} for x in j["links"]], "remember": "A pronoun, “this” or “such” never comes before the thing it points at."}})
    o = d["odd"]
    five = [*o["sentences"], o["odd"]]
    order = list(range(5))
    random.Random(zlib.crc32(f"{prefix}-o".encode())).shuffle(order)
    out.append({"id": f"{prefix}-2", "section": "VARC", "topic": "odd-one-out", "kind": "odd", "format": "tita", "lod": o["lod"], "stem": VERBAL_STEMS["odd"], "sentences": [five[i] for i in order], "answer": str(order.index(4) + 1), "source": src, "solution": {"idea": "Work out the job four of the sentences do together. The fifth has the same subject and a different job.", "steps": [{"say": _curly(o["why"])}], "remember": "Shared words do not make a paragraph. A shared point does."}})
    s = d["summary"]
    opts = [{"text": w["text"], "why": _curly(w["why"])} for w in s["wrong"][:3]]
    random.Random(zlib.crc32(f"{prefix}-s".encode())).shuffle(opts)
    opts.insert(LABELS.index(letter), {"text": s["right"], "why": "Keeps the claim, the reason for it and the turn, and adds nothing."})
    out.append({"id": f"{prefix}-3", "section": "VARC", "topic": "para-summary", "kind": "summary", "format": "mcq", "lod": s["lod"], "stem": VERBAL_STEMS["summary"], "paragraph": s["paragraph"], "options": opts, "key": letter, "source": src, "solution": {"idea": "Put the paragraph into one sentence of your own before you look at the options.", "steps": [], "remember": "A summary that adds a reason the author never gave is wrong, even if the reason is true."}})
    for q in out:
        q["lod"] = max(1, min(3, q["lod"]))
    return out


def verbal_text(q: Question) -> str:
    if q["kind"] == "summary":
        return f"{q['stem']}\n\n{q['paragraph']}\n\n" + "\n".join(f"{LABELS[i]}. {o['text']}" for i, o in enumerate(q["options"]))
    return f"{q['stem']}\n\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(q["sentences"], 1))


def read_verbal(q: Question, readers: list[Model], spend: Callable[[Any], None]) -> None:
    rows = []
    for n, m in enumerate(readers):
        note = f"\n\nGive the answer as {'a letter' if q.get('key') else 'digits only'}. Most questions have one defensible answer, so \"rival\" is usually empty. Fill it only if you would give full marks to a student who answered that, and say why in \"rival_why\". Give the question a level, 1, 2 or 3:\n{prompt('levels.md')}\n(Sheet {n + 1})"
        r = m.ask(verbal_text(q) + note, READ_VERBAL, "You are sitting the CAT. Answer from what is printed.")
        spend(r)
        d = plain(r.data)
        got = re.sub(r"[^A-D0-9]", "", d["answer"].upper())[: 1 if q.get("key") else 5]
        want = str(q.get("key") or q["answer"])
        row = {"model": r.model, "answer": got, "agrees": got == want, "level": d["level"], "seconds": d["seconds"]}
        rival = re.sub(r"[^A-D0-9]", "", d["rival"].upper())
        if rival and rival != got:
            row["rival"], row["rival_why"] = rival, d["rival_why"]
        rows.append(row)
    levels = [r["level"] for r in rows]
    q["evidence"] = {"readers": rows, "level": settle(levels)}


def write_verbal(prefix: str, source: dict[str, Any], writer: Model, readers: list[Model], letter: str, tries: int = 3) -> tuple[list[Draft], list[Draft], dict[str, float]]:
    """A jumble, an odd sentence and a summary from one extract. Each kind keeps its best attempt; the rest are returned as struck."""
    o = Outcome(Brief(prefix, "verbal", source["title"], 2))
    text = "\n\n".join(source["paragraphs"])
    base = ask = render("write_verbal.md", extract=text)
    best: dict[str, Draft] = {}
    struck: list[Draft] = []
    rank = {"stands": 2, "waits": 1, "struck": 0}
    for k in range(tries):
        r = writer.ask(ask, VERBAL, prompt("system_write.md"))
        o.spend(r)
        notes = []
        for q in assemble_verbal(prefix, source, r.data, letter):
            kind = q["kind"]
            if kind in best and best[kind].verdict["verdict"] == "stands":
                continue
            read_verbal(q, readers, o.spend)
            marks = check_verbal(q, text)
            d = Draft(q, marks, verdict(marks), r.key)
            old = best.get(kind)
            if old is None or (rank[d.verdict["verdict"]], -d.verdict["risk"]) > (rank[old.verdict["verdict"]], -old.verdict["risk"]):
                best[kind] = d
                struck += [old] if old else []
            else:
                struck.append(d)
            if d.verdict["verdict"] != "stands":
                got = ", ".join(x["answer"] for x in q["evidence"]["readers"])
                rivals = " ".join(x["rival_why"] for x in q["evidence"]["readers"] if x.get("rival_why"))
                notes.append(f'"{kind}", printed as:\n{verbal_text(q)}\nYour key was {q.get("key") or q["answer"]}. Three blind readers answered {got}. {rivals}\n{complaints(marks)}')
        if not notes or k == tries - 1:
            break
        ask = base + "\n\nYOU HAVE TRIED BEFORE, AND THESE CAME BACK\n" + "\n\n".join(notes) + "\n\nSend all three again. Leave the ones not listed here as they were. For a listed one, take different material from the extract and make every link forced: a name before the word that points back to it, a claim before its example, a cause before its result. If a sentence could open the paragraph as well as another, the jumble is not ready."
    return [best[k] for k in ("jumble", "odd", "summary")], struck, o.usage
