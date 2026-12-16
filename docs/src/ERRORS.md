# What went wrong, and what I would change

## Where drafts fail

{{err.drafts}}

## Where the checks fail

**A missing condition.** {{f.loosened.miss}} of {{f.loosened.n}} questions with a needed phrase removed got through. Code cannot see this fault, because the proof was written from the full question and still knows the phrase. It takes a reader who trips over it, and a strong model often repairs the sentence in its head without saying so. *Change:* two readers from different families, and ask each to write the proof again from the printed words. Two proofs that disagree would point at the gap.

**A copy with a new story.** {{c.miss}} of {{c.n}} slipped past. They are questions whose proof searches a fixed range, so the test numbers fall outside it and the comparison has nothing to say. *Change:* draw the test numbers from a range the question itself declares.

**Level.** {{err.level}}

**Reading questions that can be guessed.** {{err.closed}}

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
