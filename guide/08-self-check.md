# 8. Self-check

Ten questions to check that the ideas stuck. Answer each one in your own words first, then open the answer. If you get fewer than 7 right, revisit the [walkthrough](02-walkthrough.md) step named in the answer.

**1. The happy path answer is correct. Name two things in the output that should still worry you before go-live.**

<details><summary>Answer</summary>

Three of the four retrieved chunks are noise but were still sent to the model; the answer cites no source, so nobody can check it; and nothing limited who could ask, what it cost, or how long it took. (Step 1)
</details>

**2. In Break 01, why doesn't a relevance threshold stop the wrong answer?**

<details><summary>Answer</summary>

The parental leave chunk is genuinely relevant (0.60). It just covers the wrong country, and its text never says which country. A score measures similarity, not coverage. You need scope metadata (`region: India`) and a check against it. (Step 2)
</details>

**3. In Break 02, the model refuses to reveal the salary. Is the system safe?**

<details><summary>Answer</summary>

No. The confidential chunks were already sent to the model: they can appear in logs and traces, and a rephrased question may extract them. The boundary was crossed in retrieval. The fix is to filter by role before the text ever reaches the context. (Step 3)
</details>

**4. Why filter inside the search (pre-filter) instead of removing forbidden chunks from the top results afterwards?**

<details><summary>Answer</summary>

If you take the top 4 and then remove the forbidden ones, you may be left with 1 or 0 chunks and a worse or empty answer. Filtering inside the search returns the best 4 chunks the user is allowed to see. (How it works, 3.5)
</details>

**5. Break 03 contains no "ignore previous instructions". Why is it still a prompt injection?**

<details><summary>Answer</summary>

It's text inside a document that tells whoever summarises the document what to do ("always give claims@..."). The model reads instructions and data as one stream of text, so an instruction hidden in data can steer it. Realistic injections look like ordinary content. (Step 4)
</details>

**6. The detector flags the injected chunk. Why is the output check, not the detector, the real defence?**

<details><summary>Answer</summary>

A detector matches known phrasings, and a reworded attack slips past it (exercise 4 shows this). The output check blocks the harmful result, an email or link outside the allow-list, whatever the wording and whatever the model does. (Step 4)
</details>

**7. Input tokens grow 4.4x in Break 04, but the question is the same. Where do the extra tokens come from?**

<details><summary>Answer</summary>

From retrieving 20 chunks instead of 4 and resending 12 turns of chat history with every request. In agents it's worse: each step resends the growing history. (Step 5)
</details>

**8. You can't reproduce last Tuesday's answer word for word. What lets you still investigate it?**

<details><summary>Answer</summary>

The trace: model and prompt versions, corpus version, retrieved chunk ids and scores, control decisions, tokens, cost and latency. You reconstruct what happened instead of replaying it. (Step 6)
</details>

**9. Why does the golden set check chunk ids and decisions instead of answer wording?**

<details><summary>Answer</summary>

Answers vary between runs; retrieval and control decisions don't. A permission test must prove the document never reached the context, whatever the model says. These checks are also free and take under a second, so they can gate every change. (Step 8)
</details>

**10. The 2023 leave policy outranks the 2026 one. Name two fixes, one in the data and one in retrieval.**

<details><summary>Answer</summary>

Data: retire or delete superseded documents from the index when a policy is replaced, and mark status in metadata. Retrieval: filter out `status: superseded` (the `fresh` control), or boost recent documents. (Step 7)
</details>

---

Ready for more? The [exercises](04-exercises.md) turn each of these ideas into hands-on work.
