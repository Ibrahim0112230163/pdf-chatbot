# Machine Learning Essentials PDF chatbot

A runnable **basics-first implementation** of the NidusLab internship task. It uses only the supplied 48-page book as answer evidence. The current mode retrieves cited excerpts and runs supported calculations in Python. **An LLM has not been configured or evaluated yet.** This is not the finished internship submission.

## Run on this computer

From PowerShell in `C:\pdf-chatbot`:

```powershell
.\scripts\run.ps1
```

Open **http://127.0.0.1:8000/docs**, expand `POST /ask`, select **Try it out**, and enter a question. The script finds the installed Python 3.11 on this computer, prefers a project virtual environment when present, and builds a missing index. Stop with Ctrl+C.

Example request:

```json
{"question":"House-price model: 70 m², 5 years old. Price?"}
```

The answer shows `40 + 2.1 × 70 − 1.5 × 5 = 179.5` thousand dollars, or **$179,500**, citing PDF page 16. Try the loan tree question with income above 40k and debt ratio 0.5: it rejects the loan and cites Figure 7.1.1 on PDF page 33.

## Fresh installation

Python 3.11+ is required. From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.ingest
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

On Linux/macOS, use `.venv/bin/python` instead. The supplied reference is at `data/Machine_Learning_Essentials.pdf`. No model downloads or keys are needed for preview mode. The development checks used existing installed packages; a clean installation has not been tested yet.

## API

`POST /ask` accepts exactly `{"question": "..."}`. Questions must be nonblank strings of at most 2,000 characters. Responses have exactly these top-level fields:

```json
{
  "answer": "Reject. Income above 40k → debt ratio above 0.45? Yes (0.5) → Reject.",
  "sources": [
    {"section":"7.1 Decision Trees","page":33,"type":"figure","label":"Figure 7.1.1"}
  ]
}
```

Pages are **physical PDF pages**, not printed book page numbers. Sources are `text`, `table`, `figure`, or `formula`; unnumbered sources have an empty label. Unsupported questions return “I don't know based on this book.” and an empty sources list when the preview relevance check rejects them.

`GET /health` reports the active mode, embedding type and index size. `GET /figures/Figure_7.1.1.png` displays the corresponding rendered crop. Input validation returns 422, missing/unreadable indexes return 503, and model errors or invalid model citations return 502. There is no arbitrary upload or file-path endpoint.

## Extraction and search choices

- **Text:** PyMuPDF extracts all 48 pages to `data/pages/`. Running headers, footers and chapter artwork are removed from searchable prose. Front matter and exercise prompts remain in raw extraction but are excluded from answer evidence. Introductory prose uses the chapter title; other prose uses the active section heading.
- **Tables:** the default table detector missed most borderless tables. All **15 tables** are therefore stored as visually reviewed row/column records in `data/annotations.json`, with captions and geometry recovered from the PDF. Tables stay whole, with a Markdown representation and explicit column-to-value relationships. This is deliberate book-specific curation, not a general table extraction algorithm.
- **Figures:** all **18 vector figures** were inspected as rendered pages. AI-authored descriptions preserve branch directions, legends, axes and visible numbers. Captions, sections and physical pages accompany them. Ingestion renders crops to `data/figures/`; no vision API is needed at runtime. Approximate plot readings are labelled approximate.
- **Integrity:** saved annotations are bound to the reference PDF's SHA-256. A different PDF fails ingestion instead of silently receiving these annotations. `scripts/seed_annotations.py` records the reviewed transcriptions; normal setup runs only `scripts.ingest`.
- **Chunks:** a prose chunk is one section's content on one page; tables, figures and formula records are indivisible. There are **115 chunks**, with the largest **469 whitespace-delimited words**. This avoids splitting this book's worked boxes and formulas; prose continuing across pages can still be split. Eight chunks are retrieved per question. This is a document-boundary strategy, not fixed token windows.
- **Vectors:** a persisted NumPy store holds L2-normalised **TF-IDF lexical embeddings** and uses cosine search. Row-level comparison reduces long-table dilution; exact asset identifiers and explicit definitions receive boosts. No semantic embedding model is downloaded. Semantic embeddings and reranking are future work, and vocabulary/paraphrase sensitivity remains a limitation.

## Calculations

The supported templates are the house-price model, medical-test Bayes calculation, sigmoid, gradient-descent weight update, the fraud example's precision/recall, and traversal of the loan decision tree. Calculation records must be in the retrieved evidence. Python performs arithmetic; monetary values use `Decimal`, sigmoid uses a numerically stable branch, and no expression is passed to `eval`.

These are intentionally limited question templates. For the fraud example the total fraudulent count defaults to the book's 100 unless a supported explicit count is supplied; the answer states this assumption. Bayes uses the book's sensitivity and false positive rate unless explicitly supplied. Arbitrary formulas, alternate units, complicated paraphrases and multiple scenarios in one question are not supported yet.

## Configure a model later

Copy `.env.example` to `.env`, set `ANSWER_MODE=openai`, and supply `LLM_BASE_URL`, `LLM_MODEL`, and `LLM_API_KEY` if your provider requires it. The adapter expects an **OpenAI-compatible `/chat/completions` endpoint**. The example URL points at a local server; no server or model has been installed. Keep `.env` private; it is ignored by Git.

The prompt treats both retrieved content and the question as untrusted data, permits only book-supported answers, and asks for exact evidence quotes. The server checks that cited chunk IDs were retrieved and quotes occur in them. **Matching a quote does not prove the generated answer follows from it.** Live answer quality, abstention and provider compatibility must be evaluated after a model is chosen. Unsupported arithmetic must be declined by the LLM; it is not delegated to language-model arithmetic.

## Verify

```powershell
python -m scripts.ingest
python -m pytest -q
python -m scripts.evaluate
```

If Python is not on PATH on this computer, replace `python` with:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe"
```

See [TEST_REPORT.md](TEST_REPORT.md) for the 28 questions, actual results, failures and the distinction between evidence coverage and answer accuracy. Saved machine-readable results are in `tests/evaluation_baseline.json` and `tests/evaluation_initial.json`.

## Still needed before submission

Configure and evaluate a real LLM, consider semantic embeddings, improve refusal on related-but-unanswered questions, and review the transcriptions and documentation yourself. Then rerun the evaluation against complete answers. A private GitHub repository, reviewer access and a 3–5 minute video have not been created. [DEMO_GUIDE.md](DEMO_GUIDE.md) provides a recording outline. [AI_USAGE.md](AI_USAGE.md) records the AI contribution honestly.
