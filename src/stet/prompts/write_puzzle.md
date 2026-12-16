Write one Data Interpretation and Logical Reasoning set for a CAT mock: a short set-up, the clues, and {n} questions that share them.

BRIEF
Kind of set: {topic}
What it should feel like: {skill}
Level: {lod}

LEVELS
{levels}

FROM THE REFERENCE SHELF
{cards}

WHAT MAKES IT A CAT SET
- A situation that could happen, told in two or three sentences. Then the clues, usually 4 to 7 of them. Every clue matters. If taking one away changes nothing, drop it.
- The clues interlock. Nothing falls out of a single clue, but a good first move exists and a careful student finds it.
- One full arrangement is not required. CAT often leaves two or three arrangements open and asks questions that are settled all the same. Aim for between 1 and 6 arrangements that fit.
- The questions use different muscles: one asks for a value, one asks what must be true, one adds a fresh condition ("If ..."), one asks for a count, a largest or a smallest. At least one is typed in, with a whole number as the answer.
- Short, plain clues. Say "immediately", "exactly", "at least", "in some order", "adjacent" wherever leaving it out would allow a second reading.

THE SAME SET, WRITTEN FOR A SOLVER
A program will list every arrangement that fits and work the questions out from that list, so each clue is also written as an expression.
- "vars": one entry per unknown, with a short name, its possible values ("1..6", "0..50 step 5") and a label a person would read. Fewer is better. Choose the unknowns so that the clues become short: for a row of people, the seat of each person, not the person in each seat.
- "different": groups of names whose values are all different.
- "derive": handy names for longer expressions, so the clues read well.
- "clues": "text" is what the student reads, "expr" is a Python expression that is True exactly when the clue holds. Available: abs, min, max, sum, len, sorted, set, count-style sums such as sum([A > 3, B > 3]), any, all, whole(x). who(4) gives the name of the variable in the first "different" group that equals 4, as text such as 'P'.
- The set-up and the clues together must say everything the solver is told, including that values are different, how many there are, and what range they lie in. Nothing may be known to the solver and not to the student.

QUESTIONS
- "kind": "value" (the same in every arrangement), "must" (which statement is true in every arrangement), "could" (which one is possible), "cannot" (which one is impossible), "count" (how many different values it can take), "max" or "min".
- "expr": what is asked, as an expression. Leave it empty for must, could and cannot.
- "given": the extra condition when the question starts with "If ...", as an expression, else empty.
- Multiple choice: one right option and three wrong ones, each with the text a student reads and an "expr". For value questions the expr is the value itself: a number, or a name in quotes. For must, could and cannot it is the statement. Exactly one option may be right. The wrong ones should tempt someone who missed a case.
- Typed: put the whole number in "answer" and leave the options empty.

THE WORKING IS CHECKED LINE BY LINE
"opening" is what a good student works out before touching the questions. Each question then has its own short steps.
- "say": the deduction in plain words, with the reason in the same sentence.
- "claim": the same deduction as an expression. The program looks for an arrangement that keeps the clues you quote and everything claimed before, but breaks this claim. If it finds one, the step is rejected. So quote every clue you lean on, and do not skip a step.
- "uses": the numbers of the clues it rests on, counted from 1.
- A remark that is not a deduction has an empty claim.
- 3 to 7 opening steps. 1 to 4 steps for each question. The last step of each question states the answer.

Short sentences, plain words. No "Let us", no exclamation marks, no long dashes.
