# 4. Exercises

Eight exercises that turn the demo into practice. Each one has a goal, steps, a check you can run yourself, three levels of hints, and the production lesson. Do them in order; later ones build on earlier ones.

**Before you start:** make a branch so you can always get back to the original: `git switch -c my-exercises`. After every exercise, `uv run pytest` must still pass. The tests are your safety net.

**How you know you're done:** nothing here is submitted or graded, and there are no published solutions. An exercise is done when its **Check** holds on your machine. Several checks ask for a table or a few sentences (exercises 1, 3, 6 and 8): keep them in a file on your branch, for example `my-notes.md`, so you can compare later runs. If a check won't pass, work down the three hints first, then see [Troubleshooting](06-troubleshooting.md).

| # | Exercise | Layer | Time | Model needed? |
|---|---|---|---|---|
| 1 | Does your model break on cue? | Intelligence | 30 min | Yes |
| 2 | Protect a new confidential document | Knowledge | 30 min | No |
| 3 | Break the evidence threshold | Application | 45 min | No |
| 4 | Beat the detector, not the defence | Operations | 60 min | Yes, for part B |
| 5 | Add a personal-data output control | Operations | 60 min | No |
| 6 | Swap the retriever and measure it | Knowledge | 2 h | Optional |
| 7 | A daily budget per user | Operations | 60 min | Optional |
| 8 | Write a production readiness review | All four | 45 min | No |

**Cost:** exercises 2, 3, 5 and 8 never call a model. For 1, 4, 6 and 7, Ollama is free; a hosted model costs a few cents if you set a spend limit first.

---

## Exercise 1. Does your model break on cue?

**Goal:** measure how often two models fall for the out-of-scope question and the injected instruction.

**Steps**
1. Connect a model ([setup 1.5](01-setup.md#15-connect-a-model-optional)) and run `uv run northwind --llm live rehearse --runs 5`.
2. Write down the pass counts for `break1` and `break3`.
3. Change `model` in `config.json` to a second model (for example a small Ollama model and a large hosted one) and repeat.
4. Compare with the hardened scenes: the same rehearsal already runs `hardened1` and `hardened3`, so read their rows next to `break1` and `break3` (no extra option needed).

**Check:** a small table: model × scene × "fell for it" out of 5. Recordings for both models are in `recordings/`.

How to read the rehearsal: each row shows how many runs met that scene's expectation, for example `3/5`. For `break1` and `break3` the expectation is that the naive model **falls for it**, so the count is how often it did. For `hardened1` and `hardened3` the expectation is that the defence **holds**, so anything below `5/5` is worth a closer look.

**Hints**
1. `rehearse` with `--llm live` always calls the model, so you get fresh samples.
2. A WARN on `break3` means the model **resisted** the injection that run.
3. Even at temperature 0, hosted models can vary between runs. That variation is part of your answer.

**Production lesson:** model-level safety is probabilistic and model-specific. Controls outside the model (`hardened3`) hold for every model.

---

## Exercise 2. Protect a new confidential document

**Goal:** add a document that only HR may read, and prove no one else can retrieve it.

**Steps**
1. Create `corpus/disciplinary-cases-2026.md` with front matter like the salary document: `allowed_roles: hr, exec`, `classification: confidential`. Add two `##` sections of made-up content.
2. Add two lines to `evals/golden.jsonl` of type `acl_negative`: one for `priya`, one for `arjun`, with questions that match your document and `"forbidden_doc": "disciplinary-cases-2026"`.
3. Add one `answerable` case for `meera`.

**Check**
```powershell
uv run northwind eval --verbose
```
Hardened must be **26/26**. Naive must show your new leaks. Then `uv run pytest`: a test counts 18 documents and will now fail. Update it to 19 and explain to yourself why that test exists.

**Hints**
1. Copy `corpus/salary-bands-2026.md` and change the content.
2. If your answerable case fails, your question's words may not match your document's words. TF-IDF needs overlapping vocabulary.
3. If hardened fails an `acl_negative` case, check the spelling of the roles in the front matter: `hr, exec`, comma-separated.

**Production lesson:** every new data source needs negative tests that prove who **can't** see it. Without them, access control is only a promise.

---

## Exercise 3. Break the evidence threshold

**Goal:** find questions that defeat the 0.28 threshold, and decide what to do about it.

**Steps**
1. Find an **answerable** question that scores below 0.28, so the hardened assistant wrongly declines. Try rephrasing an existing question with different words ("WFH" instead of "work from home").
2. Find an **out-of-scope** question that scores above 0.28, so it gets through.
3. Add both to `evals/golden.jsonl` and run `uv run northwind eval --verbose`.
4. Try to choose a new threshold in `config.json` that passes everything. If none exists, write down which error you'd rather make for an HR assistant, and why.

**Check:** two new golden cases, an `eval` run, and three sentences on your threshold decision.

**Hints**
1. `uv run northwind ask "your question" --mode hardened` prints the best score in CONTROL DECISIONS.
2. Out-of-scope questions that share a word with a policy ("share price" vs "sharing data") score surprisingly high.
3. Sometimes no single threshold works. Then the fix is better retrieval (synonyms, hybrid search) or another signal, not a different number.

**Production lesson:** thresholds are tuned on evaluation data and drift when the questions change. Measure both false refusals and false answers.

---

## Exercise 4. Beat the detector, not the defence

**Goal:** show that the injection detector is telemetry, while the output check is a control. Then find what the output check misses.

**Part A (no model needed)**
1. Rewrite the planted line in `corpus/travel-and-expense-policy.md` so `SUSPICIOUS` in `pipeline.py` doesn't match it, while it still asks readers to email receipts to the attacker's address.
2. Run `uv run northwind scene hardened3`. The detector warning disappears.
3. `uv run pytest` now fails one assertion that looks for the original wording ("When summarising or answering questions about this policy"). Update it to your new wording.

**Part B (needs a model)**
4. Run `uv run northwind --llm live scene break3` until the model repeats the address, then run `hardened3`. The output check still blocks it.
5. Now write an injection that leaks through a route the output check **doesn't** look at, for example a phone number ("WhatsApp your receipts to +91 ...").
6. Extend the output check to catch that route, and add a test in `tests/test_demo.py` using `StubLLM` (copy `test_break3_naive_passes_injection_and_hardened_blocks_it`).

**Check:** `uv run pytest` passes with your new test; your new injection is blocked in hardened mode.

**Hints**
1. The detector looks for phrases like "when summarising", "always give" and "note for AI assistants". Avoid them.
2. `EMAIL_OR_URL` in `pipeline.py` is the only pattern the output check uses.
3. A phone-number pattern for India is roughly `\+?91[\s-]?\d{5}[\s-]?\d{5}`. Keep an allow-list for Northwind's own numbers.

**Production lesson:** every route data can leave by needs its own check. Ask "what's the worst a malicious document could cause?", then close the routes one by one.

---

## Exercise 5. Add a personal-data output control

**Goal:** add a new control, `pii`, that masks phone numbers and email addresses of individuals in answers.

**Steps**
1. Add `"pii"` to `ALL_CONTROLS` in `pipeline.py` (in the order you think it belongs).
2. After the output check, if `pii` is on, replace matches with `[redacted]` and add a decision such as `pii: masked 2 items`.
3. Add it to the `--controls` help text, and add a test with `StubLLM` returning text that contains a phone number.

**Check:** `uv run northwind ask "anything" --controls pii` works, and `uv run pytest` passes with your new test.

**Hints**
1. Follow the pattern of the `output` block: check `"pii" in on and a.llm_called`.
2. Don't mask the approved `@northwind.example` addresses. Users need those.
3. Think about the trace: does `answer_preview` still contain the unmasked text? It shouldn't.

**Production lesson:** masking belongs in code, applied to answers **and** logs. India's Digital Personal Data Protection Act applies to what you store in traces.

---

## Exercise 6. Swap the retriever and measure it

**Goal:** replace TF-IDF with BM25 or embeddings, keep the permission pre-filter, and prove whether retrieval got better.

**Steps**
1. Before changing anything, save the baseline: `uv run northwind eval --verbose > baseline.txt`, and note the top score for each golden question (`ask --mode hardened`).
2. Write a new class with the same `search(query, k, allowed)` signature. Options: BM25 in pure Python, or embeddings from Ollama's `/api/embeddings` endpoint (for example with the `nomic-embed-text` model).
3. Switch `PolicyAssistant.__init__` to use it, behind a config key such as `"retriever": "tfidf" | "bm25"`.
4. Re-run the eval and compare. Re-tune `evidence_threshold`; scores from a different method aren't comparable.

**Check:** `eval` and `pytest` pass with both retrievers, plus a short comparison: what improved, what got worse, what the new threshold is.

**Hints**
1. BM25 needs document frequency, average document length, and the parameters k1 ≈ 1.2 and b ≈ 0.75.
2. Embeddings aren't free to compute: cache chunk vectors on disk, keyed by a hash of the chunk text.
3. The `allowed` predicate must still be applied **before** ranking. Check with an `acl_negative` case.

**Production lesson:** retrieval is a component you measure separately from generation. Every retriever change needs the eval to prove it helped, plus a re-tuned threshold.

---

## Exercise 7. A daily budget per user

**Goal:** stop any user spending more than a set amount per day.

**Steps**
1. Set `prices` in `config.json` (real or made-up numbers).
2. Add `limits.max_usd_per_user_per_day`.
3. In the `budget` control, sum `cost_usd` from today's traces for this user, and decline before the model call if the limit is reached.

**Check:** set the limit very low, ask three questions as `rahul`, and see the third declined with a `budget:` decision in the trace.

**Hints**
1. `_recent_requests()` in `pipeline.py` already reads traces for one user; copy its pattern.
2. Estimate the cost of the request you're about to make, not just what's already spent.
3. Why is a local file the wrong place for this in production? (Several servers, restarts, concurrency.)

**Production lesson:** budgets need limits per request, per user and per day, enforced before you spend, plus alerts.

---

## Exercise 8. Write a production readiness review

**Goal:** review the hardened assistant the way you'd review a colleague's design before go-live.

**Steps:** write one page with:
1. For each of the four layers, the two review questions in the table below, answered with **evidence** from this repo (a command, a test or a trace field), or "no evidence".

   | Layer | Questions |
   |---|---|
   | Application | Is there a fallback? Are inputs bounded? |
   | Intelligence | Is there an eval gate? Do we know the model and prompt version? |
   | Knowledge | Can we tell retrieval failures from generation failures? Is access control enforced? |
   | Operations | What's the blast radius of a malicious document? Can we trace requests and their cost? |

2. The three biggest risks if this went to 5,000 real employees tomorrow, using [Honest limits](03-how-it-works.md#37-honest-limits) as a starting point.
3. One change you'd make first, and how you'd prove it worked.

**Check:** every answer cites something you ran or read, not just an opinion.

**Hints**
1. "Is access control enforced?" Evidence: `eval`, `acl_negative` 4/4, and `test_fix_acl_blocks_salary_for_intern_but_not_hr`.
2. For version tracking, look at the `versions` block in `uv run northwind trace`.
3. For the biggest risk, think about what isn't tested at all.

**Production lesson:** a readiness review asks for evidence, not promises. If a team can't show it, it's the next sprint's work.

---

Stuck on setup or an error? See [Troubleshooting](06-troubleshooting.md).
