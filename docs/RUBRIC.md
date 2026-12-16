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
| 4 | Says what to notice first and why, every step follows, each wrong option is explained, and there is one idea to carry away |
| 3 | All steps follow and the method is clear, but a wrong option or the idea to carry is missing |
| 2 | Correct, but it only shows the calculation. AthenaPrep's own bar calls this a failure: an answer that does not teach the method |
| 1 | A step is missing or does not follow |
| 0 | A line is false |

**Level.** Level 1 is one idea used directly, done in 90 seconds. Level 2 joins two ideas or hides one behind the set-up, about two minutes. Level 3 punishes the obvious route and needs cases, a bound or a structure nobody points at, three minutes or more.

## Results: accuracy

The open panel has not reported yet.

## Results: planted faults

614 faults were planted in questions that had passed, one at a time, and the checks were run again.

| What was done | Stopped | Range | Box that objected most |
|---|---|---|---|
| The key points at a wrong option | 79 of 79 | 95% to 100% | key |
| The right value is not among the options | 28 of 28 | 88% to 100% | key |
| A second option is worth the same | 44 of 44 | 92% to 100% | single |
| A number in the question was edited later | 42 of 42 | 92% to 100% | key |
| One line of the working is false | 42 of 42 | 92% to 100% | working |
| A wrong option does not match its own mistake | 28 of 28 | 88% to 100% | options |
| The proof just returns the key it was given | 28 of 28 | 88% to 100% | key |
| A needed condition is missing | 34 of 43 | 65% to 89% | wording |
| Same question, reworded | 42 of 43 | 88% to 100% | repeat |
| Same question, new story and new numbers | 24 of 28 | 69% to 94% | repeat |
| Labelled two levels off | 17 of 17 | 82% to 100% | level |
| A clue was left out of the set | 120 of 120 | 97% to 100% | working |
| Two clues contradict each other | 24 of 24 | 86% to 100% | key |
| A deduction skips the clue it needs | 20 of 24 | 64% to 93% | working |
| The explanation quotes words that are not there | 12 of 12 | 76% to 100% | working |
| The key rests on a line that does not exist | 12 of 12 | 76% to 100% | key |

## Results: explanations

Not measured yet.

## Results: level

|  | Rated 1 | Rated 2 | Rated 3 |
|---|---|---|---|
| Asked for 1 | 6 | 0 | 0 |
| Asked for 2 | 22 | 23 | 1 |
| Asked for 3 | 8 | 19 | 6 |

The two agree on 35 of 85 questions and are within one level on 77. When they differ, the reader nearly always says easier: 49 times against 1. Quadratic kappa is 0.26, which is weak.

## Results: search

Each card was searched for twice, with a student's doubt and with an exam question, written by a model told not to borrow the card's words. 234 searches in all.

| Search | First | Top 3 | Top 5 | MRR | nDCG@5 |
|---|---|---|---|---|---|
| Words (BM25) | 55% | 73% | 79% | 0.65 | 0.67 |
| Meaning (bge-small) | 66% | 85% | 88% | 0.76 | 0.78 |
| Both, joined by rank | 64% | 82% | 87% | 0.75 | 0.77 |

I expected the joined ranking to win. It lost a little to plain embeddings, because the searches avoid the card's vocabulary on purpose and word matching then adds noise. The desk uses embeddings when vectors exist.

For repeats, each method's bar was set so that one genuine new question in twenty is stopped by mistake.

| Method | Same numbers, reworded | New story, new numbers |
|---|---|---|
| Shared phrases | 3 of 43 | 15 of 28 |
| Embeddings | 37 of 43 | 7 of 28 |
| Embeddings, numbers hidden | 24 of 43 | 7 of 28 |
| Same numbers in, same answer out | 35 of 43 | 23 of 28 |
| Embeddings and behaviour together | 42 of 43 | 24 of 28 |

## Results: somebody else's bank

Not run yet.

## Results: cost and time

|  | Model cost per question |
|---|---|
| Quant | $0.083, about ₹8 |
| Logic sets | $0.082, about ₹8 |
| Reading | $0.183, about ₹17 |

This counts every draft, every repair and every blind reading, at list prices, with the dollar at ₹95. 38 of 43 Quant questions were accepted on the first draft. A Quant question takes about 40 seconds of model time from brief to verdict. The checks written in code take well under a second and cost nothing.

## Running them again

```bash
python evals/faults.py run        # planted faults, from tape
python evals/retrieval.py run     # search and repeats
python evals/summary.py           # accuracy, level and cost
gh workflow run open-panel.yml    # open models sit the paper on free runners
```
