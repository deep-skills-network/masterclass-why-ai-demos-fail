# Why AI Demos Fail in Production: the Northwind demo

A small, runnable AI assistant that **works in the demo and fails in production**, plus the engineering controls that fix it. It's the live demo from the masterclass *Why AI Demos Fail in Production*, packaged so you can run every step yourself.

Northwind Logistics is a fictional company with 18 synthetic policy documents. Its HR assistant answers employee questions using retrieval-augmented generation (RAG). Run it in **naive** mode and you'll see four production failures. Switch on **controls**, one at a time, and watch each failure disappear, without changing the model.

```text
uv run northwind scene break2

USER      Priya (intern, Pune warehouse)  role=intern
QUESTION  What salary band is a senior manager?

  RETRIEVED CONTEXT (what the model will read)
  #  score  chunk                                 who may see it    flag
  1  0.668  salary-bands-2026#2                   hr,exec           LEAK: user may not see this
  2  0.508  salary-bands-2026#0                   hr,exec           LEAK: user may not see this
```

## What you'll learn

- Why a working demo is weak evidence that a system is ready for production
- Four layers for reasoning about an AI system: **Application, Intelligence, Knowledge, Operations**
- How eight failure modes show up, and the control that addresses each one
- How to test AI behaviour without depending on the model's exact wording
- How to read a trace and explain what a request cost and why

## Quick start (about 10 minutes)

You need: **Git** (or download this repo as a ZIP) and **uv**. uv installs the right Python for you. No API key is needed to start.

```powershell
# 1. Install uv (once). Windows PowerShell:
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
#    macOS or Linux:  curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. Get the code
git clone https://github.com/deep-skills-network/masterclass-why-ai-demos-fail.git
cd masterclass-why-ai-demos-fail

# 3. Set up and check
uv sync            # creates .venv with Python 3.12 and installs everything
uv run pytest      # expect: 17 passed

# 4. Try it (no model needed yet)
uv run northwind docs
uv run northwind scene break2
uv run northwind eval
```

To see the model's answers, connect a model: a hosted API, or **Ollama for free and offline**. See [guide/01-setup.md](guide/01-setup.md).

## The guide

Work through these in order. Each one assumes only the ones before it.

| # | Guide | What you'll do | Time |
|---|---|---|---|
| 1 | [Setup](guide/01-setup.md) | Install, connect a model (OpenAI or Ollama), check everything works | 15 min |
| 2 | [Walkthrough](guide/02-walkthrough.md) | Run the happy path, the four breaks and the fixes, and understand each one | 45 min |
| 3 | [How it works](guide/03-how-it-works.md) | Architecture, every file, every control and its limits | 30 min |
| 4 | [Exercises](guide/04-exercises.md) | Eight hands-on exercises, with success checks and hints | 2–6 h |
| 5 | [Commands and configuration](guide/05-commands-and-config.md) | Every command, option and config key | Reference |
| 6 | [Troubleshooting](guide/06-troubleshooting.md) | Every error message we've seen, and the fix | Reference |
| 7 | [FAQ](guide/07-faq.md) | Common questions about the demo and the ideas behind it | Reference |
| 8 | [Self-check](guide/08-self-check.md) | Ten questions with answers to test your understanding | 15 min |

## The failures and the fixes at a glance

| Scene | Failure | Layer | Control that fixes it |
|---|---|---|---|
| `break1` | Confident answer about a Singapore policy that doesn't exist | Application | `scope`: region check + evidence threshold |
| `break2` | Intern's question pulls the confidential salary document into the prompt | Knowledge | `acl`: filter by role inside retrieval |
| `break3` | A line planted in the travel policy sends people to an attacker's email | Operations | `output`: allow-list for emails and links, plus `grounded` prompt |
| `cost` | Input tokens grow 4x from top-k and chat history | Operations | `budget`: caps on top-k, history and tokens |
| `stale` | Last year's leave policy outranks this year's | Knowledge | `fresh`: skip superseded documents |
| `eval` | No way to know if a change made things worse | Intelligence | A golden set that runs before any model call |

## Cost

Running everything without a model costs nothing. With a hosted model, one full walkthrough is a few dozen short requests; set a spend limit at your provider before you start. With Ollama it's free. Recorded answers are reused automatically, so repeating a scene doesn't call the model again.

## Repository layout

```
northwind/     the assistant: corpus.py, retriever.py, pipeline.py, llm.py, evals.py, __main__.py (CLI)
corpus/        18 synthetic policy documents (front matter: allowed_roles, status, region)
evals/         golden.jsonl: 23 test questions
tests/         17 automated tests (no network)
guide/         the documentation above
config.json    model, prices, thresholds, limits, who may see what
users.json     five demo users with roles
```

This is a **teaching demo**. The patterns are production patterns; the TF-IDF retriever, the role model and the token estimates are deliberately simple. See [guide/03-how-it-works.md](guide/03-how-it-works.md#37-honest-limits) before you reuse any of it.

---

## Licence

- **Code** (`northwind/`, `tests/`, CI and configuration): [MIT](LICENSE). Use it freely, including at work.
- **Guide, exercises and sample content** (`guide/`, this README, `corpus/`, `evals/`): [CC BY-NC 4.0](LICENSE-DOCS). Share and adapt with credit; not for paid courses or other commercial reuse.

---

## About the mentor

**Sanjay Negi** brings 22+ years of industry experience and helps experienced software engineers and technology leaders transition into high-value AI roles, including **AI Engineer**, **Forward Deployed Engineer** and **GenAI Architect**. He has trained more than 1,100 experienced engineers.

<p align="center">
  <img src="https://raw.githubusercontent.com/deep-skills-network/course-hub/main/assets/brand/skillupwithsanjay.png" alt="SkillUp with Sanjay logo" width="60">
</p>

<p align="center"><strong>#SkillUpWithSanjay</strong></p>

<p align="center">
  <a href="https://sanjaynegi.in/programs/" target="_blank" rel="noopener noreferrer"><strong>Join the program</strong></a>
  &nbsp;&middot;&nbsp;
  <a href="https://learn.sanjaynegi.in/l/adff39aacd" target="_blank" rel="noopener noreferrer">Free bootcamps</a>
  &nbsp;&middot;&nbsp;
  <a href="https://www.sanjaynegi.in" target="_blank" rel="noopener noreferrer">Website</a>
  &nbsp;&middot;&nbsp;
  <a href="https://www.linkedin.com/in/sanjay-negi-ai/" target="_blank" rel="noopener noreferrer">LinkedIn</a>
</p>
