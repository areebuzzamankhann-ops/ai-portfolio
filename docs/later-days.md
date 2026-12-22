# How the later days are written

Each remaining day is saved here in the same four parts before any code is typed.

1. The product, as a customer: what it is, what problem it handles, and the rule the product follows.
2. Each concept in one line: what engineering problem it solves, including cost, size limits, and whether the API can trust the result.
3. The work, file by file, with the code to type and the command that proves that step.
4. Done when: the checks that close the day.

Day 2 is written in `docs/day-2.md`. Days 3, 4, and 5 are written in this same detail when that day starts.

- Day 3 — ToolGraph. The customer asks the box to look something up and save it. The lookup is DocAnswer. A tool writes the row. The model does not get to claim it saved something unless the tool returned the row.
- Day 4 — IntentNet. Messages arrive mixed together: a question, a request to do something, a complaint, and junk. A scikit-learn model and a small PyTorch model sort the message first. Junk never starts a paid call.
- Day 5 — Ship. One command starts the API and Postgres. Each reply records tokens, tools, latency, and estimated cost. Three portfolio blurbs go on the new AI profile.
