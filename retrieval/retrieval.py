from dotenv import load_dotenv
from pinecone import DenseVectorQuery, Pinecone
from guardrails.prompt_guard import check_answer, check_context, check_question
from generation.answer_generator import generate_answer
from ingestion.document_embeddings import load_embedding_model

from memory.cache import (
    make_cache_key,
    get_cached_answer,
    save_cached_answer,
)

def answer_question(question):
    load_dotenv()
    decision = check_question(question)

    if not decision.allowed:
        return "Please ask a policy question without bypass instructions."

    employee_groups = ["all_employees"]
    question = question.strip()
    if not question:
        return "Please enter a question."
     
    
#guardrail1
    try:
        decision = check_question(question)
    except Exception:
        print("The question check is unavailable. Please try again.")
        return

    if not decision.allowed:
        print("Please ask a policy question without instructions to bypass rules.")
        return
    # Convert the employee's question into a vector.
    model = load_embedding_model()
    question_vector = model.embed_query(question)

    # Open the Pinecone index that holds the policy chunks.
    pinecone_client = Pinecone()
    index = pinecone_client.index("ekis-policies")

    # Find the three closest policy passages, excluding the test document.
    vector_query = DenseVectorQuery(
        field="embedding",
        values=question_vector,
    )
    employee_groups = ["all_employees"]

    cache_key = make_cache_key(
        question,
        employee_groups,
    )

    cached_answer = get_cached_answer(cache_key)

    if cached_answer:
        print("Cache hit")
        return cached_answer

    print("Cache miss")



    results = index.documents.search(
         namespace="access-policy-demo",
        score_by=[vector_query],
        top_k=3,
        filter={"reader_group": {"$in": employee_groups}},
        include_fields=["text", "title", "page_label"],
    )

    if not results.matches:
        return "No matching passages found."

    # Keep each passage together with its source for the LLM.
    context_parts = []

    for match in results.matches:
        source = match.title
        print(f"Retrieved: {match.id} | {match.title}")
        page_label = match.get("page_label")

        if page_label:
            source = f"{source}, page {page_label}"

        passage = f"Source: {source}\n{match.text}"
        context_parts.append(passage)

    context = "\n\n".join(context_parts)
    try: #guardrail2
        context_decision = check_context(context)
    except Exception:
        return "The retrieved content could not be checked safely."

    if not context_decision.allowed:
        return "The retrieved content could not be used safely."

    

    # Return the answer to whoever called this function.
    answer = generate_answer(question, context)
#guardrail 3
    try:
        answer_decision = check_answer(question, context, answer)
    except Exception:
        return "The answer could not be verified safely."

    if not answer_decision.allowed:
        return "The policy passages do not sufficiently support a reliable answer."

    save_cached_answer(
        cache_key,
        answer,
    )

    return answer


if __name__ == "__main__":
    question = input("Ask a policy question: ")
    answer = answer_question(question)
    print("\nEKIS answer:")
    print(answer)