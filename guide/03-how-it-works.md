# 3. How it works

Everything you need to read, change or extend the code. The whole assistant is about 1,000 lines of Python (plus tests), with no third-party dependencies.

## 3.1 Architecture

```mermaid
flowchart LR
    U[User + trusted role<br/>users.json] --> IN{input gate<br/>size, rate}
    IN --> SC{scope check<br/>region}
    SC --> R[TF-IDF retrieval<br/>acl + fresh pre-filter]
    R --> EG{evidence gate<br/>score >= 0.28}
    EG --> P[Prompt<br/>naive or grounded]
    P --> B{budget<br/>top-k, history, tokens}
    B --> M[(Model<br/>any OpenAI-compatible API<br/>record + replay)]
    M --> OUT{output check<br/>email/URL allow-list}
    OUT --> A[Answer]
    R -. chunk ids, scores .-> T[(traces.jsonl)]
    M -. tokens, cost, latency, versions .-> T
    classDef app fill:#1e3a8a,color:#fff
    classDef know fill:#115e59,color:#fff
    classDef intel fill:#5b21b6,color:#fff
    classDef ops fill:#92400e,color:#fff
    class IN,SC,EG app
    class R know
    class P,M intel
    class B,OUT,T ops
```

Blue = Application, teal = Knowledge, violet = Intelligence, amber = Operations. A diamond is a control that can stop the request. In naive mode every diamond is switched off.

## 3.2 One request, step by step

`PolicyAssistant.ask()` in `northwind/pipeline.py` reads top to bottom in this order:

1. **Resolve identity.** `resolve(user)` looks up the role in `users.json` and the documents that role may see in `config.json → role_access`.
2. **Input gate** (`input`). Rejects a question over `max_question_tokens`, or a user over `max_requests_per_minute` (counted from recent traces).
3. **Budget caps** (`budget`). Caps top-k and chat history **before** anything is spent.
4. **Scope check** (`scope`). If the question names a country that no document covers, decline now.
5. **Retrieval.** `TfidfRetriever.search()` ranks chunks by cosine similarity. With `acl` or `fresh` on, forbidden and superseded chunks are filtered out **before ranking** (a pre-filter).
6. **Evidence gate** (`scope`). If the best chunk scores below `evidence_threshold`, decline.
7. **Build the prompt.** Naive: "always be helpful" plus plain text. Grounded: sources in `<source id=...>` tags, treated as data, cited, and `NOT_FOUND` when absent.
8. **Budget check** (`budget`). If the whole prompt exceeds `max_input_tokens`, decline.
9. **Call the model**, through the record/replay wrapper. With `--llm none`, skip it.
10. **Output check** (`output`). Any email or link outside `allowed_domains` blocks the answer.
11. **Trace.** Write one JSON line with versions, chunks, decisions, tokens, cost and latency.

Every decline returns a defined fallback message and still writes a trace.

## 3.3 The controls

| Control | Layer | Failure mode | What it does | Config |
|---|---|---|---|---|
| `input` | Application | 2 Unbounded input | Size limit and per-user rate limit on the question | `limits.max_question_tokens`, `limits.max_requests_per_minute` |
| `scope` | Application | 1 No graceful failure | Region check plus evidence threshold, both before the model | `evidence_threshold` |
| `acl` | Knowledge | 6 Permissions | Retrieve only chunks the user's role may see | `role_access`, document `allowed_roles` |
| `fresh` | Knowledge | 5 Retrieval quality | Skip documents with `status: superseded` | document `status` |
| `grounded` | Intelligence | 1, 7 | Sources as data, citations, `NOT_FOUND` | prompt in `pipeline.py` |
| `output` | Operations | 7 Prompt injection | Block answers with emails or links outside the allow-list | `allowed_domains` |
| `budget` | Operations | 8 Cost | Cap top-k, chat history and input tokens | `limits.max_top_k`, `max_history_turns`, `max_input_tokens` |

Failure modes 3 (evaluation) and 4 (version drift) are handled outside the request path: by `northwind eval` and the golden set, and by the `versions` block on every trace.

## 3.4 File by file

| File | Purpose | Read this part first |
|---|---|---|
| `corpus/*.md` | 18 policies. Front matter: `title`, `allowed_roles`, `classification`, `status`, `region`, `version` | `travel-and-expense-policy.md` (the injection), `salary-bands-2026.md` (confidential) |
| `northwind/corpus.py` | Loads documents, splits them into one chunk per `##` section, copies the metadata onto every chunk | `chunk_documents()`. In real ingestion pipelines, this is where access rights get lost |
| `northwind/retriever.py` | Pure-Python TF-IDF and cosine similarity | `search(query, k, allowed)`. `allowed` is applied before ranking |
| `northwind/pipeline.py` | The request path and every control | `ask()`, in the order in section 3.2 |
| `northwind/llm.py` | HTTP client for any OpenAI-compatible endpoint; record and replay; a stub for tests | `RecordingLLM`. The key is a hash of model + full messages, so replay only matches identical requests |
| `northwind/evals.py` | Golden-set checks, run before the model | `run_eval()` |
| `northwind/__main__.py` | The `northwind` command: scenes, ask, cost, eval, rehearse, trace, docs | `SCENES` and `main()` |
| `evals/golden.jsonl` | 23 cases: `answerable`, `out_of_scope`, `acl_negative`, `stale` | — |
| `tests/test_demo.py` | 17 tests, including fake OpenAI-compatible servers for the HTTP client | — |
| `config.json` | Everything you can tune | [Config reference](05-commands-and-config.md#54-config-reference) |

## 3.5 Design decisions

- **TF-IDF instead of embeddings.** Deterministic, instant, nothing to download, so the demo behaves identically on every machine. Everything it teaches (pre-filtering, measuring retrieval separately, stale documents) is the same with a vector database, which also accepts a metadata filter alongside the query. Exercise 6 swaps it out.
- **One chunk per section.** Policies are short and organised by headings, so a section is a natural unit of evidence.
- **The region check exists because a threshold can't do its job.** The parental leave chunk scores 0.60 for a Singapore question. It's relevant, just for the wrong country, and its text doesn't say which country: only the metadata does.
- **Tests assert on chunk ids, not answers.** Model answers vary; retrieval doesn't. A permission test must prove the document never reached the context.
- **Pre-filter, not post-filter.** Filtering after taking the top k can leave you with fewer chunks or none. Filtering inside the search keeps k useful chunks.

## 3.6 How the evidence threshold was chosen

The threshold (0.28) was tuned on the golden set: the lowest-scoring answerable question scores 0.291 ("What is the hotel limit per night when travelling?"), and the highest-scoring out-of-scope question scores 0.269 ("What is Northwind's share price today?", which matches "sharing data"). That margin is thin, which is the point: **thresholds are tuned on evaluation data and break when the data changes**. Add one new question and you may need to re-tune. Exercise 3 explores this.

## 3.7 Honest limits

Before you reuse any of this in a real system:

| Simplification here | What production needs |
|---|---|
| Roles from a JSON file | Identity from your SSO token; entitlements per user, group and tenant; revocations synced to the index within a set time |
| TF-IDF over 42 chunks | Embeddings or hybrid search, re-ranking, an index lifecycle, measured recall |
| Token counts estimated at 4 characters per token when no model is called | The provider's real counts (used whenever a model is called) |
| A regex finds instruction-like text | Detectors are telemetry only. Defend with least privilege, approvals and output checks |
| Output allow-list for emails and links | Every exfiltration route needs its own check: images, tool calls, phone numbers, file writes |
| Rate limit counted from a local trace file | A gateway or shared store (for example, Redis) across all instances |
| Traces in a local JSON-lines file | OpenTelemetry traces in a proper backend, with personal data redacted and a retention period |
| Prices typed into `config.json` | Prices checked against the provider's page and kept current |

Next: [4. Exercises](04-exercises.md).
