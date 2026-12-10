from dotenv import load_dotenv
from pinecone import Pinecone
from pathlib import Path
from guardrails.access_policy import get_reader_group
from ingestion.document_loader import load_documents
from ingestion.document_splitter import split_documents
from ingestion.document_embeddings import load_embedding_model, embed_chunks


if __name__ == "__main__":
    load_dotenv()
    pinecone_client = Pinecone()
    index = pinecone_client.index("ekis-policies")

    documents = load_documents()
    chunks = split_documents(documents)

    model = load_embedding_model()
    chunk_vectors = embed_chunks(chunks, model)

    records = []

    for position in range(len(chunks)):
        chunk = chunks[position]
        filename=Path(chunk.metadata["source"]).name
        reader_group=get_reader_group(filename)
        if reader_group is None:
            continue
        vector = chunk_vectors[position]

        record = {
            "_id": f"chunk-{position + 1}",
            "embedding": vector,
            "text": chunk.page_content,
            "title": chunk.metadata["title"],
            "document_id": chunk.metadata["document_id"],
            "department": chunk.metadata["department"],
            "reader_group": reader_group,
        }

        if "page_label" in chunk.metadata:
            record["page_label"] = chunk.metadata["page_label"]

        records.append(record)

    result = index.documents.upsert(
        namespace="access-policy-demo",
        documents=records,
    )

    print("Records saved:", result.upserted_count)