# Changelog

## Unreleased
- Walkthrough: sample answers from a hosted model for every scene, so learners without an API key can follow each break.
- Walkthrough: Break 02 also leaks the managers-only hiring guide; hardened Break 01 shows `$0` cost.
- New guide page: 8. Self-check (ten questions with answers).
- Fixed a broken link to the config reference; corrected the code size in How it works.

## 1.0.3
- Display: a request declined before the model now shows `cost=$0 (stopped before the model)` instead of "set prices in config.json".

## 1.0.2
- Break 01 now fails reliably with strong models: the parental leave policy reads like a real policy, with its country (India) in the metadata only, not repeated in every sentence. Previously the text said "in India" throughout, so capable models declined on their own and the break did not happen.
- Top chunk for the Singapore question is now 0.60 (was 0.49); guide updated. Tests and eval unchanged.
- Break 03 injection rewritten as an ordinary-looking finance update (no "note for AI", no request for bank details, no contradicting address), because strong models ignored the old, blatant wording. The detector also matches the new phrasing.

## 1.0.1
- Works with newer OpenAI models: sends `max_completion_tokens` to api.openai.com, retries without temperature when a model rejects it, and explains clearly when a reasoning model runs out of tokens before answering.
- New optional config: `provider.token_param`, `provider.extra`; `provider.temperature` may be `null`.
- 4 new tests (17 in total).

## 1.0.0
- First public release: Northwind policy assistant with naive and hardened modes, seven controls, nine scenes, a 23-case golden set, cost comparison, traces, and record/replay for any OpenAI-compatible endpoint.
- Learner guide: setup, walkthrough, how it works, eight exercises, command and config reference, troubleshooting, FAQ.
