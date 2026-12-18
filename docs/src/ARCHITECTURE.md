# Architecture and decisions

## The path of one question

![A brief goes to the writer with cards from the shelf, then to code, then to blind readers. It stands, waits for a teacher, or is struck. Failed drafts go back with their marks.](img/path.png)

1. **Brief.** A topic, what the question should test, a level, and whether the answer is picked or typed.
2. **Shelf.** The search finds four reference cards for the brief. The writer also sees what the bank already holds on that topic, so it does not repeat an idea.
3. **Draft.** The model returns a stem, the numbers by name, the worked solution as calculations, three wrong options with the mistake behind each, and a separate program that finds the answer by another road.
4. **Checks.** Code runs first, because it is free and certain. If nothing has failed, two models read the question blind. Broken drafts never reach them, which is where most of the saving comes from.
5. **Back to the writer.** A failed draft returns with the marks on it, in words. A level 3 draft also returns if the blind readers call it easier. The writer has three tries, and the best one is kept, which is not always the last.
6. **Coach.** Another model reads the solution as a coach would, scores it on the rubric, and sends it back with a note if it only shows the calculation. The question and its proof are not touched.
7. **Desk.** A question with no failure and little doubt stands. A question with doubts waits for a person, with the doubts listed.

Logic sets and reading passages follow the same path with different evidence. A set carries its clues twice, in English and as expressions. A passage carries numbered sentences.

## Numbers are stored once

Most mistakes in generated maths are slips between places: the stem says 40, the working uses 45, the key came from something else. So the model may not type a number. It declares `a = 20` and writes `[[a]]` in the stem, the options, the working and the TeX. The engine fills the blanks with exact fractions.

Three things follow. The parts of a question cannot drift apart. A wrong option is a calculation, so it can say which mistake leads to it. And a question that has been proved once can be reissued with new numbers and proved again, with no model and no cost. {{fresh.k}} of the {{fresh.n}} Quant questions in the bank can do this today.

## Three kinds of proof

**Quant.** The solution uses algebra, the proof searches. It walks through every candidate, keeps those that satisfy the conditions as worded, and returns all of them. One answer means the key is right. None means the question is impossible. Two means it is ambiguous. Where a search makes no sense, as in some geometry, the proof works from coordinates.

A model could cheat by writing a proof that returns the key. So each given number is nudged in turn and the proof is run again. If no number makes a difference, the proof was copied and the question is struck.

Then another model writes a second program, from the printed question alone. It has seen neither the key nor the first proof. The first author knows what the question was meant to say. This one knows only what it says, so a condition that is missing from the print shows up as two answers.

**Logic sets.** A small solver lists every arrangement that fits the clues. "Must be true" then has an exact meaning: true in all of them. Each deduction in the solution names the clues it rests on, and the solver looks for an arrangement that keeps those clues and breaks the deduction. If it finds one, the step is rejected and the arrangement is shown.

English can still disagree with the expressions. A second model therefore translates the English clues again without seeing the first translation, and the solver compares the two lists of arrangements. A difference points straight at the sentence that can be read two ways.

**Reading.** There is nothing to compute, so every option has to point at numbered sentences. The key must rest on quoted lines. Then two experiments are run with the key hidden. *Cut the lines:* the sentences the key rests on are removed, and a reader tries again. If it still picks the key, those lines were not the reason. *Closed book:* a reader gets only the question and the options. If it finds the key anyway, the options give it away.

The closed-book reader also helps to write them. The writer sends six wrong options and two wordings of the right one. A reader who has never seen the passage ranks the lot. The three wrong options it finds most convincing are printed, next to the wording of the right one it likes least.

## Search, and what it is used for

Retrieval does three jobs here.

| Job | Query | Index | Method |
|---|---|---|---|
| Ground the writer | the brief | {{cards}} reference cards, each with its other names | meaning, then words if there are no vectors |
| Find repeats | a new question | the bank | phrases, embeddings and behaviour |
| Ground reading options | each option | the sentences of its passage | quoted line numbers, checked word for word |

The shelf is tested too. {{cards.tested}} of the {{cards}} cards state a rule about numbers, and each of those carries a check that is tried on 200 random cases in CI. A wrong formula there would spoil every question that leans on it.

Embeddings come from bge-small-en-v1.5, which is 130 MB and runs on a laptop CPU.

## Why a repeat needs more than embeddings

Two questions can share no phrase and still be the same sum. A job done by two people and a tank filled by two pipes is the classic pair. Embeddings read the story, so they call these different. Stet gives both questions the same seven sets of test numbers, in every order, and compares the answers. If they always agree, they are one question. How the formula was written makes no difference.

## Marking a bank that already exists

`stet audit` takes a spreadsheet of old questions. Two models solve each one without being told the key, and each writes a program that finds the answer again. If both land on the same thing and it is not the printed key, the question is called faulty. If they disagree, a person looks. [Rubric and results](RUBRIC.md) has the outcome for 100 questions from a public set.

## Decisions

| Decision | Reason |
|---|---|
| Code decides, models give evidence | Code gives the same verdict every time, costs nothing and leaves a proof a teacher can run. A model asked for its opinion was good at this too when I tested it, but it leaves nothing behind that can be checked |
| Proofs run in a sandbox | A model's code is untrusted. Each node of the syntax tree is checked against a short list. No imports, no attributes beyond a few list and set methods, no files. Every turn of every loop costs a tick from a fixed budget |
| Exact fractions | 0.1 + 0.2 is 0.3 here. SymPy is loaded only when a question has a root, a log or pi in it |
| The checks use only the standard library | The same files run on the command line, in CI and in a browser through Pyodide |
| No vector database | A scan over a few tens of thousands of vectors takes milliseconds. `Bank` and `Shelf` are small classes, so pgvector or Upstash can sit behind them later |
| No LangChain or LangGraph | The loop is short enough to read in one sitting. The part people most need to trust should not be inside a framework |
| Every model answer is taped | The bank is put together again from the raw replies on every push, with no key. If a question was edited by hand, that test fails |
| Any provider | One small class each for Anthropic, OpenAI and compatible servers, Gemini and Ollama |
| Three verdicts | Forcing yes or no would hide the cases where a person is worth their time |

## Models used for this bank

| Job | Model |
|---|---|
| Writing Quant | {{m.qa}} |
| Writing logic sets and reading questions | {{m.sets}} |
| Writing the second proof, coaching the solutions | Sonnet 5.5 |
| Reading blind | Haiku 5.5 and Sonnet 5.5 |
| Writing a third proof for every Quant question | GPT-OSS 20B, on free GitHub runners |
| Sitting the paper afterwards | GPT-OSS 20B, Qwen 3.5 9B, Gemma 4 E4B, Qwen 3.5 2B, on free GitHub runners |

## The website

Next.js with a static export, TypeScript and Tailwind. There is no server. The engine is zipped and loaded into Pyodide in a web worker, so the bench runs the Python that marked the bank. A visitor who brings an API key can write a new question from the browser; the key stays in the tab.
