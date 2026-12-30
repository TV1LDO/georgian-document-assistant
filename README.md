# Georgian Document Assistant

Search your own Georgian PDF and text files, and see the exact passage and page each result comes from. Built with React and FastAPI. Everything runs on your computer.

![The app answering a question about library rules, with the matching passage and page number](docs/screenshot.png)

*Example: searching the built-in demo document for "წიგნის გატანა" (borrowing a book).*

## Features

- Upload a PDF or TXT file, or try the built-in example
- Two ways to search: by exact keywords, or by meaning with a local multilingual model (E5-small)
- Every result shows the original passage and its page number
- Tells you plainly when nothing matches
- Optional AI answers with source citations, through a local Ollama model (off by default)
- 17 automated tests, run by GitHub Actions together with the frontend build

## Tech stack

| Part | Tools |
|---|---|
| Frontend | React, Vite |
| Backend | Python, FastAPI, pypdf |
| Search | Keyword matching, multilingual E5-small embeddings (ONNX, 384 dimensions) |
| Tests | unittest, GitHub Actions |

## Run on Windows

Requires Python 3.10+ and Node.js 20.19+.

```powershell
git clone https://github.com/TV1LDO/georgian-document-assistant.git
cd georgian-document-assistant
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm.cmd install
npm.cmd run build
.\.venv\Scripts\python.exe backend/download_model.py
.\.venv\Scripts\python.exe -m uvicorn app:app --app-dir backend --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Stop the server with Ctrl+C. No API key is needed.

`download_model.py` downloads the search model once (about 118 MB). Without it, keyword search still works.

For frontend development, run `npm.cmd run dev` in a second terminal next to the backend and open the Vite URL.

## How it works

1. React sends the PDF or TXT file to `POST /api/documents`.
2. Python reads the text page by page.
3. The text is split into 60-word chunks that overlap by 15 words. A chunk never crosses a page boundary, so each result has one page number.
4. The question is matched by keywords, or by comparing E5 embedding vectors with cosine similarity. At most three passages are returned.
5. React shows each passage with its page, or says that nothing was found.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend -p "test_*.py" -v
```

The tests cover uploads, Georgian text matching, missing results, citations, deletion, invalid files and size limits.

## Evaluation

`python backend/evaluate.py` compares the two search methods on six handwritten Georgian questions and saves the results to `evaluation.json`.

**Both methods get 4 of 6 right.** Both miss a short question about registration. Search by meaning finds a rephrased question about password recovery that keyword search misses, but it also returns opening hours for a question the document can't answer. Six examples are too few to say which method is better.

The similarity threshold (0.80) is a starting value. You can change it with `SEMANTIC_THRESHOLD`.

## Limits and privacy

- This is a local prototype. Keep it on localhost and don't expose it to the internet: it has no user accounts.
- Scanned PDFs (images without text) and encrypted PDFs are rejected. There is no OCR.
- Limits: 10 MB per upload, 200 PDF pages, 1000 chunks, 10 documents.
- Documents are kept in memory only. Access ends after one hour, and a restart clears everything.
- Document text is never sent to a cloud service. The page loads an optional font from Google Fonts.
- A matching passage doesn't prove that it answers the question, so check the source.

## Optional: AI answers with Ollama

Install Ollama and a local model, then set `$env:OLLAMA_MODEL = 'your-model-name'` before starting the server. The AI checkbox becomes available.

The app checks that every citation points to a real source. If the model fails or returns invalid citations, the app shows the passages and a warning instead. This part is tested with simulated responses, not yet with a real model.

## References

[E5 model card](https://huggingface.co/intfloat/multilingual-e5-small) · [Quantized ONNX files](https://huggingface.co/Xenova/multilingual-e5-small/tree/main/onnx) (revision `761b726`) · [Ollama generate API](https://docs.ollama.com/api/generate)

Developed with AI coding assistance.
