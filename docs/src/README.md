# Stet

AI writes CAT questions in blue. Stet marks them in red.

**[Open the live site](https://dhruvg0ya1.github.io/stet/)** · [Watch the demo](https://dhruvg0ya1.github.io/stet/demo.mp4) · [Read the write-up (PDF)](docs/Stet.pdf) · [See the results](https://dhruvg0ya1.github.io/stet/results/)

[![A good question is spoiled in three ways, and the checks mark it in red each time](docs/img/demo.gif)](https://dhruvg0ya1.github.io/stet/)

*Stet* is what a proofreader writes next to a line that was questioned and survived. It means "let it stand".

A language model can draft a CAT question in half a minute. The trouble is the odd one with a wrong key, a second right option or a missing condition, because a student pays for that one. Stet drafts questions for Quant, logic sets and reading, then tries hard to break each one before anybody sees it. What it cannot prove, it strikes or sends to a teacher.

I built this as the screening assignment for AI Engineer, Retrieval and Evaluation, at AthenaPrep. The whole thing runs without a key, because every model answer is on tape.

## What is in the bank

{{q.total}} questions: {{q.qa}} Quant, {{q.dilr}} on {{q.sets}} logic sets, {{q.varc}} verbal and reading. {{tally}} Each one carries its options, key, working, proof, eight marks, the model that wrote it and what it cost.

## How it does

| What was measured | Result |
|---|---|
| Faults planted in good questions and stopped | {{f.k}} of {{f.n}} ({{f.pct}}, range {{f.lo}} to {{f.hi}}) |
| Faulty questions found in {{audit.drawn}} from a public test set | {{audit.count}}, and all {{audit.count}} are faulty |
| Weakest spot: a condition was taken out | {{f.loosened.k}} of {{f.loosened.n}} noticed |
| A second program, written by another model from the printed words alone, reaches the same key | {{two.k}} of {{two.n}} |{{third.row}}
{{acc.rows}}
| Copies with a new story and new numbers, caught by embeddings alone | {{c.emb}} of {{c.n}} |
| The same copies, caught by feeding both questions the same numbers | {{c.beh}} of {{c.n}} |
| Right reference card in the top five, on searches written after the last change | {{s.at5}} |
| Level asked for and level rated agree | {{l.k}} of {{l.n}} |
| Model cost of one finished Quant question | about ₹{{cost.qa}} |

The level row is the one I trust least. Models find nearly everything easy, and only real attempts will settle it. [docs/ERRORS.md](docs/ERRORS.md) goes through what went wrong and what I would change.

## Try it

On the site you can [watch a question being written](https://dhruvg0ya1.github.io/stet/how/#watch), spoil one and see it get caught, take a clue out of a logic set, sit a six-question paper that tells you which mistakes you made, or run the Python checks in your own browser. On your machine:

```bash
git clone https://github.com/dhruvg0ya1/stet && cd stet
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"

pytest                                   # {{tests}} tests, about a minute
stet mark bank/qa.json --id qa-11        # mark one question again, offline
stet fresh bank/qa.json --id qa-11       # the same question with new numbers, proved again
python scripts/replay.py                 # build every question again from the taped replies
```

To write new questions you need a model. Any of these will do:

```bash
export ANTHROPIC_API_KEY=...             # or OPENAI_API_KEY, GOOGLE_API_KEY
stet write --topic percentages --level 3 --skill "a hidden whole-number condition" --model anthropic:claude-sonnet-5-5
stet write --topic geometry --level 2 --model ollama:qwen3.5:9b    # local, free
```

To look for faulty questions in a bank you already have, give it a CSV with the columns `question`, `A`, `B`, `C`, `D` and `key`, and two models:

```bash
stet audit old-bank.csv --model anthropic:claude-sonnet-5-5 --model gemini:gemini-3.5-flash
```

## One question, in and out

In goes a brief:

```json
{{sample.in}}
```

Out comes a question whose numbers are stored by name, so the stem, the proof and the working cannot disagree:

```json
{{sample.out}}
```

And its marks:

```text
{{sample.marks}}
```

The full shape is in [schema/question.schema.json](schema/question.schema.json). `stet export` writes the bank as CSV or as plain JSON Lines.

## The eight marks

| Mark | What it asks | Who answers |
|---|---|---|
| Answer key | Does the key survive a calculation that never saw it? | A proof in a sandbox, or the logic solver, or numbered lines of the passage |
| Second reader | Does someone who sees only the question get the same answer? | Two models, blind |
| One answer | Is there exactly one right answer? | The same search, and a second program that another model writes from the printed words alone |
| Wording | Could a careful student read it another way? | Pattern checks and the blind readers |
| Wrong options | Does each come from a mistake a student would make? | The mistake is stored as a calculation and run |
| Working | Does every line of the solution hold? | Each printed equation is evaluated as printed; each deduction is tried against only the clues it quotes |
| Repeats | Have we asked this before in other clothes? | Shared phrases, embeddings, and identical behaviour |
| Level | Is it as hard as it says? | The blind readers, who are not told, and how often small open models get it right |

One failure strikes the question. Doubts add up to a risk, and above 0.30 the question waits for a person.

## If you are marking this

| The brief asked for | It is here |
|---|---|
| A working prototype | [The site](https://dhruvg0ya1.github.io/stet/), and `stet write` on your machine |
| A short demonstration | [A screen recording](https://dhruvg0ya1.github.io/stet/demo.mp4), about two minutes |
| 20 or more questions with solutions | [All {{q.total}} on paper (PDF)](docs/Stet-questions.pdf), as a [spreadsheet](https://dhruvg0ya1.github.io/stet/stet-bank.csv), or as data in [bank/](bank) |
| A structured output format | [schema/question.schema.json](schema/question.schema.json) |
| Validation and retrieval architecture | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| An evaluation rubric and test results | [docs/RUBRIC.md](docs/RUBRIC.md), and the raw files in [evals/results/](evals/results) |
| A human review mechanism | [docs/REVIEW.md](docs/REVIEW.md), and the [sign-off desk](https://dhruvg0ya1.github.io/stet/desk/) |
| Error analysis and what to improve | [docs/ERRORS.md](docs/ERRORS.md) |
| Assumptions, limits and dependencies | [docs/LIMITS.md](docs/LIMITS.md) |
| Everything in one document | [docs/Stet.pdf](docs/Stet.pdf) |

## Where things are

```text
src/stet/        the engine. The checks use only the standard library
  exact.py       fractions, roots and logs, never floats
  sandbox.py     runs a model's proof safely
  puzzle.py      lists every arrangement of a logic set
  texmath.py     evaluates a printed line of working
  clones.py      finds repeats
  shelf.py       reference cards and the search over them
  checks.py      the eight marks and the verdict
  desk.py        write, check, send back, decide
  audit.py       looks for faults in a bank somebody else wrote
shelf/           {{cards}} reference cards, {{cards.tested}} of them tested on random numbers
bank/            the questions, the struck drafts and their marks
runs/            the tapes: every prompt's answer
scripts/         builds the bank, replays it from the tapes, prints the documents
evals/           planted faults, search, the open panel, and their results
site/            the website (Next.js, TypeScript, Tailwind)
docs/            architecture, decisions, rubric, review plan, errors
```

## Where I would take it at AthenaPrep

1. **Go through the bank you already have.** `stet audit` takes a spreadsheet. On a public test set it found {{audit.count}} faulty questions in {{audit.drawn}}, at about ₹{{audit.rupees}} a question. A bank of 22,000 would cost about ₹{{audit.bank}} to go through once.
2. **Tell students which mistake they made.** Each wrong option is stored with the mistake that produces it, so a wrong answer is already a diagnosis. The [short paper](https://dhruvg0ya1.github.io/stet/mock/) on the site shows how that feels.
3. **Give a missed question back with new numbers.** {{fresh.k}} of the {{fresh.n}} Quant questions can be reissued, proved again and marked again, with no model and no cost.

## What to know before you trust it

- No teacher has signed any of these questions yet. The [sign-off desk](https://dhruvg0ya1.github.io/stet/desk/) is built for that.
- The writer, the two blind readers and the second proof come from one model family. The third proof and the open-weights exam do not, which is why they are there.
- Planted faults are ones I thought of. A kind of mistake nobody has planted may still get through.
- Reading questions can often be guessed without the passage. I tried to fix it and mostly did not. The closed-book test measures it and holds the worst ones back.
- The sandbox is meant for code from a model that makes mistakes. I would put a real container around it before running code from strangers.

More in [docs/LIMITS.md](docs/LIMITS.md).

## Data and licences

Code is MIT. The questions and the reference cards are CC BY 4.0. The reading passages belong to their authors and come from [The Public Domain Review](https://publicdomainreview.org) under CC BY-SA 4.0, cut for length and never rewritten; each one is credited where it appears. {{audit.licence}}

Made by Dhruv Goyal. [GitHub](https://github.com/dhruvg0ya1) · [LinkedIn](https://linkedin.com/in/dhruvg0yal) · dhruvg096@gmail.com
