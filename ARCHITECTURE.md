# Architecture

For a two-level architecture diagram and component inventory, see [architecture-diagram.md](./.github/modernize/assessment/engines/facts/architecture-diagram.md).

~~~mermaid
flowchart TD
  PDF[Reference PDF and verified hash] --> PARSE[PyMuPDF text, headings, captions, geometry]
  SAVED[Reviewed tables, figure descriptions, formulas] --> CHUNKS[115 atomic evidence chunks]
  PARSE --> CHUNKS
  PARSE --> FIGURES[Rendered figure crops]
  CHUNKS --> VIEWS[212 embedding views with source pointers]
  VIEWS --> SEM[BGE-small local 384-dimensional vectors]
  CHUNKS --> LEX[TF-IDF and table row vectors]
  SEM --> SEARCH[Hybrid search and definition/label ranking]
  LEX --> SEARCH
  ASK[Validated POST /ask question] --> SEARCH
  SEARCH --> GATE[Evidence precision and compound-term checks]
  GATE --> CALC[Recognised Python calculation]
  GATE --> LLM[LLM with retrieved evidence]
  LLM --> TOOL[Optional allowlisted calculator request]
  TOOL --> CHECKINPUT[Validate numeric inputs and retrieved formula]
  CHECKINPUT --> CALC
  LLM --> VALIDATE[Support decision, citation IDs, exact quotes]
  CALC --> RESPONSE[Answer and typed PDF-page sources]
  VALIDATE --> RESPONSE
  RESPONSE --> SSE[Validated server-sent answer stream]
  RESPONSE --> UI[Chat page and browser-local history]
  RESPONSE --> METRICS[SQLite latency, token and optional cost aggregates]
  RESPONSE --> FIGURE[Matching cited figure image]
~~~

Ingestion verifies that the PDF matches the manually reviewed annotation fingerprint. Native text retains section and PDF-page attribution. Tables preserve row/column semantics, and saved figure descriptions capture relationships that plain text extraction loses. Raw page text remains available for inspection.

Semantic encoder views are shorter than answer chunks. Table rows receive individual vectors; prose uses overlapping 200-word views. Search scores each complete chunk by its best semantic view and combines that score with keyword, row and explicit-definition signals. The model receives complete evidence, with duplicate row representations removed to save tokens.

The semantic store records the encoder identity and corpus hash. Runtime query embeddings use the locally cached model. A stale index fails validation. Lexical-only retrieval remains available for diagnostics.

The answer engine first applies conservative evidence checks and common calculation templates. In model mode, an OpenAI-compatible adapter requires a support decision and verifiable quotes. An LLM calculator request is limited to named operations; explicit numeric arguments are checked against the question and the retrieved formula. Python supplies the final arithmetic result. There is no eval or arbitrary code tool.

FastAPI exposes /, /ask, /ask/stream, /health, /metrics, /docs, static chat assets and allowlisted figure images. The stream emits answer chunks only after evidence/citation validation completes. Chat history stays in the browser's local storage; server-side SQLite stores only aggregate timing, token counts and optional estimated costs. Cost is unknown unless usage is returned by the provider and both per-million-token prices are configured. Provider rate limits, authentication failures, timeouts and malformed outputs receive distinct controlled errors. API keys stay in environment variables or the ignored .env file.

The Docker image installs the locked dependencies and builds the semantic index during image creation. It needs network access to download the embedding model. Mount a volume at `/app/runtime` to persist aggregate metrics between container restarts.

Citation matching is not an entailment proof, and semantic similarity is not evidence that a passage answers a question. The live evaluation must still assess those weaknesses. The adapter has mock-transport tests and, as of 11 December 2026, one successful live check using Groq's `openai/gpt-oss-120b`, with a supervised-learning answer citing section 1.3, PDF page 6. The full 34-question live-answer evaluation and manual review remain pending.
