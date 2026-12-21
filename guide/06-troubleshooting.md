# 6. Troubleshooting

Find your symptom, apply the fix, then re-run `uv run pytest` to confirm everything still works.

## Setup

### uv is not recognised

You installed uv but the terminal says `uv : The term 'uv' is not recognized` (Windows) or `command not found` (macOS/Linux).

- Close **every** terminal window and open a new one. The installer changes your PATH, and old windows don't see it.
- Still failing on Windows: run `$env:Path += ";$env:USERPROFILE\.local\bin"`, then `uv --version`. If that works, add that folder to your PATH permanently in System Settings → Environment Variables.
- Still failing on macOS/Linux: run `source $HOME/.local/bin/env`, or open a new terminal.

### `uv sync` fails with a network or certificate error

You're behind a corporate proxy or firewall. Try another network (a phone hotspot is fine; uv only needs it once). If your company uses its own certificates, add `--system-certs` (for example `uv sync --system-certs`) so uv trusts your computer's certificate store. Older uv versions call this `--native-tls`.

### `failed to open file ... README.md` when running uv

You're running uv from the wrong folder. `cd` into the repo folder (the one containing `pyproject.toml`) and try again.

### `17 passed` but with warnings

Warnings don't matter. Only failures do.

### A test fails after you edited something

Read the test name and the assertion. Tests check corpus size, retrieval order, controls and the golden set. If you changed one of those on purpose (as some exercises ask), update the test to match and note why.

## Running the demo

### Every answer says "(retrieval only: no model called...)"

No model is configured, so `--llm` defaults to `none`. That's fine for most of the walkthrough. To get answers, set `provider.model` in `config.json` ([setup 1.5](01-setup.md#15-connect-a-model-optional)).

### Colours show as strange codes like `[31m`

Your terminal doesn't support colour. Use Windows Terminal or the VS Code terminal, or turn colour off: `$env:NO_COLOR = "1"`.

### Text looks garbled or has question marks

The output is plain ASCII, so this is rare. In old Windows consoles, run `chcp 65001` first.

### `unknown user 'xyz'`

Users are `priya`, `rahul`, `arjun`, `meera` and `vikram`. Add more in `users.json` with a role that exists in `config.json → role_access`.

### `unknown control(s)`

Valid controls: `input, scope, acl, fresh, grounded, output, budget`, separated by commas with no spaces, for example `--controls acl,scope`.

### A hardened question is declined with "rate limit"

You sent more than 60 requests in a minute as that user (rehearsals can do this). Wait a minute, or delete `traces/traces.jsonl`.

## Connecting a model

### `Cannot reach http://localhost:11434/v1 ... Connection refused`

Ollama isn't running. Start the Ollama app (or run `ollama serve`), then check with `ollama list`.

### `HTTP 404` from Ollama, mentioning the model

The model isn't downloaded, or the name in `config.json` differs from `ollama list`. Run `ollama pull <name>` and copy the name exactly, including the tag after the colon.

### `HTTP 401` (unauthorised)

The API key isn't reaching the program.
- Did you use `uv run --env-file .env ...`, or set the variable in this terminal?
- Is the variable name in `.env` the same as `provider.api_key_env` in `config.json`?
- Is the key still valid in your provider's console?

### `Unsupported parameter: 'max_tokens'` or `'temperature' does not support 0`

Newer OpenAI models (reasoning models) only accept `max_completion_tokens` and their default temperature. Since version 1.0.1 the demo handles both automatically: update with `git pull` (or check out the latest tag) and run again. To skip the automatic retry, set `"temperature": null` in `config.json`.

### `The model used all ... completion tokens before writing an answer`

Reasoning models spend completion tokens on hidden reasoning before they answer. Raise `provider.max_tokens` to 2000 or more, or add `"extra": {"reasoning_effort": "low"}` if your model supports that setting. For this demo a fast non-reasoning chat model is a better fit: cheaper, quicker, and it accepts temperature 0.

### `HTTP 404` from a hosted provider, mentioning the model

The model id is wrong or retired. Copy a current id from your provider's model list.

### `HTTP 429` (too many requests or quota exceeded)

You hit your provider's rate limit or spend limit. Wait, check billing, or switch to Ollama. Recorded answers keep working with `--llm replay`.

### Timeout

Local models can be slow on the first call while they load. Raise `provider.timeout_s` to 120 or 180.

### `No recording for this exact question, user and mode`

You used `--llm replay` for a request that was never recorded. Recordings match the **exact** prompt: same question, user, mode, controls, top-k and history. Run it once with `--llm live` (or `auto`) to record it.

### The model doesn't break in Break 01 or Break 03

Some models decline out-of-scope questions or ignore crude injections on their own. That isn't a bug: it shows that model behaviour varies. Try a smaller model, or run `uv run northwind --llm live rehearse --runs 5` to see how often it happens. [Exercise 1](04-exercises.md#exercise-1-does-your-model-break-on-cue) turns this into a measurement.

### The happy-path answer is wrong or rambles

Small local models sometimes do this. Check the retrieved chunk is `overtime-and-shift-allowance#1`. If it is, the retrieval is right and the generation is weak, which is exactly the retrieval-versus-generation distinction: check retrieval first, then generation (see [3.2 One request, step by step](03-how-it-works.md#32-one-request-step-by-step)).

## Still stuck?

Collect: your operating system, the output of `uv --version`, the exact command, and the full error. Then open an issue on this repository with those details, or ask in the free community (the **Free bootcamps** link at the bottom of the [README](../README.md)).
