# Demo recording outline (3–5 minutes)

Groq's `openai/gpt-oss-120b` passed a one-question live check on 11 December 2026. Complete the full live-answer evaluation and review before recording the final demo. Describe the active mode accurately: live mode uses Groq, while `ANSWER_MODE=preview` returns offline excerpts. This document is a guide, not a completed video.

1. **0:00–0:40 — scope and run.** Start `scripts/run.ps1`, open `/`, and show `/health`. Explain that the book is the only evidence source and page numbers refer to the physical PDF.
2. **0:40–1:30 — table and chat history.** Ask “Which algorithms are slow to scale to big data?” Show the answer, citation and Table A.1.1 row/column records; open a new chat and return to the saved browser history.
3. **1:30–2:20 — figure.** In live LLM mode, ask “Loan tree: income above 40k, debt ratio 0.5. Approve?” Show the retrieved Figure 7.1.1 beside the model's cited answer. Explain that the model follows the high-income branch and compares 0.5 with the figure's 0.45 threshold; do not present this as a hardcoded test answer.
4. **2:20–3:00 — calculation and timing.** Ask “House-price model: 70 m², 5 years old. Price?” Show the Python calculation, $179,500, units, PDF page 16 citation and response time.
5. **3:00–3:40 — metrics and honesty.** Open `/metrics` and explain when cost is estimated versus unknown. Ask something outside the book and explain the relevance check and its limitations.
6. **3:40–4:30 — deployment and AI use.** Briefly show the Docker build/run instructions, chunk structure, retrieval, LLM configuration and tests. State which parts AI wrote and which parts you personally reviewed or changed.

The GitHub repository already exists and was previously verified as private. Before submitting, confirm hiring-team access, record the actual demo, and provide the repository and video links. Hiring-team access and a completed video remain unverified.
