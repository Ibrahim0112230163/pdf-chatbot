# Architecture

```mermaid
flowchart TD
  PDF[Reference PDF, verified SHA-256] --> RAW[PyMuPDF text and geometry]
  ANN[Reviewed tables, figures and formulas] --> CHUNKS[115 attributed chunks]
  RAW --> CHUNKS
  RAW --> IMAGES[Rendered figure crops]
  CHUNKS --> INDEX[TF-IDF vectors stored in NumPy]
  Q[POST /ask, validated question] --> SEARCH[Cosine search plus row and definition ranking]
  INDEX --> SEARCH
  SEARCH --> CALC{Supported calculation?}
  CALC -->|yes| PY[Python arithmetic or tree traversal]
  CALC -->|no, preview| PREVIEW[Relevance gate and attributed excerpt]
  CALC -->|no, model configured| LLM[LLM with retrieved evidence only]
  LLM --> CHECK[Validate citation IDs and quoted evidence]
  PY --> RESPONSE[Answer and typed page sources]
  PREVIEW --> RESPONSE
  CHECK --> RESPONSE
```

`scripts/ingest.py` verifies the PDF against the saved annotation fingerprint, extracts every page, locates captions and records section/page metadata. Curated tables preserve complete rows and columns. Figure descriptions turn vector drawings into searchable text. Formula records keep coefficients, units and provenance together.

Prose is grouped by section and PDF page. Assets and formulas are never sliced into windows. Raw extraction, figure crops and the vector store are generated locally and ignored by Git; the source PDF and reviewed annotations are sufficient to reproduce them.

`app/retrieval.py` builds and reloads the TF-IDF index without model downloads. This is a lexical baseline, not neural semantic retrieval. Long tables also receive row-based similarity scores, while explicit table/figure labels and definition subjects help direct lookup.

`app/calculations.py` consumes retrieved records and recognises a small number of parameterised calculation templates. It shows substitutions and results. It never runs code supplied by a question or model. The loan tree's comparisons follow the reviewed drawing.

`app/engine.py` chooses a deterministic calculation, a preview excerpt, or the optional model adapter. In preview mode a lexical coverage gate rejects many unrelated requests. It cannot reliably establish that a related passage actually answers a question; the report documents two remaining examples.

`app/llm.py` is a configurable OpenAI-compatible HTTP adapter. Citations must reference supplied chunks and contain a verbatim supporting quote. This checks provenance, not logical entailment. It has mock transport tests; no live model has been exercised.

`app/main.py` validates input and exposes `/ask`, `/health`, `/docs` and allowlisted figure images. The index is loaded lazily and reused. There is no multi-user history, streaming, authentication or deployment in this basic local version.
