# Architecture Diagram

These diagrams show how the reference PDF is ingested and how a question flows through the chatbot, including its local stores and configured model service.

## Application Architecture

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->
~~~mermaid
flowchart TD
    subgraph Ingestion["Ingestion"]
        SourcePDF["Reference PDF"]
        Annotations["Reviewed tables and figure descriptions"]
        IngestJob["PyMuPDF ingestion job"]
        EvidenceChunks["Atomic evidence chunks"]
        FigureFiles["Rendered figure images"]
    end
    subgraph Application["Application"]
        Browser["Web browser"]
        ChatUI["HTML CSS and JavaScript chat"]
        ApiRoutes["FastAPI routes"]
        AnswerEngine["Answer engine"]
        HybridSearch["Hybrid retrieval"]
        EvidenceGate["Evidence checks"]
        PythonCalc["Allowlisted Python calculations"]
        CitationCheck["Citation and quote validation"]
        MetricsStore["Request metrics"]
    end
    subgraph LocalStores["Local data stores"]
        LexicalIndex["TF-IDF and table row vectors"]
        SemanticIndex["BGE semantic vectors"]
        MetricsDB[("SQLite metrics database")]
        ChatHistory["Browser localStorage"]
    end
    subgraph ExternalServices["External services"]
        LLMProvider["Configured OpenAI compatible model"]
        ModelRegistry["BGE model download source"]
    end

    SourcePDF -->|"PDF pages"| IngestJob
    Annotations -->|"reviewed records"| IngestJob
    IngestJob -->|"creates"| EvidenceChunks
    IngestJob -->|"renders"| FigureFiles
    IngestJob -->|"builds"| LexicalIndex
    IngestJob -->|"builds"| SemanticIndex
    IngestJob -->|"downloads encoder when needed"| ModelRegistry
    Browser -->|"opens"| ChatUI
    ChatUI -->|"question"| ApiRoutes
    ChatUI -->|"saves conversations"| ChatHistory
    ApiRoutes -->|"dispatches"| AnswerEngine
    AnswerEngine -->|"searches"| HybridSearch
    HybridSearch -->|"uses lexical scores"| LexicalIndex
    HybridSearch -->|"uses semantic scores"| SemanticIndex
    HybridSearch -->|"returns evidence"| EvidenceChunks
    AnswerEngine -->|"checks support"| EvidenceGate
    EvidenceGate -->|"verified formula"| PythonCalc
    AnswerEngine -->|"retrieved evidence"| LLMProvider
    LLMProvider -->|"structured answer"| CitationCheck
    PythonCalc -->|"answer and source"| ApiRoutes
    CitationCheck -->|"validated answer and sources"| ApiRoutes
    ApiRoutes -->|"records latency and token usage"| MetricsStore
    MetricsStore -->|"writes aggregates"| MetricsDB
    ApiRoutes -->|"allowlisted figure request"| FigureFiles
    ApiRoutes -->|"answer, citation and figure"| ChatUI
~~~

### Technology Stack Summary

| Layer | Technology | Version | Purpose |
|---|---|---|---|
| Browser UI | HTML, CSS, JavaScript | Browser native | Chat, local history, streaming display, and cited figures |
| API | Python and FastAPI | Python 3.11+, FastAPI 0.136.3 | Validated question, answer, health, metrics, and figure routes |
| ASGI server | Uvicorn | 0.56.0 locked | Serves the FastAPI application |
| PDF ingestion | PyMuPDF | 1.28.2 | Extracts page text and renders reviewed figure crops |
| Retrieval | FastEmbed, BGE small, NumPy, TF-IDF | FastEmbed 0.9.1, NumPy 2.4.4 | Hybrid semantic, lexical, and table row search |
| Model adapter | OpenAI compatible chat API | Provider configured by environment | Grounded answer generation when live mode is enabled |
| Metrics storage | SQLite | Python standard library | Aggregate latency, token usage, and optional cost estimates |
| Chat history | Browser localStorage | Browser native | Keeps conversations on the user's browser |

### Data Storage and External Services

The source PDF, reviewed annotations, generated evidence, figure images, and NumPy indexes are local files. SQLite stores only aggregate request metrics; conversation text remains in browser localStorage. In live mode, retrieved evidence and the question are sent to the configured OpenAI compatible model provider. Ingestion downloads the BGE encoder when it is not already cached, then query embeddings run locally.

### Key Architectural Decisions

- Keep tables, formulas, figures, and worked examples atomic, and retain source page and label metadata.
- Validate model output and quoted source text before returning it; arithmetic uses allowlisted Python calculations.
- Keep chat history client-side and persist only aggregate usage data on the server.
- Stream validated answers to the UI only after the grounded response is complete.

## Component Relationships

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->
~~~mermaid
flowchart LR
    subgraph Presentation["Presentation"]
        cBrowser["Browser"]
        cChatUI["Chat page"]
        cFastAPI["FastAPI routes"]
    end
    subgraph Business["Business logic"]
        cEngine["Answer engine"]
        cSearch["Hybrid retrieval"]
        cGate["Evidence gate"]
        cCalc["Python calculators"]
        cLLM["LLM adapter"]
        cValidate["Citation validator"]
    end
    subgraph DataAccess["Data access"]
        cEvidence["Evidence chunks"]
        cLexical["TF-IDF and row vectors"]
        cSemantic["BGE semantic index"]
        cFigures["Figure image files"]
        cMetrics["Metrics store"]
        cMetricsDB[("SQLite metrics")]
        cHistory["Browser localStorage"]
    end
    subgraph Infrastructure["Infrastructure"]
        cIngest["Ingestion job"]
        cPDF["Reference PDF and annotations"]
        cEncoder["Local encoder cache"]
    end

    cBrowser -->|"views"| cChatUI
    cChatUI -->|"asks"| cFastAPI
    cFastAPI -->|"dispatches"| cEngine
    cEngine -->|"retrieves evidence"| cSearch
    cSearch -->|"scores"| cLexical
    cSearch -->|"embeds query"| cSemantic
    cSearch -->|"loads matching chunks"| cEvidence
    cEngine -->|"checks support"| cGate
    cGate -->|"runs allowed arithmetic"| cCalc
    cEngine -->|"requests grounded output"| cLLM
    cLLM -->|"checks response"| cValidate
    cCalc -->|"returns answer and source"| cFastAPI
    cValidate -->|"returns validated answer"| cFastAPI
    cFastAPI -->|"streams answer and citations"| cChatUI
    cFastAPI -->|"serves allowed images"| cFigures
    cChatUI -->|"persists conversation locally"| cHistory
    cFastAPI -->|"records request totals"| cMetrics
    cMetrics -->|"writes"| cMetricsDB
    cIngest -->|"reads"| cPDF
    cIngest -->|"writes"| cEvidence
    cIngest -->|"builds"| cLexical
    cIngest -->|"builds"| cSemantic
    cIngest -->|"renders"| cFigures
    cIngest -->|"uses"| cEncoder
~~~

### Component Inventory

| Component | Layer | Type | Responsibility |
|---|---|---|---|
| Browser chat page | Presentation | Static web UI | Accepts questions, displays streamed answers and figures, and stores history locally |
| FastAPI routes | Presentation | HTTP API | Validates requests and serves answers, static files, figures, health, and metrics |
| Answer engine | Business logic | Orchestrator | Combines retrieval, evidence checks, calculations, and model answers |
| Hybrid retrieval | Business logic | Search component | Ranks evidence with lexical, semantic, and table row scores |
| Evidence gate | Business logic | Validation component | Rejects unsupported precision and unsupported terms |
| Python calculators | Business logic | Calculation component | Runs allowlisted calculations from explicit inputs and retrieved formulas |
| LLM adapter | Business logic | Provider adapter | Sends retrieved evidence to a configured OpenAI compatible API |
| Citation validator | Business logic | Validation component | Checks model support decisions, chunk IDs, and exact quotes |
| Ingestion job | Infrastructure | Build script | Reads the reference PDF and annotations, then writes chunks, figures, and indexes |
| Evidence chunks | Data access | JSON corpus | Stores complete evidence with section, page, type, and label |
| TF-IDF and row vectors | Data access | NumPy index | Provides lexical and row-level matching |
| BGE semantic index | Data access | NumPy index | Provides local semantic similarity search |
| Figure image files | Data access | PNG files | Supplies allowlisted images for cited figures |
| Metrics store | Data access | SQLite writer | Persists aggregate latency, token counts, and optional estimated cost |
| Browser localStorage | Data access | Browser storage | Persists conversations without sending chat history to the server |
