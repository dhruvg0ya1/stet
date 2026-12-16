Write reference cards for a CAT question bank. Each card states one fact a question setter or checker would look up. The cards are searched by a program and shown to people, so be exact and plain.

For each id below write one card:
- "title": a few plain words, the way a student would name it.
- "says": the fact itself, one or two sentences. Use $...$ for maths. Define every letter.
- "when": when it applies, and the condition people forget. One sentence.
- "slips": two to four mistakes students make with it, each a short phrase.
- "test": for a fact that is an equation or a rule about numbers, a check a computer can run on random values. "vars" maps each letter to a range like "1..60" or "2..40 step 2". "given" is a Python condition the numbers must meet, or "". "claim" is a Python expression that must be True for all of them. All arithmetic is exact: use / for division and == for equality. Available: sqrt, log(x, base), gcd, lcm, comb, perm, factorial, floor, ceil, sum, range, len, all, any, sorted, set, digits(n), divisors(n), is_prime(n), is_square(n), whole(x), permutations, combinations, product, Fraction, min, max, abs. Where you can, let the claim count or search one side so that it does not just repeat the formula. If the fact is about reading or method and cannot be computed, give "vars": [], "given": "", "claim": "".

Keep ranges small enough that one evaluation takes well under a tenth of a second. Never use a range that makes the condition impossible.
No long dashes. No exclamation marks. Do not write "students often" in every slip.

CARDS
{list}
