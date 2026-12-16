# What went wrong, and what I would change

## Where drafts fail

12 Quant drafts were sent back or struck on the way to 43 questions. This is the first thing that went wrong with each.

| Reason | Drafts |
|---|---|
| The proof did not reach the key, or would not run | 7 |
| A blind reader got a different answer | 2 |
| The wording could be read two ways | 2 |
| It was easier than the brief asked for | 1 |

## Where the checks fail

**A missing condition.** Nine of 43 questions with a needed phrase removed got through. Code cannot see this fault, because the proof was written from the full question and still knows the phrase. It takes a reader who trips over it, and a strong model often repairs the sentence in its head without saying so. *Change:* two readers from different families, and ask each to write the proof again from the printed words. Two proofs that disagree would point at the gap.

**A copy with a new story.** Four of 28 slipped past. They are questions whose proof searches a fixed range, so the test numbers fall outside it and the comparison has nothing to say. *Change:* draw the test numbers from a range the question itself declares.

**Level.** Readers agreed with the level on 35 of 85 questions, and they nearly always said easier. Strong models are poor judges of what a student finds hard, because they do not find it hard. *Change:* use real attempts. Until then, treat the level as a label to be corrected.

**Reading questions that can be guessed.** Without seeing the passage, a small model picked the key 53 times in 60, where guessing would give 15. Ten of the 12 questions were guessed every time. The right option tends to be the careful, qualified one, and a model has read enough tests to know it. Those questions wait for a person. *Change:* show the writer this score, ask for more wrong options than needed, and keep the ones that fool the guesser.

## What I got wrong on the way

- I hid the numbers before embedding questions, so that copies with new figures would look alike. Measured, it made things worse: a reworded copy keeps its numbers, and they were the best clue there was.
- I assumed that joining word search and embeddings would beat either one. It did not.
- My first reader prompt asked the model to show its working. One model refused, because that reads like a request for its private reasoning. Asking only for answers was cheaper and worked every time.
- The sandbox refused drafts that began with `from fractions import Fraction`, although everything in that line was already on the table. Harmless imports are now dropped before the code is read. Several early drafts were struck for this and for no better reason; they are still in `bank/struck.json`.

## In the order I would do them

1. Collect real attempts, and replace the rated level with a measured one.
2. A second blind reader from another family, writing its own proof from the printed words.
3. Run the audit over an existing bank. It needs only the printed question and its key.
4. Show the closed-book score to the writer of reading questions until a guesser does no better than chance.
5. More kinds of logic set, with charts, since the solver does not care where a number came from.
