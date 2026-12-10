from pathlib import Path

from dotenv import load_dotenv
from langchain_community.document_loaders import (
    BSHTMLLoader,
    CSVLoader,
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pinecone import Pinecone

from ingestion.document_embeddings import load_embedding_model, embed_chunks


def choose_loader(file_path):
    extension = file_path.suffix.lower()

    if extension == ".txt":
        return TextLoader(str(file_path), encoding="utf-8")

    if extension == ".pdf":
        return PyPDFLoader(str(file_path))

    if extension == ".docx":
        return Docx2txtLoader(str(file_path))

    if extension == ".csv":
        return CSVLoader(str(file_path), encoding="utf-8")

    if extension in {".html", ".htm"}:
        return BSHTMLLoader(
            str(file_path),
            open_encoding="utf-8",
        )

    raise ValueError(f"Unsupported file type: {extension}")


def index_uploaded_file(file_path, reader_group, upload_id):
    load_dotenv()

    file_path = Path(file_path)
    loader = choose_loader(file_path)
    documents = loader.load()

    clean_documents = []

    for document in documents:
        cleaned_text = document.page_content.strip()

        if not cleaned_text:
            continue

        document.page_content = cleaned_text

        document.metadata.update(
            {
                "document_id": upload_id,
                "title": file_path.stem.replace("_", " ").title(),
                "original_filename": file_path.name,
                "company": "Nexora Technologies",
                "document_type": "uploaded_policy",
                "version": 1,
                "status": "active",
                "reader_group": reader_group,
            }
        )

        clean_documents.append(document)

    if not clean_documents:
        raise ValueError("The uploaded file contains no usable text.")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
    )

    chunks = splitter.split_documents(clean_documents)

    model = load_embedding_model()
    chunk_vectors = embed_chunks(chunks, model)

    records = []

    for position in range(len(chunks)):
        chunk = chunks[position]
        vector = chunk_vectors[position]

        record = {
            "_id": f"{upload_id}-chunk-{position + 1}",
            "embedding": vector,
            "text": chunk.page_content,
            "title": chunk.metadata["title"],
            "document_id": chunk.metadata["document_id"],
            "original_filename": chunk.metadata["original_filename"],
            "reader_group": chunk.metadata["reader_group"],
        }

        if "page_label" in chunk.metadata:
            record["page_label"] = chunk.metadata["page_label"]

        records.append(record)

    pinecone_client = Pinecone()
    index = pinecone_client.index("ekis-policies")

    result = index.documents.upsert(
        namespace="access-policy-demo",
        documents=records,
    )

    return result.upserted_count