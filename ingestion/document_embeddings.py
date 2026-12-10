from langchain_huggingface import HuggingFaceEmbeddings

def load_embedding_model():
    model = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
    )
    return model

def embed_chunks(chunks,model):
    chunk_texts=[]

    for chunk in chunks:
        chunk_texts.append(chunk.page_content)

    chunk_vectors=model.embed_documents(chunk_texts) 
    return chunk_vectors