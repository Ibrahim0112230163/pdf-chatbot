# AI usage disclosure — draft for applicant review

This implementation was produced with **OpenAI Codex** in the applicant's local workspace. AI assistance was explicitly allowed by the task. This file is a factual draft; the applicant should review it and add their own decisions before submission.

## Contributions

Codex read the reference book and task brief, inspected rendered tables and figures, wrote the Python extraction/retrieval/API/calculation code, prepared the table and figure annotations, wrote tests, ran checks, and drafted the documentation. The code in this initial version was predominantly AI-written.

The applicant supplied both PDFs, asked for implementation, and selected **“Build the basics first; configure the model later.”** The applicant later configured the Groq key locally and authorized a live test, which Codex ran successfully. No applicant-written code changes or independent code review have been observed in this session. Do not describe this version as independently implemented or fully reviewed by the applicant.

No external vision API has been used by the running chatbot. Codex interpreted rendered PDF pages to create saved figure descriptions. The updated runtime uses a local BGE embedding model through FastEmbed, hybrid retrieval, Python calculations and a grounded API adapter. On 11 December 2026, the chatbot used Groq's `openai/gpt-oss-120b` for one successful live supervised-learning answer, citing section 1.3, PDF page 6. The full live-answer evaluation remains pending.

## An AI proposal the applicant did not adopt

Codex offered to configure a local model or an existing API provider immediately. The applicant chose to build the basics first and configure the model later. The reason recorded in this session is that requested scope/order of work; no further motivation should be invented. Initial development therefore used offline preview. Groq was configured subsequently; the historical preview results are not represented as LLM answer accuracy.

## Mistakes found during development

The first retrieval pass returned a house-price formula for a Bitcoin-price question because a permissive overlap check treated shared generic words as enough evidence. The evaluation caught it. A stricter relevance gate now declines this case, though related-topic abstention still has failures.

The first figure crops were too tight: the gradient-descent plot lost its upper half, and the network diagram lost its layer labels. Inspection of the rendered crops exposed this; crop coordinates were corrected. The initial description placed the early-stopping marker near epoch 70; a larger render showed it near 75, and the saved description was corrected to an approximate value.

The first text filter also dropped some opening paragraphs on continuation pages because its header cutoff was too low on the page. The cutoff was corrected and a regression test now checks a previously dropped paragraph.

The test report includes further observed retrieval mistakes and remaining limitations. The applicant should read the code and be able to explain these choices, then update this disclosure with any edits and tests they perform themselves.

## Continued implementation

After the initial GitHub upload, the applicant requested the remaining work and asked for help choosing an API service. Codex recommended Groq, prepared a hidden-input key setup script, added semantic retrieval, controlled model-selected calculation tools, stronger evidence checks, expanded tests and a separate live-answer evaluator. These additions were also predominantly AI-written. The applicant entered an API key using the local setup script and explicitly approved sending the test question and relevant book excerpts to Groq. Codex ran `scripts.check_model`, observed a successful cited answer, and updated the status documentation at the applicant's request. The key is not included in the repository. The repository was previously verified as private; hiring-team access and the final video remain unverified.

In a later GitHub Copilot session in VS Code, Copilot added the optional chat page, browser-local history, an SSE response endpoint, aggregate SQLite usage metrics, Docker files, related tests and documentation updates. The Docker image was not built because Docker was unavailable in that environment. The applicant should review these changes and this disclosure before submission; the locally configured Groq key was not sent to Copilot.
