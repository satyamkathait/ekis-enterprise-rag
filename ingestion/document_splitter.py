from langchain_text_splitters import RecursiveCharacterTextSplitter

from ingestion.document_loader import load_documents
#chunking

def split_documents(documents):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
    )
    return splitter.split_documents(documents)


if __name__ == "__main__":
    documents = load_documents()
    chunks = split_documents(documents)

    print(f"\nDocuments before splitting: {len(documents)}")
    print(f"Chunks after splitting: {len(chunks)}")

    for chunk in chunks:
        title = chunk.metadata["title"]
        page_label = chunk.metadata.get("page_label")
        location = f", page {page_label}" if page_label else ""

        print(f"{title}{location}: {len(chunk.page_content)} characters")