# pdf-chatbot

A Python/FastAPI chatbot for the supplied **Machine Learning Essentials** book. It combines structured tables, searchable figure descriptions, semantic retrieval, cited LLM responses and Python calculations.

**Current status (11 December 2026):** the local pipeline passes 56 tests and 28/28 preview evidence checks. Groq is configured locally, and `scripts.check_model` passed with `openai/gpt-oss-120b`, answering a supervised-learning question with a citation to section 1.3, PDF page 6. **The full 34-question live-answer evaluation and manual review are still pending.** This is not yet a complete, verified internship submission.

## Set up the model on this computer

1. Create a Groq account and API key at https://console.groq.com/keys.
2. From PowerShell in the project directory, run:

~~~powershell
.\scripts\configure_groq.ps1
~~~

The key entry is hidden. Settings are written to local .env, which Git ignores. The script selects Groq's openai/gpt-oss-120b model. Do not paste keys into chat or commit them.

3. Test a real grounded answer:

~~~powershell
.\.venv\Scripts\python.exe -m scripts.check_model
~~~

4. Start the application:

~~~powershell
.\scripts\run.ps1
~~~

Open **http://127.0.0.1:8000/** for the chat page, or **http://127.0.0.1:8000/docs** to call the API directly. Stop the server with Ctrl+C. Restart it after editing model settings.

The chat page streams each validated answer, shows cited figure images beside the answer, and keeps chat history in that browser's local storage. Conversation text is not sent to the server for persistence. The `/metrics` page reports aggregate request latency and provider token usage; it never stores questions or answers. Cost estimates are shown only when the provider supplies token usage and both `LLM_INPUT_PRICE_PER_MILLION` and `LLM_OUTPUT_PRICE_PER_MILLION` are configured with the provider's current USD prices. Otherwise cost is reported as unknown, not zero. Set both variables in `.env`; do not rely on default/hard-coded rates.

Groq's free plan has request and token limits; check your account's current limits. No paid plan or billing change has been enabled by this project. Provider references: [quickstart](https://console.groq.com/docs/quickstart), [compatibility](https://console.groq.com/docs/openai), [rate limits](https://console.groq.com/docs/rate-limits).

## Fresh installation

Use Python 3.11 or newer. On Windows:

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m scripts.ingest
.\scripts\configure_groq.ps1
.\scripts\run.ps1
~~~

On Linux/macOS, use .venv/bin/python and create .env from .env.example manually instead of using the PowerShell configuration script. Launch with python -m uvicorn app.main:app --host 127.0.0.1 --port 8000.

Ingestion downloads a small BGE embedding model on first use. Query embeddings then run locally from the cached files; no embedding API key is needed. The current Windows build was installed into a fresh isolated virtual environment and checked for dependency conflicts. Linux installation has not been tested.

To use the offline excerpt preview, set ANSWER_MODE=preview. To skip the embedding download entirely, ingest with --lexical-only and set RETRIEVAL_MODE=lexical. Preview excerpts are not LLM-generated answers.

## Docker

Docker builds install the locked Python dependencies and build the semantic index inside the image. The first build needs internet access to download the embedding model and may take several minutes.

The Docker build has not yet been executed in this environment, so verify it before relying on the image.

~~~powershell
docker build -t pdf-chatbot .
docker run --rm -p 8000:8000 -e ANSWER_MODE=preview -v pdf-chatbot-runtime:/app/runtime pdf-chatbot
~~~

Open **http://localhost:8000/**. For live answers, pass `ANSWER_MODE=openai`, `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY` as container environment variables. Add both token-price variables to enable cost estimates. The named volume preserves aggregate metrics across container restarts; chat history remains in each user's browser. Never put API keys in the image or Dockerfile.

The model client retries once when a response is malformed, fails grounding validation, or encounters a transport error. Timeouts, rate limits, authentication failures, and other provider HTTP errors are returned without retrying. Usage metrics sum reported tokens across completed attempts; if usage is unavailable for any attempt, token totals and cost remain unknown.

## Required API contract

POST /ask takes exactly:

~~~json
{"question":"Loan tree: income above 40k, debt ratio 0.5. Approve?"}
~~~

Example response:

~~~json
{
  "answer":"Reject",
  "sources":[
    {"section":"7.1 Decision Trees","page":33,"type":"figure","label":"Figure 7.1.1"}
  ]
}
~~~

Answer wording can vary by model response; the cited evidence should identify the relevant book page or figure.

Sources use **physical PDF pages (1–48)**, not printed chapter-page numbers. Types are text, table, figure and formula. Unnumbered sources have an empty label. Unsupported questions return "I don't know based on this book." and empty sources.

Try these:

- Which algorithms are slow to scale to big data?
- Does ridge regression set weights to exactly zero?
- House-price model: 70 m², 5 years old. Price?
- What is the exact validation loss at epoch 70 in Figure 5.5.1?

GET /health reports the answer mode and retrieval configuration. GET /figures/Figure_7.1.1.png displays the rendered tree. POST /ask/stream emits server-sent events for a validated answer and its citations; answer text is not released before the existing evidence/citation validation completes. GET /metrics reports request counts, average latency, aggregate token usage and any configured estimated costs. Questions must be nonblank strings of at most 2,000 characters. Error codes for POST /ask: 422 invalid input, 503 unavailable index/configuration/authentication, 429 provider rate limit, 504 provider timeout, 502 invalid model output or other provider failure. Provider credentials and raw error bodies are not returned.

## Extraction and chunking

PyMuPDF extracts **all 48 pages**. Raw extraction is saved to data/pages; front matter and exercise prompts are retained there but are not used as answer evidence. Prose chunks use section headings and PDF-page boundaries. Introductory prose has chapter metadata.

The default table detector missed most borderless tables. All **15 tables** were therefore visually reviewed and transcribed as complete row/column records in data/annotations.json. Ingestion locates each caption and page region and produces both Markdown and column/value representations. This is explicitly book-specific curation, not a generic parser for arbitrary PDFs.

All **18 vector figures** were inspected as rendered pages. Saved descriptions preserve visible branch directions, labels, legends and numbers. They are linked to captions, sections and pages; runtime ingestion also renders PNG crops. Approximate plot readings are marked approximate. No external vision API is required. The descriptions were authored by Codex from page images and should be reviewed by the applicant.

Annotations are tied to the reference PDF's SHA-256. A different file fails ingestion instead of receiving these annotations. Normal setup runs scripts.ingest; scripts.seed_annotations is only for deliberately rebuilding the reviewed records.

There are **115 atomic evidence chunks**, with a maximum of **469 whitespace-delimited words**. Tables, formula records, figures and this book's worked boxes stay whole. Prose continuing across pages can still be split, which remains a limitation.

## Search

The persisted NumPy vector store combines:

- Local **BAAI/bge-small-en-v1.5** embeddings via FastEmbed, with 384 dimensions.
- TF-IDF keyword similarity.
- Row-level table scores and boosts for explicit definitions and asset identifiers.

There are **212 embedding views**, including table rows and overlapping 200-word prose views. Each view points back to its complete evidence chunk: encoder windows never replace the table or worked example sent as evidence. The encoder has a 512-token input limit, so unusually token-dense views can still be truncated. Semantic index metadata includes a corpus hash and rejects stale indexes.

Eight chunks are retrieved. Semantic and lexical scores are blended; explicit definitions retain their ranking boost. This improves topic matching but cannot guarantee that every paraphrase retrieves the right passage. Model documentation: [FastEmbed](https://qdrant.github.io/fastembed/Getting%20Started/).

## Grounding, refusals and arithmetic

The model must decide whether the retrieved evidence answers the specific question, including its named model, metric and requested precision. It returns a support decision, a concise answer and exact evidence quotes. The server validates citation IDs and quotes. Quote validation establishes provenance; it does **not** prove logical entailment.

General evidence checks reject compound metrics absent from the retrieved text and exact measurements requested from approximate figure descriptions. They fix two observed failures, but can conservatively refuse some answerable questions. The model receives no browsing tool.

Supported Python calculations include the house-price example, medical-test Bayes updates, sigmoid, gradient descent, and fraud precision/recall. The loan decision-tree question is answered by the configured LLM from the retrieved Figure 7.1.1 evidence; it does not use a question-specific Python branch. A deterministic parser handles common numeric requests. For paraphrases, the LLM can select an allowlisted calculator and numeric arguments. Every supplied argument must occur in the question, with explicit percentage conversion allowed; the corresponding formula must have been retrieved. The model cannot change stored coefficients or execute code.

Calculations display substitutions, units and results. Money uses Decimal. The book's medical-test rates and fraud total are used only as explicit default model parameters, and answers state them. Arbitrary formulas, alternate units, missing-input inference and multi-scenario requests remain unsupported.

## Verification

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m scripts.smoke
$env:ANSWER_MODE = 'preview'
.\.venv\Scripts\python.exe -m scripts.evaluate
Remove-Item Env:ANSWER_MODE
~~~

The preview evaluation measures **evidence coverage**, not complete answer accuracy. The temporary PowerShell override keeps it in preview mode even when `.env` configures a live model; removing the override lets subsequent commands load the mode from `.env`. To evaluate real model answers:

~~~powershell
.\.venv\Scripts\python.exe -m scripts.evaluate_answers --delay 30
~~~

The live evaluator has 34 questions, handles rate-limit retries, saves each actual response, and can resume with --resume. Its keyword/citation screens must be followed by manual review against the PDF. It refuses to report preview results as live answers. See [TEST_REPORT.md](TEST_REPORT.md).

## Submission status

The repository exists and its visibility was verified as **private**. Before submission:

1. Run the full 34-question live-answer evaluation and manually review the saved responses; local key setup and the one-question live check are complete.
2. Address any failures and update the live test report.
3. Review the implementation and [AI_USAGE.md](AI_USAGE.md) yourself.
4. Grant the hiring team repository access using their GitHub usernames.
5. Record the required 3–5 minute video; [DEMO_GUIDE.md](DEMO_GUIDE.md) supplies the outline.

One live-model answer has been verified. Full live-answer accuracy, reviewer access and a completed video are not yet verified.
