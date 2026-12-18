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

Every key in the bank is reached by a proof, or it would not be here. For each Quant question another model wrote its own program, from the printed words alone. 44 of 45 reached the key and nothing else. The one that did not is the train question, qa-18. The slip is in the second program, which puts 6:40 pm at 80 minutes after 5 pm. The question waits for a person all the same, because the checks cannot know whose slip it was.

The authors of both programs belong to one family of models, though, and a family can share a blind spot. So GPT-OSS 20B, from another lab, wrote a third program for every Quant question, again from the printed words alone. 39 of 45 reached the key and nothing else. Two reached it among other answers, two found nothing, one found something else and one would not run.

I went through the six by hand. For qa-02 it listed every class size that fits instead of the smallest, and the smallest is the key, 525. For qa-06 it also read the 12 kg rule against the true weight, which the question rules out when it says he bills by what the scale shows. For qa-40 it took the empty top of the cone as the water and got 4 cm, which is option B, the slip that option was written for. The key is 28. Its programs for qa-18 and qa-36 gave up and returned nothing. The one for qa-32 used a step the sandbox does not allow; run outside it, it finds the key. No key moved.

Then open-weights models from other labs sat the whole paper on free GitHub machines. They saw the question and the options and nothing else. Nothing they said changed a question or a key. How often the small ones failed was used once, to settle the levels.

| Examiner | Quant | Logic sets | Reading | All | Did not finish |
|---|---|---|---|---|---|
| GPT-OSS 20B, thinking | 43 of 44 (88% to 100%) | 19 of 22 (67% to 95%) | 11 of 12 (65% to 99%) | 73 of 78 (86% to 97%) | 3 |
| Gemma 4 E4B | 39 of 45 (74% to 94%) | 19 of 24 (60% to 91%) | 10 of 12 (55% to 95%) | 68 of 81 (74% to 90%) | 0 |
| Qwen 3.5 9B, thinking | 38 of 38 (91% to 100%) | 11 of 11 (74% to 100%) | 12 of 12 (76% to 100%) | 61 of 61 (94% to 100%) | 20 |
| Qwen 3.5 2B, three tries | 54 of 69 (67% to 86%) | 3 of 3 (44% to 100%) | 26 of 36 (56% to 84%) | 83 of 108 (68% to 84%) | 135 |

Qwen 3.5 9B never finished on a wrong answer. It thinks at length, though, and 20 of its 81 answers ran out of room or time before the end. Between them the models got 28 questions wrong. Each of those was worked out again from the printed words, the numbers with new code and the passages with a slow second reading. The key held every time.

## Results: planted faults

643 faults were planted in questions that had passed, one at a time, and the checks were run again.

| What was done | Stopped | Range | Box that objected most |
|---|---|---|---|
| The key points at a wrong option | 81 of 81 | 95% to 100% | key |
| The right value is not among the options | 30 of 30 | 89% to 100% | key |
| A second option is worth the same | 46 of 46 | 92% to 100% | single |
| A number in the question was edited later | 45 of 45 | 92% to 100% | key |
| One line of the working is false | 43 of 43 | 92% to 100% | working |
| A wrong option does not match its own mistake | 30 of 30 | 89% to 100% | options |
| The proof just returns the key it was given | 30 of 30 | 89% to 100% | key |
| A condition was taken out | 42 of 45 | 82% to 98% | single |
| Same question, reworded | 44 of 45 | 88% to 100% | repeat |
| Same question, new story and new numbers | 32 of 40 | 65% to 90% | repeat |
| Labelled two levels off | 16 of 16 | 81% to 100% | level |
| A clue was left out of the set | 120 of 120 | 97% to 100% | working |
| Two clues contradict each other | 24 of 24 | 86% to 100% | key |
| A deduction skips the clue it needs | 20 of 24 | 64% to 93% | working |
| The explanation quotes words that are not there | 12 of 12 | 76% to 100% | working |
| The key rests on a line that does not exist | 12 of 12 | 76% to 100% | key |

### Who notices a missing phrase

| Who looked | Noticed | Objected to a whole one |
|---|---|---|
| One small model reads it blind | 40 of 45 | - |
| Another model writes a program from the print alone | 37 of 45 | - |
| Either of them | 42 of 45 | - |
| Gemma 4 E4B, asked if anything is missing | 24 of 45 | 1 of 44 |

The three that got by are the mildest cuts, such as the word "positive" in front of "divisors". A student would still reach one answer, so whether they are faults at all is a matter for a teacher. A small open model from another lab noticed about half, and nothing the other two had missed.

### What if you just ask the model?

The cheap alternative is to show a model the question, the key and the working, and ask if it is fit to go out. I expected that to miss a lot. It did not.

| What was wrong | The model found | The checks found |
|---|---|---|
| Wrong key, no right option, two right options, a changed number, a false line | 99 of 99 | 99 of 99 |
| A condition taken out | 38 of 45 | 42 of 45 |
| Nothing. Good questions objected to | 0 of 45 | 3 of 45 |

So skill is not the reason to use code. The reasons are duller. Code costs nothing, says the same thing every time, and leaves a proof that a teacher can run. The model also had the easier seat here, with one fault at a time in questions it can solve. Where the two part ways is the missing condition, and there a second program written from the print does better than an opinion.

## Results: explanations

A model in the role of a coach scored all 45 Quant solutions from 0 to 4. A 4 says what to notice first and why, and leaves one idea that works on the next question. Anything below 4 went back to the writer with the coach's note.

| Score | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| First version | 2 | 0 | 0 | 31 | 12 |
| After the coach | 0 | 0 | 0 | 4 | 41 |

The coach had a hand in the rewriting, so its scores are not proof. Another model, which had no part in it, then read old and new side by side, each pair both ways round. It preferred the new one in 61 of 66 readings. On 28 of the 33 rewritten solutions it chose the new one whichever came first, and on none did it choose the old one both times.

To see if the coach's scores mean anything, it also scored thinned copies of 30 solutions, with the same lines of maths and the teaching taken out. It put the full version higher in 30 of 30.

It also found two false statements that the code had passed: a line that holds only at the answer, and a sentence of explanation that was wrong. Code works out each printed line at the numbers of the question and does not read the prose around it. Both were written again.

None of this shows that a model's 4 is a teacher's 4. Nobody has checked that yet.

## Results: can it be answered without reading?

Every reading question was put to a model that had lost the passage. Chance is one in four.

| Batch | Who guessed | Picked the key |
|---|---|---|
| First batch, written with no thought of guessing | Haiku 5.5 | 53 of 60 |
|  | Gemma 4 E4B, another lab | 40 of 60 |
| Second batch, wrong options chosen to fool Haiku | Haiku 5.5 | 35 of 60 |
|  | Sonnet 5.5, not consulted | 33 of 36 |
| Third batch, wrong options chosen to fool Sonnet | Sonnet 5.5 | 43 of 60 |
|  | Haiku 5.5, not consulted | 42 of 60 |
| In the bank now: the better question of the two, guessed again | Haiku 5.5 | 32 of 60 |
|  | Sonnet 5.5 | 46 of 60 |
|  | Gemma 4 E4B, another lab | 35 of 60 |

The writer now sends six wrong options and two wordings of the right one. A model that has lost the passage ranks them, and the ones it finds most convincing are printed. If it still picks the key, it says what gave it away and the question is written again. Each round helped against the model it was written for. The fair test is Gemma, from another lab, which had no part in any round, and it only went from 40 to 35 in 60. So most of the progress was options learning to fool one particular reader. What is still guessed nearly every time waits for a person.

## Results: level

|  | Rated 1 | Rated 2 | Rated 3 |
|---|---|---|---|
| Asked for 1 | 5 | 1 | 0 |
| Asked for 2 | 8 | 34 | 5 |
| Asked for 3 | 4 | 13 | 17 |

The two agree on 56 of 87 questions and are within one level on 83. When they differ, the readers usually say easier: 25 times against 6. Quadratic kappa is 0.43, which is weak.

Small open models give a second opinion that rests on nobody's judgement: how often they solve the question. On questions asked for at level 1, 2 and 3 they were right 83%, 53% and 31% of the time. The rank correlation between their failures and the level is 0.42 for the level asked for and 0.63 for the level the readers gave.

Neither opinion is trusted alone. The printed level moves only when the readers and the small models both disagree with it on the same side, and then by one step (`scripts/settle_levels.py`). Seven questions came down that way and none went up. An answer that ran out of room is left out of that decision, because it says more about the small model than about the question.

## Results: search

Each card was searched for twice, with a student's doubt and with an exam question, written by a model told not to borrow the card's words. 468 searches in all.

| Search | Cards | The first set: came first, in top 5, MRR | A fresh set: came first, in top 5, MRR |
|---|---|---|---|
| Words (BM25) | as first written | 55%, 79%, 0.64 | 57%, 83%, 0.68 |
| Meaning (bge-small) | as first written | 66%, 88%, 0.76 | 74%, 93%, 0.82 |
| Both, joined by rank | as first written | 64%, 87%, 0.74 | 68%, 93%, 0.78 |
| Words (BM25) | with other names | 66%, 85%, 0.75 | 66%, 92%, 0.78 |
| Meaning (bge-small) | with other names | 71%, 92%, 0.80 | 77%, 97%, 0.86 |
| Both, joined by rank | with other names | 72%, 94%, 0.81 | 73%, 97%, 0.84 |

Many misses in the first round had the same cause. A student types *factors* and the card says divisors. A student types *evenly spaced* and the card says arithmetic progression. So every card now carries its other names, 653 in all, written by a model that had seen the cards and none of the searches.

I had read those misses by the time I mended the cards, so the first set can no longer judge the cure. Gemma 4 E4B, from another lab, wrote 234 fresh searches afterwards. On those, the right card is in the top five 97% of the time, up from 93%, and in first place 77%, up from 74%.

I expected the joined search to win, because it usually does. At first it lost, and with the other names on the cards it only draws level. So the desk uses plain embeddings when the vectors are at hand, and words when they are not, as in your browser.

Bigger models bring little. On the fresh searches three larger embedders put the right card in the top five 98% to 99% of the time, against 97%. A second model that reads the ten best cards again puts the right one first 78% of the time, against 77%, and takes 16 times as long. The writer is shown four cards, so I left them all out.

For repeats, each method's bar was set so that one genuine new question in twenty is stopped by mistake.

| Method | Same numbers, reworded | New story, new numbers |
|---|---|---|
| Shared phrases | 3 of 45 | 16 of 40 |
| Embeddings | 41 of 45 | 0 of 40 |
| Embeddings, numbers hidden | 29 of 45 | 3 of 40 |
| Same numbers in, same answer out | 36 of 45 | 32 of 40 |
| Embeddings and behaviour together | 44 of 45 | 32 of 40 |

## Results: somebody else's bank

I drew 100 questions at random from the test set of AQuA-RAT, a public collection that many models are graded on. Two models solved each one without being shown the key, and each wrote a program to check itself. It came to about ₹1 a question. Both found something wrong with 17. Each of those was worked out again from scratch, and all 17 are faulty.

| Question | What it asks | Printed key | What is wrong |
|---|---|---|---|
| 59 | Five consecutive odd numbers, sum over 10 is a perfect square | C, 41 | The sum is 5 times an odd number, so it never divides by 10. No such numbers exist |
| 104 | Two trains on one route, 40 and 72 km/h, three hours apart | A, midnight | 120 km at 32 km/h is 3.75 hours: 5:45 pm. The answer is E |
| 126 | Zinc to copper in a mixed alloy | B, 59:91 | Options B and D are the same ratio |
| 139 | Run at 10, walk back at 5, one hour in all | E, 2 | d/10 + d/5 = 1 gives 10/3 miles. Not an option |
| 146 | 25/12*5 | B, 0.4167 | Left to right it is 10.4167. The key needs brackets that are not printed |
| 152 | 10 bottles for 8 people, how many for 12 | C, 10 | 10 × 12 / 8 = 15. Not an option |
| 162 | Spends 70% of income, income rises 20% | A, 58.3% | Right only if the spending stays fixed, and the question does not say so |
| 172 | Second meeting of two travellers, 48 km apart in distance covered | E, 48 km | Together they cover 3 times the distance in 2 hours: 264 / 3 = 88 km. Not an option |
| 184 | 4 crates of p pallets of 1250 phones | D, 2500p | 4 × 1250p = 5000p. Not an option |
| 198 | How much speed is gained, 20 hours cut to 10 | C, 120 | 120 is the new speed. The gain is 60, and it is not an option |
| 199 | Answered correctly but not by cheating | A, 1/18 | Roger wrong, and at least one of the others right: 1/3 × 26/30 = 13/45. The answer is E |
| 207 | Largest whole k for two real roots of x² - 5x + k | C, 3 | 25 - 4k > 0 gives k = 6. Not an option |
| 228 | A number with exactly 5 factors | B, III only | It is the fourth power of a prime, so II only. The answer is C |
| 232 | Jill at 5% of Jack's rate finishes a third | E, 20 | (1/3) ÷ (0.05/12) = 80 hours. Not an option |
| 237 | Groups of 4 from 4 men and 4 women, not all of one kind | B, 19 | 70 - 2 = 68. Not an option |
| 238 | 2/5 of a class are girls, 100 boys | C, 150 | 100 ÷ 3/5 × 2/5 = 66.7 girls. Impossible as printed |
| 245 | Exactly four of five voters voted, 90% each | E, 65.6% | 5 × 0.9⁴ × 0.1 = 32.8%. The answer is B |

Four of the 17 have the right answer printed next to a wrong key. Eleven have no right option at all. One prints the right answer twice, and one leaves out a fact it needs. Five more questions were sent to a person, and one of those has a wrong key too. What the audit cannot say is how many faults it missed.

## Results: cost and time

|  | Model cost per question |
|---|---|
| Quant | $0.271, about ₹26 |
| Logic sets | $0.082, about ₹8 |
| Reading | $0.679, about ₹64 |

This counts every draft, every repair, every blind reading, the second proof and the coach, at list prices, with the dollar at ₹95. 36 of 45 Quant questions were accepted on the first draft. A Quant question takes about 46 seconds of model time from brief to verdict. The checks written in code cost nothing. Half the questions take under a tenth of a second and the slowest takes 9 seconds.

## Running them again

```bash
python evals/faults.py run        # planted faults, from tape
python evals/retrieval.py run     # search and repeats
python evals/summary.py           # accuracy, level and cost
gh workflow run open-panel.yml    # open models sit the paper on free runners
```
