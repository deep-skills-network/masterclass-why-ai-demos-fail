# Conventions for Claude sessions in this repo

Follow the org conventions in [`course-hub/CLAUDE.md`](https://github.com/deep-skills-network/course-hub/blob/main/CLAUDE.md). Additionally:

- **This repo is public.** Never add exercise solutions, mentor or presenter notes, audience or sales material, prices, dates, learner data or secrets. Mentor material lives in the private `masterclass-mentor-kit` repo.
- The assistant must stay **standard library only** (`dependencies = []` in `pyproject.toml`). Development tools go in the `dev` dependency group.
- Every change keeps `uv run pytest` green and `uv run northwind eval` at naive 14/23, hardened 23/23, unless the golden set itself changes. Then update the guide numbers in the same pull request.
- If you change scenes, scores, the threshold or the corpus, update `guide/` (walkthrough numbers, config reference, scene table) in the same pull request.
- Model ids in examples are placeholders or open local models; never hard-code a hosted model alias.
- Never commit to `main`: branch `<type>/<short-slug>` and open a pull request.
