# 1. Setup

By the end of this page the demo runs on your machine, the tests pass, and (optionally) a model answers questions. Commands are shown for **Windows PowerShell**; macOS and Linux differences are noted.

## 1.1 What you need

| Need | Why | Check |
|---|---|---|
| Git | To download the repo. Or use GitHub's **Code → Download ZIP** and unzip it | `git --version` |
| uv | Installs Python 3.12 and this project's tools | `uv --version` |
| A model (optional) | To see generated answers. Everything else works without one | — |
| About 200 MB of disk | Python and the virtual environment | — |

You don't need Python installed already. uv downloads the version pinned in `.python-version`.

## 1.2 Install uv

Windows PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

macOS or Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Close and reopen your terminal**, then run `uv --version`. If it says "not recognised", see [Troubleshooting](06-troubleshooting.md#uv-is-not-recognised).

## 1.3 Download and set up

```powershell
git clone https://github.com/deep-skills-network/masterclass-why-ai-demos-fail.git
cd masterclass-why-ai-demos-fail
uv sync
```

`uv sync` creates a `.venv` folder with Python 3.12, this project, and pytest (the only development dependency). The assistant itself uses only Python's standard library. You never need to activate the virtual environment: put `uv run` in front of every command.

## 1.4 Check it works

```powershell
uv run pytest
```

Expected last line: `17 passed`. Then:

```powershell
uv run northwind docs
```

Expected: a list of 18 documents. Four are marked **CONFIDENTIAL** and one **SUPERSEDED**.

```powershell
uv run northwind eval
```

Expected: a table ending `TOTAL  14/23  23/23`. Naive mode passes 14 of 23 checks; hardened mode passes all 23.

If all three look like this, the demo is working. Without a model, every answer reads *"(retrieval only: no model called...)"*. That's expected, and enough for most of the walkthrough.

## 1.5 Connect a model (optional)

The assistant talks to any **OpenAI-compatible** chat endpoint. Pick one option. The settings live in `config.json` under `"provider"`.

### Option A: Ollama (free, runs on your laptop, works offline)

1. Install Ollama from [ollama.com](https://ollama.com) and start it.
2. Download a model. Any chat model works; an 8-billion-parameter model runs on most 16 GB laptops:
   ```powershell
   ollama pull llama3.1:8b
   ```
3. Edit `config.json`:
   ```json
   "provider": {
     "base_url": "http://localhost:11434/v1",
     "api_key_env": "",
     "model": "llama3.1:8b",
     "temperature": 0.0,
     "max_tokens": 400,
     "timeout_s": 120
   }
   ```
4. Test it: `uv run northwind --llm live scene happy`. The answer should mention INR 300.

Local models are slower (5–30 seconds per answer on a laptop) and follow the planted instruction in Break 03 more often than large hosted models.

### Option B: OpenAI or another hosted provider

1. Create an API key in your provider's console and **set a monthly spend limit** there.
2. Put the key in a file called `.env` in this folder (it's git-ignored, so it won't be committed):
   ```powershell
   Copy-Item .env.example .env
   notepad .env        # replace the placeholder with your key, save
   ```
   On macOS or Linux use `cp .env.example .env` and any editor.
3. Edit `config.json`. Use a **dated, pinned model ID** from your provider's model list, not a moving alias like "latest":
   ```json
   "provider": {
     "base_url": "https://api.openai.com/v1",
     "api_key_env": "OPENAI_API_KEY",
     "model": "<pinned model id from your provider>",
     ...
   }
   ```
   For another OpenAI-compatible provider, change `base_url` and the name in `api_key_env`.
   Reasoning models (they reject temperature 0) also need `"temperature": null` and `"max_tokens": 2000`. A fast non-reasoning chat model suits this demo better.
4. Optional: copy that model's prices (US dollars per million input and output tokens) from the provider's pricing page into `"prices"`, with today's date in `checked_on`. The demo then shows a cost for every request.
5. Test it, loading the key from `.env`:
   ```powershell
   uv run --env-file .env northwind --llm live scene happy
   ```

Put `--env-file .env` after `uv run` in every command, or set the variable for the session instead: `$env:OPENAI_API_KEY = "sk-..."` (PowerShell) or `export OPENAI_API_KEY=sk-...` (macOS/Linux).

**Never put a key in `config.json`**. That file is committed.

## 1.6 How model calls are reused

Every live answer is saved in `recordings/<model>.json`. The `--llm` option controls this:

| `--llm` | Calls the model? | Use it when |
|---|---|---|
| `auto` (default once a model is set) | Only if this exact request wasn't recorded before | Normal use. Repeats are free and instant |
| `live` | Always, and records the answer | You want a fresh answer, or are comparing runs |
| `replay` | Never. Recorded answers only | You're offline, or want identical output every time |
| `none` (default until a model is set) | Never. Retrieval and controls only | You only care about retrieval, or have no model |

`--llm` goes **before** the command: `uv run northwind --llm replay scene break3`.

## 1.7 Updating

```powershell
git pull
uv sync
uv run pytest
```

Next: [2. Walkthrough](02-walkthrough.md).
