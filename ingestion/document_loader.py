
from pathlib import Path
from langchain_community.document_loaders import  (
    BSHTMLLoader,
    CSVLoader,
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
)


# STEP 1: Locate the data directory

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


# STEP 2: Create a reusable document loading function

def load_documents():
    all_documents = []

   # in this loop we make a variable file_path go to each file one by and check if its a file or folder if its folder it is skipped
    for file_path in sorted(DATA_DIR.iterdir()):
        if not file_path.is_file():
            continue

        # CHANGED 3: Choose a loader using the lowercase extension. here we loaded every document that can be pushed in data
        extension = file_path.suffix.lower()

        if extension == ".txt":
            loader = TextLoader(str(file_path), encoding="utf-8")
        elif extension == ".pdf":
            loader = PyPDFLoader(str(file_path))
        elif extension == ".docx":
            loader = Docx2txtLoader(str(file_path))
        elif extension == ".csv":
            loader = CSVLoader(str(file_path), encoding="utf-8")
        elif extension in {".html", ".htm"}:
            loader = BSHTMLLoader(str(file_path), open_encoding="utf-8")
        else:
            continue

  #Handle parsing failures Solution — Per-file error handling. Catch the error while loading that file, report which file failed, and continue with the next file.
        try:
         current_documents = loader.load()
        except Exception as error:
            print(f"FAILED to load {file_path.name}: {error}")
            continue

        # Assign metadata to each Document object ... metadata gives context to rag about the text it retreives
        #during retrival it helps decide which file is eligable
        #after retrival it helps show where the answer came from
        # solves loss of document context and is called metadata enrichment
        
        document_id = file_path.stem
        department = document_id.split("_")[0]
        title = document_id.replace("_", " ").title()

        for doc in current_documents:                 # we used this loop is one of the pages is blank we can skip it while retrieving (empty-document filtering)
            cleaned_text = doc.page_content.strip()

            if not cleaned_text:
                print(f"SKIPPED blank: {file_path.name}")
                continue

            doc.page_content = cleaned_text
            doc.metadata.update(
                {
                    "document_id": document_id,
                    "department": department,
                    "title": title,
                    "company": "Nexora Technologies",
                    "document_type": "policy",
                    "version": 1,
                    "status": "active",
                }
            )

            all_documents.append(doc)
            print(f"KEPT: {file_path.name}")
            #Problem — Losing the exact source of an answer.
            #Preserve page metadata through ingestion
            print(f"KEPT: {file_path.name}")
            print(f"Metadata: {doc.metadata}")
            if extension == ".pdf":
                print(f"PDF metadata: {doc.metadata}")

    return all_documents



# STEP 3: Test our document loading pipeline

if __name__ == "__main__":

    processed_documents = load_documents()

    # Print total number of documents
    print("Total documents:", len(processed_documents))

    # Display each document's metadata and content
    for doc in processed_documents:

        print("\n" + "=" * 50)

        print("Metadata:")
        print(doc.metadata)

        print("\nContent:")
        print(doc.page_content)
