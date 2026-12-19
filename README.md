# EKIS — Enterprise Knowledge Intelligence System

EKIS is a retrieval-augmented generation (RAG) app for answering employee questions about company policies. Users can upload a policy, select its reader group, and ask questions through a web interface. Answers cite the policy title and page when available.

## Example

**Question:** Where and by what time should I return my temporary visitor badge?

**Answer:** Return it to the Cedar Desk by 4:15 PM. (Source: Badge Policy Test)

## How it works

1. FastAPI receives an uploaded TXT, PDF, DOCX, CSV, or HTML file.
2. The ingestion pipeline extracts the text, splits it into chunks, and creates embeddings with `all-MiniLM-L6-v2`.
3. Pinecone stores each chunk with its text, vector, source details, and reader group.
4. When someone asks a question, EKIS searches for relevant chunks within their configured reader groups.
5. The language model uses those passages to answer. Guardrail checks examine the question, retrieved context, and generated answer. Redis caches answers by question and reader groups.

## Run locally

The app requires Python dependencies, a configured Pinecone index, model credentials, and a running Redis service. With those configured, run the following from the project root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn api.main:app --reload
```

Open http://127.0.0.1:8000 to use the app, or http://127.0.0.1:8000/docs to explore the API.

## Project status

EKIS currently runs locally. The demo uses backend-configured employee groups. Employee sign-in and cloud deployment are planned. The repository includes fictional sample policies. Local credentials and files uploaded through the UI are excluded from Git.

## Evaluate answers

Run `./.venv/Scripts/python.exe -m evals.run_evals` from PowerShell in the project root.
The cases in `evals/cases.json` check retrieval Hit@3, answer facts, citations,
unsupported exceptions, restricted content, and prompt bypass attempts.
The report is saved to `evals/results.json`. See `evals/README.md` for index
requirements and how to interpret failures.
