"""Local, extractive document search. No LLM or external document transfer."""
import io
import math
import re
import time
import uuid
import os
import logging
from typing import Literal
from collections import Counter
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pypdf import PdfReader
import semantic
import generation

app = FastAPI(title="Source — Document Assistant")
MAX_BYTES = 10 * 1024 * 1024
documents = {}
STOP = {"და", "რა", "არის", "როგორ", "რომ", "the", "a", "is", "what", "how", "of", "to", "in", "and"}


def tokens(text):
    return [t for t in re.findall(r"[^\W_]+", text.lower(), re.UNICODE) if len(t) > 1 and t not in STOP]


def chunks_from_pages(pages):
    chunks = []
    for page_number, page in enumerate(pages, 1):
        words = page.split()
        for start in range(0, len(words), 45):
            text = " ".join(words[start:start + 60])
            if text:
                chunks.append({"page": page_number, "text": text, "counts": Counter(tokens(text))})
    return chunks


def retrieve(question, chunks):
    query = set(tokens(question))
    if not query:
        return []
    scored = []
    for chunk in chunks:
        matched = query & chunk["counts"].keys()
        if not matched:
            continue
        score = sum((1 + math.log(chunk["counts"][t])) *
                    (1 + math.log((len(chunks) + 1) / (1 + sum(t in c["counts"] for c in chunks))))
                    for t in matched)
        scored.append((score, chunk))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [{"page": c["page"], "text": c["text"]} for _, c in scored[:3]]


@app.post("/api/documents")
async def upload(file: UploadFile):
    name = Path(file.filename or "document").name
    suffix = Path(name).suffix.lower()
    if suffix not in {".pdf", ".txt"}:
        raise HTTPException(400, "ატვირთე PDF ან UTF-8 ტექსტური ფაილი.")
    raw = await file.read(MAX_BYTES + 1)
    await file.close()
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "ფაილი 10 MB-ზე ნაკლები უნდა იყოს.")
    try:
        if suffix == ".pdf":
            if not raw.startswith(b"%PDF-"):
                raise ValueError("Invalid PDF")
            reader = PdfReader(io.BytesIO(raw))
            if reader.is_encrypted or len(reader.pages) > 200:
                raise ValueError("Encrypted PDF or too many pages")
            pages = [page.extract_text() or "" for page in reader.pages]
        else:
            pages = [raw.decode("utf-8-sig")]
    except Exception:
        raise HTTPException(400, "ფაილი ვერ წავიკითხე. გამოიყენე UTF-8 TXT ან დაუშიფრავი PDF (მაქს. 200 გვერდი).")
    chunks = chunks_from_pages(pages)
    if not chunks:
        raise HTTPException(400, "ტექსტი ვერ მოიძებნა. სკანირებული PDF-ისთვის ჯერ OCR დაგჭირდება.")
    if len(chunks) > 1000:
        raise HTTPException(413, "დოკუმენტი ძალიან დიდია. გამოიყენე უფრო მოკლე ტექსტი (მაქს. 1000 ფრაგმენტი).")
    now = time.time()
    for key in list(documents):
        if now - documents[key]["created"] > 3600:
            del documents[key]
    if len(documents) >= 10:
        raise HTTPException(429, "ერთდროულად მაქსიმუმ 10 დოკუმენტი. წაშალე წინა დოკუმენტი.")
    identifier = str(uuid.uuid4())
    documents[identifier] = {"name": name, "chunks": chunks, "created": now, "vectors": None}
    return {"id": identifier, "name": name, "pages": len(pages), "chunks": len(chunks)}


class Question(BaseModel):
    document_id: str
    question: str = Field(min_length=1, max_length=1000)
    mode: Literal['keyword', 'semantic'] = 'keyword'
    generate_answer: bool = False


@app.get('/api/status')
def status():
    return {'semantic_ready': semantic.available(), 'generation_configured': bool(generation.model_name()),
            'model': 'multilingual-e5-small (int8)', 'generation_model': generation.model_name() or None}


@app.post("/api/ask")
def ask(body: Question):
    doc = documents.get(body.document_id)
    if not doc or time.time() - doc["created"] > 3600:
        raise HTTPException(404, "დოკუმენტის სესია დასრულდა. ატვირთე ხელახლა.")
    if not body.question.strip():
        raise HTTPException(400, "ჩაწერე შეკითხვა.")
    if body.mode == 'semantic':
        if not semantic.available():
            raise HTTPException(503, "სემანტიკური ძებნის მოდელი ჯერ არ არის ჩამოტვირთული.")
        try:
            if doc.get('vectors') is None:
                doc['vectors'] = semantic.encoder().encode([c['text'] for c in doc['chunks']], 'passage: ')
            sources = semantic.search(body.question, doc['chunks'], doc['vectors'], float(os.getenv('SEMANTIC_THRESHOLD', '0.80')))
        except Exception:
            logging.exception('Semantic retrieval failed')
            raise HTTPException(503, "სემანტიკური ძებნა ვერ შესრულდა. სცადე სიტყვებით ძებნა.")
    else:
        sources = retrieve(body.question, doc["chunks"])
    result = {"found": bool(sources), "sources": sources, 'mode': body.mode,
            "message": "მოიძებნა ტექსტურად დაკავშირებული ამონარიდები. გადაამოწმე, პასუხობენ თუ არა შენს კითხვას." if sources else "ინფორმაცია ვერ ვიპოვე. სცადე დოკუმენტში გამოყენებული საკვანძო სიტყვები."}
    if body.mode == 'semantic' and sources:
        result['message'] = 'მოიძებნა მნიშვნელობით ახლოს მდგომი ამონარიდები. მსგავსების ქულა პასუხის სისწორეს არ ადასტურებს.'
    if body.generate_answer:
        if not generation.model_name():
            result['warning'] = 'პასუხის გენერაციისთვის ლოკალური Ollama მოდელი ჯერ არ არის გამართული. ნაჩვენებია მხოლოდ წყაროები.'
        elif sources:
            try:
                result.update(generation.generate(body.question, sources))
            except Exception:
                logging.exception('Generation failed')
                result['warning'] = 'AI პასუხი ვერ გადამოწმდა ან მოდელი მიუწვდომელია. ნაჩვენებია მხოლოდ წყაროები.'
    return result


@app.delete("/api/documents/{identifier}")
def delete_document(identifier: str):
    documents.pop(identifier, None)
    return {"deleted": True}


dist = Path(__file__).resolve().parents[1] / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
