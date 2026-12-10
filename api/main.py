from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from ingestion.upload_indexer import index_uploaded_file
from retrieval.retrieval import answer_question


app = FastAPI(title="EKIS API")


BASE_DIR = Path(__file__).resolve().parent.parent
UI_FILE = BASE_DIR / "ui" / "index.html"
UPLOAD_DIR = BASE_DIR / "data" / "uploads"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


ALLOWED_EXTENSIONS = {
    ".txt",
    ".pdf",
    ".docx",
    ".csv",
    ".html",
    ".htm",
}


class QuestionRequest(BaseModel):
    question: str


@app.get("/")
def show_ui():
    return FileResponse(UI_FILE)


@app.post("/ask")
def ask_question(request: QuestionRequest):
    answer = answer_question(request.question)

    return {
        "question": request.question,
        "answer": answer,
    }


@app.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    reader_group: str = Form(...),
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Please select a file.",
        )

    original_filename = Path(file.filename).name
    extension = Path(original_filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="This file type is not supported.",
        )

    upload_id = uuid4().hex[:12]

    saved_path = UPLOAD_DIR / f"{upload_id}_{original_filename}"

    file_bytes = await file.read()
    saved_path.write_bytes(file_bytes)

    try:
        chunks_saved = index_uploaded_file(
            file_path=saved_path,
            reader_group=reader_group,
            upload_id=upload_id,
        )

    except ValueError as error:
        saved_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception as error:
        saved_path.unlink(missing_ok=True)

        print(f"Upload indexing error: {error}")

        raise HTTPException(
            status_code=500,
            detail="The file could not be indexed.",
        )

    return {
        "message": f"{original_filename} uploaded successfully.",
        "filename": original_filename,
        "reader_group": reader_group,
        "chunks_saved": chunks_saved,
    }