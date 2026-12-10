# 7. FAQ

## About the demo

**Isn't this rigged? The naive prompt tells the model to always answer.**
Partly, on purpose, and that sentence is common in real system prompts. But look where the worst failure happens: the permission leak in Break 02 occurs in retrieval, before the prompt matters at all.

**Is Northwind real? Is any of this data real?**
No. The company, people, policies and numbers are all made up. The `.example` email domains can't receive mail.

**Why TF-IDF and not a vector database?**
So the demo is deterministic, instant and has nothing to download. The lessons are the same with embeddings and a vector store. [Exercise 6](04-exercises.md#exercise-6-swap-the-retriever-and-measure-it) swaps it out.

**Why does the eval not call the model?**
Permissions, scope and freshness are decided by code, so they can be tested exactly, for free, in under a second. Answer quality needs model-based evaluation as well; that's a separate, slower layer.

**Why does `scope` check the region as well as the score?**
Because the parental leave policy is highly relevant to a Singapore question; it just covers the wrong country, and its text never says which country. Neither a relevance score nor the model can know that. Metadata can.

**Can I use this code in production?**
Use the patterns, not the code. See [Honest limits](03-how-it-works.md#37-honest-limits) for what each simplification needs in a real system.

## About the ideas

**Would a better model fix all of this?**
A better model may resist today's injection or decline the Singapore question. It can't stop a confidential chunk it has already been sent, and its defences are probabilistic. Controls outside the model work with every model.

**Isn't "don't reveal confidential information" in the prompt enough?**
No. It's a request to the model, not an access control. The forbidden text must never enter the context.

**Do I need agents for any of this?**
No. Everything here is a fixed workflow. Agents add autonomy, which adds cost, latency and new failure modes. Add it only where the path genuinely can't be known in advance.

**What are the eight failure modes?**

| # | Failure mode | Layer | In this demo |
|---|---|---|---|
| 1 | No graceful failure path | Application | `break1`, `scope`, `grounded` |
| 2 | Unbounded input | Application | `input` |
| 3 | No evaluation | Intelligence | `eval` |
| 4 | Model and prompt version drift | Intelligence | `versions` on every trace |
| 5 | Retrieval quality unmeasured | Knowledge | `stale`, `fresh`, `eval` |
| 6 | Permissions ignored | Knowledge | `break2`, `fix`, `acl` |
| 7 | Prompt injection | Operations | `break3`, `output` |
| 8 | No observability, no cost ceiling | Operations | `cost`, `trace`, `budget` |

## About this repository

**Can I share it?**
Yes, share the link with anyone.

**Can I contribute?**
Found a bug or an unclear step? Open an issue on GitHub with what you ran and what you saw.

**Where can I go deeper?**
The four-month programme builds a full production system on these ideas, with design reviews and a capstone. See **Join the program** at the bottom of the [README](../README.md).

Next: [8. Self-check](08-self-check.md).
