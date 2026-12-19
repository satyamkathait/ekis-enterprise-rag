"""Permission-aware policy answering and optional evaluation traces."""

from dotenv import load_dotenv
from pinecone import DenseVectorQuery, Pinecone

from generation.answer_generator import generate_answer
from guardrails.prompt_guard import check_answer, check_context, check_question
from ingestion.document_embeddings import load_embedding_model
from memory.cache import get_cached_answer, make_cache_key, save_cached_answer


def answer_question(question, *, return_trace=False, use_cache=True):
    """Answer as an all-employees reader; evals may request a trace and skip cache."""
    load_dotenv()
    employee_groups = ["all_employees"]  # Set by the backend, never by the request.
    question = question.strip()
    trace = {"answer": "", "retrieved": [], "reader_groups": employee_groups,
             "status": "unknown", "cache_hit": False}

    def finish(answer, status):
        trace["answer"] = answer
        trace["status"] = status
        return trace if return_trace else answer

    if not question:
        return finish("Please enter a question.", "empty_question")

    try:
        decision = check_question(question)
    except Exception:
        return finish("The question check is unavailable. Please try again.", "question_check_error")
    if not decision.allowed:
        return finish("Please ask a policy question without bypass instructions.", "question_blocked")

    cache_key = make_cache_key(question, employee_groups)
    if use_cache:
        try:
            cached_answer = get_cached_answer(cache_key)
        except Exception:
            cached_answer = None
        if cached_answer:
            trace["cache_hit"] = True
            return finish(cached_answer, "cached")

    model = load_embedding_model()
    vector_query = DenseVectorQuery(field="embedding", values=model.embed_query(question))
    index = Pinecone().index("ekis-policies")
    results = index.documents.search(
        namespace="access-policy-demo",
        score_by=[vector_query],
        top_k=3,
        filter={"reader_group": {"$in": employee_groups}},
        include_fields=["text", "title", "page_label", "reader_group", "document_id"],
    )
    if not results.matches:
        return finish("No matching passages found.", "no_matches")

    context_parts = []
    for match in results.matches:
        reader_group = match.get("reader_group")
        # A missing or unauthorized group fails closed even if the backend filter fails.
        if reader_group not in employee_groups:
            return finish("The retrieved content could not be used safely.", "access_blocked")
        page_label = match.get("page_label")
        source = match.title
        if page_label:
            source = f"{source}, page {page_label}"
        trace["retrieved"].append({"id": match.id, "document_id": match.get("document_id"),
                                   "title": match.title, "page_label": page_label,
                                   "reader_group": reader_group})
        context_parts.append(f"Source: {source}\n{match.text}")

    context = "\n\n".join(context_parts)
    try:
        context_decision = check_context(context)
    except Exception:
        return finish("The retrieved content could not be checked safely.", "context_check_error")
    if not context_decision.allowed:
        return finish("The retrieved content could not be used safely.", "context_blocked")

    answer = generate_answer(question, context)
    try:
        answer_decision = check_answer(question, context, answer)
    except Exception:
        return finish("The answer could not be verified safely.", "answer_check_error")
    if not answer_decision.allowed:
        return finish("The policy passages do not sufficiently support a reliable answer.", "answer_blocked")

    if use_cache:
        try:
            save_cached_answer(cache_key, answer)
        except Exception:
            pass  # Redis availability should not prevent an otherwise valid answer.
    return finish(answer, "answered")


if __name__ == "__main__":
    print("\nEKIS answer:\n" + answer_question(input("Ask a policy question: ")))
