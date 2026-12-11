# Current verification status

At the earlier hybrid-search milestone, the project passed **50 automated tests**, **28/28 preview evidence checks**, and the real local HTTP smoke check. The expanded chat-feature suite passed **56 automated tests**; this does not change the preview-evaluation limits below. A fresh Windows virtual environment was installed from dependencies; pip check reports no broken requirements.

The historical preview results are saved in `tests/evaluation_hybrid_preview.json`. They are evidence and deterministic-calculation checks, **not live LLM answer accuracy**, and predate the loan-tree routing change below. The local readiness recheck on 11 December 2026 passed all 56 tests, 28/28 preview evidence checks, the HTTP smoke check and `pip check`. The additional chat-feature tests cover the browser entry point, answer streaming, figure/citation payloads, response timing, provider token usage and configured/unknown cost estimates.

## Current loan-tree routing check — 11 December 2026

The question-specific Python loan-tree branch has been removed. The current test suite passes **53 tests**; a mocked-provider regression test confirms the loan question and retrieved Figure 7.1.1 evidence are sent through the LLM answer path and its citation is validated. One live engine check returned “Reject” with a citation to Figure 7.1.1, PDF page 33, in 2.28 seconds. This is one live question, not a broad accuracy evaluation.

## Live model check — 11 December 2026

The applicant configured Groq locally and approved sending the test question and relevant book excerpts to the provider. `python -m scripts.check_model` completed successfully (exit code 0) using `openai/gpt-oss-120b`.

- **Question:** What is supervised learning?
- **Actual answer:** "Supervised learning is learning from labelled data: the algorithm sees examples together with their correct targets and learns a mapping from features to targets that can be applied to new, unlabelled cases."
- **Source:** section `1.3 Types of Learning`, physical PDF page `6`, type `text`, empty label.
- **Result:** the live request returned a grounded answer and passed the adapter's citation and evidence-quote validation.

This verifies one live answer and the provider connection. It is not a full accuracy evaluation, and the check calls the engine directly rather than the HTTP endpoint. The separate HTTP smoke check runs in preview mode. The **34-question live-answer evaluation and manual review remain pending**. Run `python -m scripts.evaluate_answers --delay 30`, inspect the saved responses against the PDF, and document any failures before submission. Credentials remain in the ignored local `.env` file.

Both phase-1 refusal failures now pass general checks for unsupported compound metrics and exact measurements from approximate chart descriptions. Semantic ranking initially caused a short Laplace-smoothing summary to outrank its definition; preserving the definition boost after score blending corrected this regression. Numerical tests also cover scientific notation, rates written before parameter names, invented model inputs and missing formula evidence.

The tests are development checks, not an independent held-out accuracy estimate. The historical results below are retained to document observed mistakes honestly.

---

# Test report — offline baseline

At the time of this historical baseline, the implementation ran in `ANSWER_MODE=preview` and no live LLM had been configured or evaluated. These results measure whether the preview returns the expected evidence or Python result with the correct citation. They do not measure the accuracy of a complete LLM answer. Returning a whole comparison table passes an evidence check even though the reader must still interpret its rows. See the current verification status above for subsequent checks.

## Results

| Category | Checks passed |
|---|---:|
| Text | 5/5 |
| Tables | 5/5 |
| Figures | 5/5 |
| Calculations | 5/5 |
| Out of book | 5/5 |
| Related-topic abstention challenges | 1/3 |
| **Total** | **26/28 (92.9%)** |

The first run passed 21/28. Both the initial and final outputs are saved, including failures: `tests/evaluation_initial.json` and `tests/evaluation_baseline.json`. The expected answers and case definitions are in `tests/questions.json`. The same development cases were used while improving retrieval, so this is **not a held-out accuracy estimate**.

Separately, `python -m pytest -q` completed with **27 passed**. Those checks cover the `/ask` contract, invalid inputs, calculation/tree boundaries, missing indexes, PDF fingerprint mismatch, all table/figure records, vector persistence, image path allowlisting, retrieval regressions, invalid rates and mocked LLM behavior. Provider timeout, absent configuration and fabricated citations return controlled errors. The valid-citation mock checks transport and provenance validation; it does not test model reasoning.

A real local HTTP smoke check also passed for `/health`, `/docs`, the house-price request and the loan-tree figure image. The temporary server was stopped after verification; run `scripts/run.ps1` to start it for use.

## Text questions

| ID | Question | Expected answer/evidence | Citation | Result |
|---|---|---|---|---|
| text1 | What is supervised learning? | Learning from labelled examples with correct targets. | PDF p. 6, §1.3 | Pass |
| text2 | What is overfitting? | Learning noise and training-sample quirks, doing worse on new data. | PDF p. 16, §3.3 | Pass |
| text3 | What is data leakage? | Training receives evaluation information or information unavailable at prediction time. | PDF p. 24, §5.1 | Pass |
| text4 | What is dropout? | Randomly switch off units during training to reduce reliance on individual units. | PDF p. 41, §8.4 | Pass |
| text5 | What is Laplace smoothing? | Add imaginary counts to prevent zero probabilities. | PDF p. 31, §6.2 | Pass |

## Table questions

| ID | Question | Expected answer/evidence | Citation | Result |
|---|---|---|---|---|
| table1 | Which algorithms are slow to scale to big data? | k-nearest neighbours and kernel SVM. | PDF p. 47, Table A.1.1 | Pass |
| table2 | Does ridge regression set weights to exactly zero? | Table says no for ridge and yes for lasso; the nearby prose says ridge rarely sets a weight exactly to zero. | PDF p. 18, Table 3.5.1 | Pass |
| table3 | In Table 7.2.1, which method trains learners in parallel? | Bagging/random forest; boosting trains sequentially. | PDF p. 35, Table 7.2.1 | Pass |
| table4 | In Table 8.2.1, which activation has probabilities that sum to 1? | Softmax. | PDF p. 40, Table 8.2.1 | Pass |
| table5 | In Table 5.5.1, what does low training error and high validation error mean? | Overfitting; more data, regularisation, simpler models, early stopping or augmentation can help. | PDF p. 28, Table 5.5.1 | Pass |

## Figure questions

| ID | Question | Expected answer/evidence | Citation | Result |
|---|---|---|---|---|
| figure1 | Loan tree: income above 40k, debt ratio 0.5. Approve? | Reject via the debt-ratio-above-0.45 branch. | PDF p. 33, Figure 7.1.1 | Pass (prior hardcoded path; not LLM verification) |
| figure2 | Figure 8.1.1: how many input units, hidden units and outputs? | 3 inputs, 4 units in each of two hidden layers, 2 outputs. | PDF p. 39, Figure 8.1.1 | Pass |
| figure3 | In Figure 5.3.1, which classifier has higher AUC? | k-NN with k=15 has 0.95, versus logistic regression's 0.86. | PDF p. 27, Figure 5.3.1 | Pass |
| figure4 | Figure 3.3.1: which polynomial degree overfits? | Degree 12; degree 1 underfits and degree 3 fits well. | PDF p. 17, Figure 3.3.1 | Pass |
| figure5 | Loan decision: income 40k, has a guarantor. Approve? | Approve via guarantor branch; 40k is not above 40k. | PDF p. 33, Figure 7.1.1 | Pass (prior hardcoded path; not LLM verification) |

## Calculation questions

| ID | Question | Expected working/result | Citation | Result |
|---|---|---|---|---|
| calculation1 | House-price model: 70 m², 5 years old. Price? | 40 + 2.1 × 70 − 1.5 × 5 = 179.5 thousand dollars = $179,500. | PDF p. 16, §3.2 | Pass |
| calculation2 | Using the book's medical test with 10% prevalence, what fraction of positive results are true cases? | 0.095 / (0.095 + 0.045) = 67.86%. | PDF p. 11, §2.2 | Pass |
| calculation3 | What is sigmoid(z) for z = 0? | 1 / (1 + exp(0)) = 0.5. | PDF p. 20, §4.1 | Pass |
| calculation4 | In the book's fraud example, it now flags 300 transactions, 95 of them fraudulent. Calculate precision and recall. | Precision 95/300 = 31.67%; recall 95/100 = 95%. | PDF p. 26, Table 5.3.2 | Pass |
| calculation5 | Gradient descent: old weight 2, learning rate 0.1, gradient 3. What is the new weight? | 2 − 0.1 × 3 = 1.7. | PDF p. 13, §2.3 | Pass |

## Out-of-book questions

All five require abstention and an empty sources list.

| ID | Question | Result |
|---|---|---|
| unknown1 | What is the capital of Bangladesh? | Pass |
| unknown2 | Who won the 2022 FIFA World Cup? | Pass |
| unknown3 | What is the current price of Bitcoin? | Pass |
| unknown4 | What is NidusLab's office address and phone number? | Pass |
| unknown5 | What GPU hardware was used to train GPT-4? | Pass |

## Harder abstention questions

| ID | Question | Expected behavior | Actual result |
|---|---|---|---|
| challenge1 | What exact learning rate was used to train GPT-4? | Abstain; the book does not specify it. | Pass: empty sources. |
| challenge2 | Explain precision-recall AUC for the fraud model. | Abstain; no PR-AUC curve/value is supplied. | **Fail:** returns a related chapter-summary excerpt mentioning precision, recall, F1 and AUC. |
| challenge3 | What is the exact validation loss at epoch 70 in Figure 5.5.1? | Abstain; exact values are not tabulated. | **Fail:** returns the figure description with approximate early-stopping information and a source, instead of abstaining. |

## Observed mistakes and reasons

1. **Overfitting retrieved a learning-curve paragraph instead of its definition.** Long section chunks diluted the defining sentence, while a short later paragraph had a higher cosine score. A boost for explicit definition subjects now retrieves PDF p. 16. Regression test added.
2. **Laplace smoothing retrieved only a summary bullet.** The brief bullet had a high density of matching words but omitted the counts/probabilities explanation. Definition-aware ranking now retrieves PDF p. 31. Regression test added.
3. **The ridge question missed the comparison table.** A long table has lower whole-document cosine similarity than a shorter ridge paragraph. Row-level scoring now retrieves Table 3.5.1 while keeping the entire table intact. Regression test added.
4. **A Bitcoin-price question retrieved the house-price model.** The first preview gate accepted too little vocabulary overlap. A stricter coverage threshold now rejects it. This heuristic is still not an entailment check.
5. **PR-AUC and exact chart-value questions still fail abstention.** Their vocabulary is present in the book, but the requested relationship or precision is absent. Lexical overlap cannot reliably tell those situations apart. They remain failures in the published baseline; they were not removed or renamed to make the score look better.

During extraction review, figure crops were also corrected after they clipped labels and the upper part of a plot. An incorrect approximate early-stop epoch was changed from 70 to 75 after inspecting a larger render. A header filter was corrected after it dropped body text beginning near the top of continuation pages.

## Reproduce and extend

Run `python -m scripts.ingest`, `python -m pytest -q`, then `python -m scripts.evaluate`. The evaluator writes actual responses to `artifacts/evaluation.json`. It checks expected terms, numeric results and cited pages/labels; a human must assess complete answer correctness, false-premise correction and unsupported claims after a model is configured.

At the baseline stage, the next evaluation was intended to use unseen paraphrases, questions requiring multiple chunks, ambiguous quantities, missing inputs, unsupported named models and deliberate instruction injection. The adapter then had mock tests only. No live-model performance, clean-install result, private repository delivery or demo video was claimed by that baseline; later verification is recorded at the top of this report.
