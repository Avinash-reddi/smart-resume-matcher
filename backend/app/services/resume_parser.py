from threading import Lock

import pymupdf
from fastapi import HTTPException

from backend.app.services.text_cleaner import clean_text

MAX_BYTES = 10 * 1024 * 1024
# PyMuPDF does not support concurrent document operations in different threads.
PDF_LOCK = Lock()


def read_resume(file):
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported.")
    content = file.file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "Please upload a PDF smaller than 10 MB.")
    if not content:
        raise HTTPException(422, "The PDF is empty.")
    try:
        with PDF_LOCK, pymupdf.open(stream=content) as doc:
            if not doc.is_pdf:
                raise HTTPException(422, "Please upload a valid PDF.")
            if doc.needs_pass:
                raise HTTPException(422, "Unlock the PDF before uploading it.")
            if len(doc) > 60:
                raise HTTPException(413, "Please upload a resume of up to 60 pages.")
            text = clean_text("\n".join(page.get_text(sort=True) for page in doc))
    except (pymupdf.FileDataError, RuntimeError, ValueError) as exc:
        raise HTTPException(422, "The PDF could not be read. Try exporting it again.") from exc
    if not any(char.isalnum() for char in text):
        raise HTTPException(
            422, "No readable text found. Upload a text-based PDF or apply OCR first."
        )
    return text
