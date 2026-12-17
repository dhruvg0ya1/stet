# Rubric and results

## The rubric

Each question is judged on three things the brief asked for. Anchors are written out so that two people would give the same score.

**Accuracy.** Is the key right, and is it the only right answer?

| Score | Anchor |
|---|---|
| 2 | An independent proof gives the keyed answer and no other |
| 1 | Readers agree with the key, but nothing proves it |
| 0 | The proof disagrees, or a second answer fits |

**Explanation.** Would a student who got it wrong be able to do the next one?

| Score | Anchor |
|---|---|
| 4 | Says what to notice first and why that makes it short. Every step follows. Leaves one idea that works on the next question of its kind |
| 3 | Every step follows and the method is clear, but the reason for the first move, or the idea to carry away, is missing |
| 2 | Correct, but it only shows the calculation. AthenaPrep's own bar calls this a failure: an answer that does not teach the method |
| 1 | A step is missing or does not follow |
| 0 | A line is false |

Wrong options are not on this scale, because code already checks that each one is the result of a named mistake.

**Level.** Level 1 is one idea used directly, done in 90 seconds. Level 2 joins two ideas or hides one behind the set-up, about two minutes. Level 3 punishes the obvious route and needs cases, a bound or a structure nobody points at, three minutes or more.

## Results: accuracy

{{acc.text}}

## Results: planted faults

{{f.n}} faults were planted in questions that had passed, one at a time, and the checks were run again.

{{f.table}}

{{missing.text}}

{{base.text}}

## Results: explanations

{{exp.text}}

## Results: can it be answered without reading?

{{guess.text}}

## Results: level

{{level.text}}

## Results: search

Each card was searched for twice, with a student's doubt and with an exam question, written by a model told not to borrow the card's words. {{s.n}} searches in all.

{{s.table}}

I expected the joined ranking to win. It lost a little to plain embeddings, because the searches avoid the card's vocabulary on purpose and word matching then adds noise. The desk uses embeddings when vectors exist.

For repeats, each method's bar was set so that one genuine new question in twenty is stopped by mistake.

{{c.table}}

## Results: somebody else's bank

{{audit.text}}

## Results: cost and time

{{cost.text}}

## Running them again

```bash
python evals/faults.py run        # planted faults, from tape
python evals/retrieval.py run     # search and repeats
python evals/summary.py           # accuracy, level and cost
gh workflow run open-panel.yml    # open models sit the paper on free runners
```
