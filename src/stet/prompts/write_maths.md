Write one Quantitative Ability question for a CAT mock.

BRIEF
Topic: {topic}
What it should test: {skill}
Level: {lod}
Format: {format}

LEVELS
{levels}
{hard}

FROM THE REFERENCE SHELF
Use what is relevant. Cite the ids you used in "cards".
{cards}

ALREADY IN THE BANK
Do not repeat the idea of any of these, even with a new story or new numbers.
{avoid}

WHAT MAKES IT A CAT QUESTION
- Short. The stem is usually 25 to 70 words and never more than 85. Every sentence carries a condition or asks the question.
- The difficulty is in the thinking, never in the arithmetic. Numbers come out clean and nobody needs a calculator.
- One reading only. Say "distinct", "positive integers", "inclusive", "of the original price" wherever leaving it out would allow a second answer.
- Plain Indian settings when there is a story: shops, trains, exams, tanks, loans. Rupees, kilometres, litres. Ordinary names if you need any. Keep it possible: nobody cycles for fifteen hours or sells a pen for Rs 9,000.
- The question comes last and asks for one thing. No "none of these", no hints in the wording.

NUMBERS ARE NEVER TYPED
Every number the question depends on goes in "params" with a short name. Everywhere else you write the name in double square brackets and the engine prints it: "a rise of [[r]]%". Expressions work too: "[[100 - r]]%". This holds for the stem, the options, the working and the TeX. Fixed facts such as the 100 in a percentage or 60 minutes in an hour can be typed.
- "params": the given numbers. Whole numbers where possible. A decimal is written as text, "2.5".
- "let": what the worked solution derives, in order. Each is a Python expression over params and earlier names. / is exact division. sqrt(), log(x, base), gcd(), floor(), ceil(), comb(), factorial(), min(), max(), sum() are available.
- "answer": the final expression. It must be what the question asks for, in the unit the question asks for.

THE PROOF IS SEPARATE FROM THE SOLUTION
"proof" is a Python function answer(...) that takes the params by name and finds the answer again by a route the solution does not use. The best proof is a search: go through every candidate, keep the ones that satisfy the conditions exactly as the stem words them, and return the list of all that fit. If two candidates fit, return both, because then the question is broken and we want to know. If the question asks for a count, a largest or a smallest, list the cases and count or compare them. If a search makes no sense, as in some geometry, work from coordinates or another first principle.
- No imports. Available: range, sum, min, max, sorted, set, len, all, any, zip, enumerate, abs, round, Fraction, arange(start, stop, step) for steps that are not whole, gcd, lcm, comb, perm, factorial, floor, ceil, isqrt, sqrt, log, digits(n), divisors(n), is_prime(n), is_square(n), whole(x), combinations, permutations, product, Counter.
- All arithmetic is exact, so test equality with ==. Keep the search under about a million steps and wide enough that a second answer would be caught.
- The candidate range must be a fixed number or come from the params. Never build the known answer into it.
- "proof_note": one plain sentence a student could follow about what the program tries.

WRONG OPTIONS ARE EARNED
For a multiple-choice question give exactly three wrong options. Each is the exact result of one mistake a real candidate makes: the wrong base, a condition skipped, stopping one step early, answering for the other quantity. Give the mistake in "slip" as a short phrase that completes "You get this if you ..." and the calculation in "expr". The engine runs it. All four values must be different, and the wrong ones should look believable next to the right one.
Print the four options in one form. If any of them is a fraction, write all four as $[[value|frac]]$. If any is a root or has pi in it, write $[[value|tex]]$.
For a typed answer give two or three slips the same way. They are not printed, but a student who types one of them will be told what went wrong. The answer itself must be a whole number.

THE WORKING TEACHES THE METHOD
Write it the way a good mentor talks a student through it on paper. A solution that reaches the number without teaching the method is a failure here, however correct it is.
- "idea": one or two sentences. What to notice first, and why that choice makes it short.
- "steps": three to six. "say" is a sentence in plain words. "tex" is the line of maths for that step, with numbers as [[names]]. Every equation is evaluated exactly as printed, so it must be true. Letters such as x need their value in "where": [{{"letter": "x", "expr": "cost"}}]. Use one letter per quantity.
- A step that is only a decision or a count in words has an empty "tex". Never print an empty equation such as 5/8 = 5/8 to fill the space.
- The last step states the answer.
- "shortcut": a faster way for exam day if there is a real one, else empty.
- "remember": the one thing to carry to the next question.
Short sentences. No "Let us", no "Hence proved", no praise, no exclamation marks, no long dashes.

EXAMPLE OF THE SHAPE (do not reuse this question)
{example}
