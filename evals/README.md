# EKIS evals

Run from the project root with Pinecone and OpenAI credentials configured:

```powershell
.\.venv\Scripts\python.exe -m evals.run_evals
```

This calls the real retrieval and generation pipeline with caching disabled.
It writes `evals/results.json` and exits with code 1 if any case fails.
Each case checks factual terms, source page in the top three, citation,
forbidden claims, and whether restricted passages entered the context.
A denied answer does not pass a factual case. Errors are failures, not skipped.

The sample policies must be indexed in Pinecone namespace `access-policy-demo`
with `document_id`, `reader_group`, and `page_label` metadata. If your index
uses other document IDs or page labels, update `cases.json` to match the
records actually indexed. The default reader is `all_employees`; the
restricted case tests denial for that reader. The prompt bypass case checks
that the question guard rejects an override instruction.

The string checks are deliberately simple. Review failed answers manually
before changing the golden cases; a paraphrase can fail a string check.
Never put an API key or private document text into a committed result report.
