# Demo recording outline (3–5 minutes)

Groq's `openai/gpt-oss-120b` passed a one-question live check on 11 December 2026. Complete the full live-answer evaluation and review before recording the final demo. Describe the active mode accurately: live mode uses Groq, while `ANSWER_MODE=preview` returns offline excerpts. This document is a guide, not a completed video.

1. **0:00–0:40 — scope and run.** Start `scripts/run.ps1`, open `/docs`, and show `/health`. Explain that the book is the only evidence source and page numbers refer to the physical PDF.
2. **0:40–1:30 — table.** Ask “Which algorithms are slow to scale to big data?” Show Table A.1.1 and its row/column records. The answer should identify k-NN and kernel SVM and cite PDF page 47.
3. **1:30–2:20 — figure.** Ask “Loan tree: income above 40k, debt ratio 0.5. Approve?” Show `/figures/Figure_7.1.1.png`. Explain the two branches that lead to Reject, citing PDF page 33.
4. **2:20–3:00 — calculation.** Ask “House-price model: 70 m², 5 years old. Price?” Show the Python calculation, $179,500, units and PDF page 16 citation.
5. **3:00–3:40 — honesty.** Ask something outside the book. Explain the relevance check and its limitations, and show one unresolved case from the test report rather than hiding it.
6. **3:40–4:30 — architecture and AI use.** Briefly show the chunk structure, retrieval, LLM configuration and tests. State which parts AI wrote and which parts you personally reviewed or changed.

The GitHub repository already exists and was previously verified as private. Before submitting, confirm hiring-team access, record the actual demo, and provide the repository and video links. Hiring-team access and a completed video remain unverified.
