# Assumptions, limits and dependencies

## Assumptions

- The pattern is CAT as it has been since 2021: three sections of 40 minutes, +3 for a right answer, -1 for a wrong option, no penalty on typed answers.
- Levels follow the 1 to 3 scale AthenaPrep uses for its own practice sets. The wording of each level is mine.
- Four options for a picked answer. A typed answer is a whole number.
- Money is in rupees and settings are Indian.
- A blind reader that agrees with the key is evidence and not proof.

## Limits

- **No teacher has signed these.** Every statement about quality here comes from code or from models.
- **One family wrote and read.** The writer, both readers and the second proof are Claude models, which can share a blind spot. Quant gets a third proof from another lab; sets and passages only the outside exam.
- **Small samples.** 87 questions is enough to show a method and too few for fine claims. Ranges are given for that reason.
- **Planted faults are mine.** They cover the mistakes I could think of. Real ones will be stranger.
- **The level is a guess** until students have tried the questions.
- **Geometry without figures.** Questions have to be complete in words. There are no diagrams yet.
- **The sandbox** protects against a model's mistakes. Code from an attacker should also get a container with no network.
- **The desk keeps signatures in the browser.** A team would need a shared store and sign-in.

## Dependencies

| For | Needs |
|---|---|
| Marking, the solver, fresh numbers | Python 3.11 or later, nothing else |
| Questions with roots, logs or pi | SymPy |
| Embeddings | fastembed (bge-small-en-v1.5, 130 MB) |
| Writing new questions | A key for Anthropic, OpenAI or Gemini, or a local model through Ollama |
| The website | Node 20 or later |

## Data

| Used for | Source | Licence |
|---|---|---|
| Reading passages | Essays in The Public Domain Review, credited one by one | CC BY-SA 4.0 |
| The audit | AQuA-RAT, test split (DeepMind) | Apache 2.0 |
| Reference cards | Written for this project | CC BY 4.0 |
