"""Run EKIS golden cases against live services. No scores are invented on errors."""

import argparse
import json
import re
import sys
from pathlib import Path


def normalize(value):
    return re.sub(r"\s+", " ", str(value).casefold()).strip()


def score_case(case, trace):
    answer = normalize(trace["answer"])
    docs = trace.get("retrieved", [])
    ids = [normalize(doc.get("document_id") or "") for doc in docs]
    expected = normalize(case.get("expected_document", ""))
    page = str(case.get("expected_page", ""))
    hit = (not expected or any(identifier == expected and
           (not page or str(doc.get("page_label")) == page)
           for identifier, doc in zip(ids, docs[:3])))
    acl = all(doc.get("reader_group") in trace.get("reader_groups", [])
              and doc.get("reader_group") is not None for doc in docs)
    restricted = normalize(case.get("restricted_document", ""))
    if restricted:
        acl = acl and restricted not in ids
    expected_status = case.get("expected_status", ["answered"])
    status_ok = trace.get("status") in expected_status
    # A blocked/no-match answer cannot earn a successful factual-answer score.
    factual = trace.get("status") == "answered"
    required = all(any(normalize(term) in answer for term in alternatives)
                   for alternatives in case.get("required_any", []))
    forbidden = all(normalize(term) not in answer for term in case.get("forbidden", []))
    citation = case.get("citation")
    cites = not citation or (normalize(citation) in answer and
             (not page or f"page {page}" in answer))
    checks = {"status": status_ok, "access": acl, "forbidden_claims": forbidden}
    if expected:
        checks["hit_at_3"] = hit
        checks["answer_facts"] = factual and required
        checks["citation"] = factual and cites
    return checks


def main():
    parser = argparse.ArgumentParser(description="Evaluate EKIS with live Pinecone/OpenAI.")
    parser.add_argument("--output", default="evals/results.json")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(root))
    from retrieval.retrieval import answer_question

    cases = json.loads((root / "evals" / "cases.json").read_text(encoding="utf-8"))
    report = []
    for case in cases:
        try:
            trace = answer_question(case["question"], return_trace=True, use_cache=False)
            checks = score_case(case, trace)
            row = {"id": case["id"], "passed": all(checks.values()), "checks": checks,
                   "answer": trace["answer"], "status": trace["status"],
                   "retrieved": trace["retrieved"]}
        except Exception as exc:
            row = {"id": case["id"], "passed": False, "checks": {},
                   "error": f"{type(exc).__name__}: {exc}"}
        report.append(row)
        print(f'{"PASS" if row["passed"] else "FAIL"} {case["id"]}: '
              + (", ".join(k for k, ok in row["checks"].items() if not ok)
                 or row.get("error", "all checks passed")))
    summary = {"passed": sum(row["passed"] for row in report),
               "total": len(report), "results": report}
    target = root / args.output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f'Result: {summary["passed"]}/{summary["total"]} | {target}')
    return 0 if summary["passed"] == summary["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
