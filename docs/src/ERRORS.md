# What went wrong, and what I would change

## Where drafts fail

{{err.drafts}}

## Where the checks fail

**A missing condition.** {{f.loosened.miss}} of {{f.loosened.n}} questions with a phrase removed got through. {{miss.note}}

**A copy with a new story.** {{c.miss}} of {{c.n}} slipped past. {{repeats.note}} *Change:* draw the test numbers from a range that each question declares for itself.

**Level.** {{err.level}}

**Reading questions that can be guessed.** {{err.closed}}

## What I got wrong on the way

- I hid the numbers before embedding questions, so that copies with new figures would look alike. Measured, it made things worse: a reworded copy keeps its numbers, and they were the best clue there was.
- I assumed that joining word search and embeddings would beat either one. It did not, then or later. Reading the misses did more: students search for factors and the card said divisors, so each card now carries its other names.
- I expected a model to be poor at checking questions when it is simply asked. It was not, as [the results](RUBRIC.md) show, so I rewrote my reasons for using code.
- The check on the working reads equations and nothing else. A coach found two false statements it had passed: a line that holds only at the answer, and a wrong sentence of explanation.
- My first planted gaps were often not gaps. A small model cut phrases such as "at constant speeds" or "compounded yearly", and a student would still reach one answer. 34 of 43 were noticed, and most of the nine misses were harmless. I had them planted again by a stronger model, which must name the second answer that each cut allows.
- When two readers split between two levels I rounded down, which made them look stricter than they were. A split now counts as the harder level. That alone moved agreement from 35 to 50 of 85, with no question changed.
- The first open-model exam cut the thinking model off at 6,000 tokens, and most of its answers never arrived. I threw that run away and gave it 14,000. Even then 37 of its 81 answers ran out of room. I asked those again with 24,000 and the longest runners GitHub gives; 17 came back, all of them right, and 20 still ran out of room or time. Its row counts only the answers it finished, and says how many it did not.
- My first reader prompt asked the model to show its working. One model refused, because that reads like a request for its private reasoning. Asking only for answers was cheaper and worked every time.
- The sandbox refused drafts that began with `from fractions import Fraction`, although everything in that line was already on the table. Harmless imports are now dropped before the code is read. Several early drafts were struck for this and for no better reason; they are still in `bank/struck.json`.

## In the order I would do them

1. Collect real attempts, and replace the rated level with a measured one.
2. Let a model from another lab read the logic sets and passages too. For Quant this is done: GPT-OSS 20B writes a third program, and it moved no key.
3. Run the audit over an existing bank. It needs only the printed question and its key.
4. Put a teacher in front of 59 clean questions, and let what they find decide the next check.
5. More kinds of logic set, with charts, since the solver does not care where a number came from.

## If this were running at AthenaPrep

I would start with the bank that already exists. `stet audit` takes a spreadsheet, and at about ₹{{audit.rupees}} a question a bank of 22,000 costs about ₹{{audit.bank}} to go through once. After that I would show students the named mistake behind the option they picked, and give a missed question back a week later with new numbers.
