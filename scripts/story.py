"""The sentences that carry figures, in one place, so the website and the documents cannot disagree."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "evals" / "results"
FAMILY = {"gemma4:e4b": "Gemma 4 E4B", "qwen3.5:9b": "Qwen 3.5 9B", "qwen3.5:2b": "Qwen 3.5 2B", "gpt-oss:20b": "GPT-OSS 20B"}
SMALL = ("none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


def read(name: str) -> Any:
    p = RESULTS / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def pct(x: float | None) -> str:
    return "n/a" if x is None else f"{round(x * 100)}%"


def words(n: int) -> str:
    return SMALL[n] if 0 <= n < len(SMALL) else str(n)


def tally(v: dict[str, int]) -> str:
    """How the bank divides, as a sentence that stays right when the numbers move."""
    stands, waits, struck = v.get("stands", 0), v.get("waits", 0), v.get("struck", 0)
    out = f"{stands} stand and {waits} wait for a person" if not struck else f"{stands} stand, {waits} wait for a person and {words(struck)} {'was' if struck == 1 else 'were'} struck and kept as a warning"
    return out + "."


def level(s: dict[str, Any]) -> dict[str, Any]:
    v = s["level"]
    out = {
        "lead": f"The writer was asked for a level. Two readers who were not told it gave one of their own. They agree on {v['same']['k']} of {v['n']} questions, and when they differ the readers usually say easier.",
        "table": v["table"], "lower": v["lower_n"], "higher": v["higher_n"],
        "notes": ["Strong models find everything easy, so their ratings run low. They can flag a question, but I would not let them set a level on their own."],
    }
    sh = v["solved_by_asked"]
    get = lambda k: (sh.get(str(k)) or sh.get(k) or {}).get("share")  # noqa: E731
    if v.get("panel_n"):
        out["notes"].append(f"Small models are more useful here, because they fail. On questions asked for at level 1, 2 and 3, two small open models were right {pct(get(1))}, {pct(get(2))} and {pct(get(3))} of the time.")
        if moved := read("levels-moved.json"):
            out["notes"].append(f"So a level moves only when both agree, the readers and the small models, and then by one step. That brought {words(len(moved))} questions down and took none up." if all(m["final"] < m["asked"] for m in moved) else f"So a level moves only when both agree, the readers and the small models, and then by one step. {words(len(moved)).capitalize()} questions moved.")
    out["notes"].append("Students settle it. About 200 attempts on a question say more about its level than any model on this page, so the stored level is a starting value that real attempts should replace.")
    return out


def times() -> list[float]:
    return sorted(r["s"] for r in read("check-times.json") or [{"s": 0.0}])


def speed() -> str:
    mid = times()[len(times()) // 2]
    return "under a tenth of a second" if mid < 0.1 else f"under {mid + 0.05:.1f} seconds"


def slowest() -> float:
    return times()[-1]


def cost(s: dict[str, Any], fresh: dict[str, Any]) -> dict[str, Any]:
    c = s["cost"]
    return {
        "lines": [
            f"A Quant question costs about ₹{c['qa_rupees']:.0f} in model calls: a draft, sometimes a repair, two blind readings, a second proof and a coach. {c['first_try']['k']} of {c['first_try']['n']} were accepted on the first draft, and the whole trip takes about {c['qa_median_s']} seconds.",
            f"A question in a logic set comes to about ₹{c['set_rupees']:.0f}. A reading question costs about ₹{c['reading_rupees']:.0f}, because each passage went through several rounds of being guessed at and written again.",
            f"The checks written in code cost nothing. Half the questions take {speed()} and the slowest takes {slowest():.0f} seconds. They run first, so a broken draft never reaches a paid reader.",
            f"New numbers for an old question are free. {fresh['k']} of the {fresh['n']} Quant questions can be given new numbers, proved again and marked again today, with no model in the room.",
        ]
    }


def accuracy(s: dict[str, Any]) -> dict[str, Any]:
    a, two = s.get("accuracy") or {}, s["second_proof"]
    inside = f"For each Quant question another model wrote its own program, from the printed words alone. {two['k']} of {two['n']} reached the key and nothing else."
    if two["k"] < two["n"]:
        inside += " " + (read("notes.json") or {}).get("second_proof", "")
    third = s.get("outside_proof")
    outside = "The authors of both programs belong to one family of models, though, and a family can share a blind spot. So open-weights models from other labs sat the whole paper on free GitHub machines. They saw the question and the options and nothing else. Nothing they said changed a question or a key. How often the small ones failed was used once, to settle the levels."
    if third:
        outside = outside.replace(" So open-weights models from other labs sat the whole paper", " " + third_proof(third) + "\n\nThen open-weights models from other labs sat the whole paper")
    return {"models": a.get("models") or [], "note": missed(a.get("models") or []), "inside": inside, "outside": outside}


def third_proof(v: dict[str, Any]) -> str:
    """How many keys the program from another lab reached, and what happened with the others."""
    name, idle, other = FAMILY[v["model"]], v["n"] - v["ran"], v["other"]
    out = f"So {name}, from another lab, wrote a third program for every Quant question, again from the printed words alone. {v['k']} of {v['n']} reached the key and nothing else."
    among, empty = sum(bool(r.get("agrees")) for r in other), sum(not r["count"] for r in other)
    wrong = len(other) - among - empty
    bits = [f"{words(n)} {what}" for n, what in ((among, "reached it among other answers"), (empty, "found nothing"), (wrong, "found something else"), (idle, "would not run")) if n]
    bits = [", ".join(bits[:-1]) + " and " + bits[-1]] if len(bits) > 1 else bits
    note = ((read("notes.json") or {}).get("outside_proof") or "").strip()
    return out + (f" {bits[0][0].upper()}{bits[0][1:]}." if bits else "") + (f"\n\n{note}" if note else "")


WAYS = {"words": "Words (BM25)", "meaning": "Meaning (bge-small)", "both": "Both, joined by rank"}


def search() -> dict[str, Any]:
    """How well the shelf hands over the right card: the cards as first written, what was wrong with them, and what mending them did."""
    r = read("retrieval.json")
    first, fresh = r["sets"]["first"], r["sets"]["fresh"]
    cell = lambda s: {"at1": s["all"]["at1"], "at5": s["all"]["at5"], "mrr": s["all"]["mrr"]}  # noqa: E731
    rows = [{"name": name, "named": text == "named", "best": (text, how) == ("named", "meaning"), "sets": [cell(x[text][how]) for x in (first, fresh)]} for text in ("plain", "named") for how, name in WAYS.items()]
    was, now = fresh["plain"]["meaning"]["all"], fresh["named"]["meaning"]["all"]
    notes = [
        f"Many misses in the first round had the same cause. A student types *factors* and the card says divisors. A student types *evenly spaced* and the card says arithmetic progression. So every card now carries its other names, {r['names']} in all, written by a model that had seen the cards and none of the searches.",
        f"I had read those misses by the time I mended the cards, so the first set can no longer judge the cure. {FAMILY[fresh['by']]}, from another lab, wrote {fresh['n']} fresh searches afterwards. On those, the right card is in the top five {pct(now['at5']['share'])} of the time, up from {pct(was['at5']['share'])}, and in first place {pct(now['at1']['share'])}, up from {pct(was['at1']['share'])}.",
        "I expected the joined search to win, because it usually does. At first it lost, and with the other names on the cards it only draws level. So the desk uses plain embeddings when the vectors are at hand, and words when they are not, as in your browser.",
    ]
    return {"cards": r["cards"], "n": first["n"] + fresh["n"], "lead": f"The shelf holds {r['cards']} reference cards. Each was searched for twice, once with a student's doubt and once with an exam question, by a model told not to borrow the card's words.", "heads": ["The first set", "A fresh set"], "rows": rows, "notes": [*notes, bigger(r)], "at5": now["at5"], "was5": was["at5"], "at1": now["at1"], "was1": was["at1"]}


def bigger(r: dict[str, Any]) -> str:
    """What the larger models added."""
    desk = r["sets"]["fresh"]["named"]["meaning"]["all"]
    row = {x["name"]: x for x in r["contenders"]}
    large = sorted(row[k]["fresh"]["all"]["at5"]["share"] for k in ("bge-base", "bge-large", "nomic"))
    again = row["minilm"]
    return f"Bigger models bring little. On the fresh searches three larger embedders put the right card in the top five {pct(large[0])} to {pct(large[-1])} of the time, against {pct(desk['at5']['share'])}. A second model that reads the ten best cards again puts the right one first {pct(again['fresh']['all']['at1']['share'])} of the time, against {pct(desk['at1']['share'])}, and takes {again['ms'] / row['bge-small']['ms']:.0f} times as long. The writer is shown four cards, so I left them all out."


def missed(models: list[dict[str, Any]]) -> str:
    """What became of the questions the open models got wrong. Each one has to be on the worked-again list, or the sentence says so."""
    if not models:
        return ""
    again = set((read("notes.json") or {}).get("accuracy", {}).get("held", []))
    wrong = {i for m in models for i in m["wrong"]}
    never = [m for m in models if not m["wrong"]]
    out = "".join(f"{m['name'].split(',')[0]} never finished on a wrong answer. It thinks at length, though, and {m['unfinished']} of its {m['asked']} answers ran out of room or time before the end. " for m in never if m["unfinished"])
    out += f"Between them the models got {len(wrong)} questions wrong. Each of those was worked out again from the printed words, the numbers with new code and the passages with a slow second reading. The key held every time." if wrong <= again else f"Between them the models got {len(wrong)} questions wrong. {len(wrong & again)} of those have been worked out again and the key held. {len(wrong - again)} are still to do."
    return out


def explanations() -> dict[str, Any] | None:
    """The Quant solutions before and after a coach sent them back, and what a judge with no part in it made of the change."""
    coach, pair, scale = read("coach.json"), read("pairs.json"), read("explanations.json")
    if not coach or not pair or not scale:
        return None
    count = lambda k: [sum(r[k] == s for r in coach) for s in range(5)]  # noqa: E731
    false = sum(r["before"] == 0 for r in coach)
    return {
        "n": len(coach), "before": count("before"), "after": count("after"), "rewritten": pair["questions"],
        "lead": f"A model in the role of a coach scored all {len(coach)} Quant solutions from 0 to 4. A 4 says what to notice first and why, and leaves one idea that works on the next question. Anything below 4 went back to the writer with the coach's note.",
        "proof": f"The coach had a hand in the rewriting, so its scores are not proof. Another model, which had no part in it, then read old and new side by side, each pair both ways round. It preferred the new one in {pair['new']} of {pair['readings']} readings. On {pair['clearly_new']} of the {pair['questions']} rewritten solutions it chose the new one whichever came first, and on {words(pair['clearly_old'])} did it choose the old one both times.",
        "scale": f"To see if the coach's scores mean anything, it also scored thinned copies of {scale['n']} solutions, with the same lines of maths and the teaching taken out. It put the full version higher in {scale['told_apart']['k']} of {scale['told_apart']['n']}.",
        "caught": f"It also found {words(false)} false statements that the code had passed: a line that holds only at the answer, and a sentence of explanation that was wrong. Code works out each printed line at the numbers of the question and does not read the prose around it. Both were written again." if false else "",
    }  # fmt: skip


def alone() -> dict[str, Any] | None:
    """The same spoiled questions, judged by a model that is simply asked if they are fit to go out."""
    base, rows = read("baseline.json"), read("faults-rows.json") or []
    if not base or "loosened" not in base["by"]:
        return None
    ours = {(r["fault"], r["id"]): r["caught"] for r in rows}
    bad = [r for r in base["rows"] if r["fault"] != "clean"]
    part = lambda want: [r for r in bad if (r["fault"] == "loosened") == want]  # noqa: E731
    tally = lambda rs: {"model": sum(not r["fit"] for r in rs), "checks": sum(bool(ours.get((r["fault"], r["id"]))) for r in rs), "n": len(rs)}  # noqa: E731
    return {
        "rows": [{"name": "Wrong key, no right option, two right options, a changed number, a false line", **tally(part(False))}, {"name": "A condition taken out", **tally(part(True))}],
        "good": {"model": base["cleanAlone"]["k"], "checks": base["cleanStet"]["k"], "n": base["clean"]["n"]},
        "lead": "The cheap alternative is to show a model the question, the key and the working, and ask if it is fit to go out. I expected that to miss a lot. It did not.",
        "note": "So skill is not the reason to use code. The reasons are duller. Code costs nothing, says the same thing every time, and leaves a proof that a teacher can run. The model also had the easier seat here, with one fault at a time in questions it can solve. Where the two part ways is the missing condition, and there a second program written from the print does better than an opinion.",
    }  # fmt: skip


NAMES = {"claude-haiku-5-5": "Haiku 5.5", "claude-sonnet-5-5": "Sonnet 5.5", "claude-opus-5-5": "Opus 5.5"}


def guessing(s: dict[str, Any]) -> dict[str, Any]:
    """The reading questions without their passage: each batch, and who was doing the guessing."""
    b, now = read("before.json") or {}, s["closed_book"]
    first, second, third = b["closed_book"], b["second_batch"], b["third_batch"]
    score = {now["model"]: now, **({now["other"]["model"]: now["other"]} if now.get("other") else {})}
    pair = lambda a, b_: [{"who": a[0], "k": a[1]["right"], "n": a[1]["of"]}, {"who": b_[0], "k": b_[1]["right"], "n": b_[1]["of"]}]  # noqa: E731
    batches = [
        {"name": "First batch, written with no thought of guessing", "rows": [{"who": "Haiku 5.5", "k": first["right"], "n": first["of"]}]},
        {"name": "Second batch, wrong options chosen to fool Haiku", "rows": pair(("Haiku 5.5", second), ("Sonnet 5.5, not consulted", second["other"]))},
        {"name": "Third batch, wrong options chosen to fool Sonnet", "rows": pair(("Sonnet 5.5", third), ("Haiku 5.5, not consulted", third["other"]))},
        {"name": "In the bank now: the better question of the two, guessed again", "rows": [{"who": NAMES.get(m, m), "k": v["right"], "n": v["of"]} for m, v in sorted(score.items())]},
    ]
    for m, v in (read("second-family.json") or {}).items():
        if (v.get("guess_first") or {}).get("of"):
            batches[0]["rows"].append({"who": f"{FAMILY.get(m, m)}, another lab", "k": v["guess_first"]["right"], "n": v["guess_first"]["of"]})
        if v["guess"]["of"]:
            batches[3]["rows"].append({"who": f"{FAMILY.get(m, m)}, another lab", "k": v["guess"]["right"], "n": v["guess"]["of"]})
    return {"batches": batches, "note": (read("notes.json") or {}).get("guessing", "")}


def missing() -> dict[str, Any] | None:
    """Who noticed the cut phrase: the blind reader, the second program, or a model from another lab."""
    rows = [r for r in read("faults-rows.json") or [] if r["fault"] == "loosened"]
    if not rows or "by_second_proof" not in rows[0]:
        return None
    n = len(rows)
    out = [{"name": "One small model reads it blind", "k": sum(r["by_reader"] for r in rows), "n": n}, {"name": "Another model writes a program from the print alone", "k": sum(r["by_second_proof"] for r in rows), "n": n}, {"name": "Either of them", "k": sum(r["caught"] for r in rows), "n": n}]
    other = read("second-family.json") or {}
    for m, v in other.items():
        out.append({"name": f"{FAMILY.get(m, m)}, asked if anything is missing", "k": v["caught"]["k"], "n": v["caught"]["n"], "wolf": v["cried_wolf"]})
    return {"rows": out, "note": (read("notes.json") or {}).get("missing", "")}


def audit() -> dict[str, Any] | None:
    """The public bank: what was flagged, with the question as it is printed there."""
    a = (read("notes.json") or {}).get("audit")
    if not a:
        return None
    items = {x["id"]: x for x in read("aqua-sample.json") or []}
    shown = [{**x, "question": items[x["id"]]["question"], "options": [o.replace(")", "  ", 1) for o in items[x["id"]]["options"]], "key": items[x["id"]]["key"]} for x in a["examples"]]
    head = "| Question | What it asks | Printed key | What is wrong |\n|---|---|---|---|\n"
    text = f"{a['lead']}\n\n{head}" + "\n".join(f"| {f[0].rsplit('-', 1)[1]} | {f[1]} | {f[2]} | {f[3]} |" for f in a["faults"]) + f"\n\n{a['note']}"
    return {"lead": a["lead"], "examples": shown, "note": a["note"], "text": text, "count": len(a["faults"]), "drawn": len(items)}
