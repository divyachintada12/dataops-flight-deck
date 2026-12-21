# DataOps Flight Deck — Project documentation

## Business problem
When a critical dashboard is stale, an on-call engineer needs to identify the correct SLA, possible severity, notification recipient, and next action from many policies. A missing or misunderstood policy can lead to an incorrect response. Flight Deck retrieves evidence and applies explicit, fictional rules to simulated incident facts.

## Solution and differentiation
- Enterprise Q&A over 15 fictional Markdown policies and two public technical reference summaries, including traditional HR, IT, expenses, and remote/onboarding topics.
- Dynamic incident simulator with user-selected dashboard tier and freshness delay.
- Deterministic severity derived from retrieved policy excerpts: NORMAL, WATCH, SEV-2 and SEV-3.
- Source-backed action list, stakeholder message draft with unknown recovery time, downloadable decision trace.
- Retrieval inspector and evaluation lab for reproducibility.

## Pipeline
1. Generate and load the Markdown documents. Split on sections, chunk into a 64-word target with a target 18-word overlap; entire policy lines are retained for citation provenance.
2. Persist normalized dense vectors as an NPZ matrix with manifest JSON. Baseline uses TF-IDF + truncated SVD, optional pretrained SentenceTransformer. Build a FAISS IndexFlatIP for exact cosine search and separate Okapi BM25 sparse scores.
3. Split explicit independent clauses; retrieve candidates in dense and BM25 channels; fuse using reciprocal rank fusion (RRF, k=60). Rerank using 30% cosine, 20% normalized BM25, 40% query term coverage, 10% normalized RRF. Optional cross-encoder supplements this score, never establishes absolute confidence.
4. Gate each query clause on dense similarity (0.20 LSA / initial 0.28 pretrained), positive BM25, default full normalized term coverage across the candidate passage/title, at least 50% body support, and appropriate quantity/time answer shape. If any part fails, return exactly "I could not find this in our docs."
5. A LangGraph workflow runs a LangChain retriever and routes failed evidence checks to a single vocabulary rewrite or refusal. Session checkpoints retain severity for limited follow-ups. Opting in to OpenRouter sends the resolved question and excerpts through a LangChain prompt asking for one concise summary per ID, preserving conditions and quantities. The app attaches the original citations and falls back to excerpts on errors or failed validation. The prompt and checks are in `copilot.py`.
6. Simulator retrieves the dashboard SLA and incident severity rule, parses exact supported policy grammar, applies thresholds to simulated inputs, and retrieves the resulting escalation, Airflow investigation and communication requirements. Unknown rule format, missing evidence, or inconsistent thresholds means fail closed. The classifier is not an ML severity predictor. It applies retrieved rules deterministically.
7. Measure retrieval and answer quality separately. Use source-specific gold facts, citation provenance, latency and false accepts/refusals.

## Evaluation
The 15-case set contains five direct, five multi-document and five unanswerable questions. The queries and corpus were developed together; the accuracy is a development metric, not held-out performance. Additional challenge cases explore paraphrases, unknown conditions, ambiguous approval and notification questions, unspecified incident severity, and public technical documentation. Quote faithfulness is a deterministic exact-source proxy; it is not human or model-judged entailment.

The retrieval ablation holds query decomposition, gold source lists, top-k and corpus fixed. Dense and BM25 modes rank only their respective channels, while hybrid fuses and reranks. Measure document Recall@1/3/5, Precision@5, MRR@5, nDCG@5 and retrieval-only elapsed time. Ties are legitimate. A larger independent question set, section-level relevance labels, and calibrated thresholds are necessary for more useful conclusions.

See the measured CSV, JSON and Markdown reports in reports/. The original Airflow paraphrase failed term coverage. After observing that failure, we added a bounded rewrite of terms such as “running late” to “delayed”. Both the original and rewritten searches appear in the workflow steps. The MiniLM reports in `reports/minilm` measure local graph execution with generation disabled. A target of high refusal accuracy can trade off answer coverage.

## Test evidence
The suite checks the 15 cases, chunk overlap, exact-source provenance, threshold boundaries, alternate dashboard tier, missing policy rules, refusal of unsupported questions, and all retrieval modes. The policy mutation test updates the critical SLA in a temporary corpus from 60 minutes to 90 minutes, rebuilds the index, and verifies that the classification changes. The Streamlit smoke test exercises normal, watch, SEV-2, SEV-3, direct, multi-document and unsupported cases.

## Production roadmap
Authentication, document-level ACLs, authoritative policy ownership and version metadata, conflict detection and precedence, semantic entailment, broader prompt-injection defenses, live integration with approved read-only incident sources, human approval for actions, evaluation with independently authored data, and operational monitoring. These are future work. No actual ticket, notification or system change is initiated by this demonstration.


## Source attribution
The public reference summaries were written from the official [Apache Airflow troubleshooting guide](https://airflow.apache.org/docs/apache-airflow/stable/troubleshooting.html), [Databricks billable usage reference](https://docs.databricks.com/aws/en/admin/system-tables/billing), and [Databricks cost monitoring guide](https://docs.databricks.com/aws/en/admin/usage/system-tables), reviewed December 20, 2026. The UI links the indexed summaries to their vendor documentation. The internal policy corpus remains simulated.

## Live generation validation
The original Airflow investigation and SEV-2 escalation question passed a live OpenRouter test through the Streamlit interface, producing both policy citations. Full evaluation reports measure local execution. The separate mocked transport tests cover valid and invalid generation responses and provider failures. OpenRouter summaries are checked for citation IDs and selected text constraints, which do not prove semantic entailment.
