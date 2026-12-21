# DataOps Flight Deck — Evaluation report

**Measured execution, not estimated results.**

- UTC run: 2026-12-20T17:23:25.087106+00:00
- Test set: challenge_questions.json (11 cases)
- Corpus: 17 indexed Markdown documents, 47 chunks
- Embeddings: sentence-transformers/all-MiniLM-L6-v2; answer mode: extractive; cross-encoder: False
- Top-k: 5; dense cosine gate: 0.28; passage term coverage gate: 100%
- Index/model initialization: 2597.58 ms (excluded from per-query latency)

## Overall metrics

| Metric | Observed | Interpretation |
|---|---:|---|
| End-to-end accuracy | 11/11 (100.0%) | Correct refusal, or all gold facts + required citations + verified provenance |
| Document Recall@5 | 100.0% | Fraction of required source docs retrieved, averaged over answerable queries |
| Document Precision@5 | 20.0% | Relevant docs divided by 5; missing positions count as nonrelevant |
| MRR@5 | 1.000 | Reciprocal rank of first relevant doc |
| nDCG@5 | 1.000 | Binary-relevance ranking quality |
| Gold fact recall | 100.0% | Exact case-insensitive expected substrings; refused answerable queries score 0 |
| Quote faithfulness proxy | 100.0% | Verified exact source quotes among non-refusals only; NOT semantic entailment |
| Unanswerable refusal recall | 100.0% | Unanswerable queries correctly refused |
| False acceptance rate | 0.0% | Unanswerable queries incorrectly answered |
| False refusal rate | 0.0% | Answerable queries refused |
| Retrieval p50 / p95 | 6.12 / 63.47 ms | Includes ranking/evidence checks |
| End-to-end p50 / p95 | 6.81 / 65.50 ms | In-process; excludes UI and initialization |

## Category results

| Category | Correct | Recall@k | MRR | Fact recall | Refusals |
|---|---:|---:|---:|---:|---:|
| direct | 5/5 | 100.0% | 1.000 | 100.0% | 0/5 |
| unanswerable | 6/6 | N/A | N/A | N/A | 6/6 |

## Per-question results

| ID | Category | Result | Recall@k | Fact recall | Dense max | BM25 max | Rerank max | Latency (ms) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| C01 | direct | PASS | 100.0% | 100.0% | 0.784 | 11.778 | 0.935 | 122.85 |
| C02 | direct | PASS | 100.0% | 100.0% | 0.520 | 17.435 | 0.856 | 8.15 |
| C03 | direct | PASS | 100.0% | 100.0% | 0.723 | 11.659 | 0.917 | 7.71 |
| C04 | unanswerable | PASS | N/A | N/A | 0.734 | 17.934 | 0.749 | 7.43 |
| C05 | unanswerable | PASS | N/A | N/A | 0.441 | 6.848 | 0.650 | 5.60 |
| C06 | unanswerable | PASS | N/A | N/A | 0.680 | 14.370 | 0.771 | 5.76 |
| C07 | unanswerable | PASS | N/A | N/A | 0.399 | 2.896 | 0.790 | 6.81 |
| C08 | unanswerable | PASS | N/A | N/A | 0.385 | 2.711 | 0.801 | 5.48 |
| C09 | unanswerable | PASS | N/A | N/A | 0.504 | 10.589 | 0.839 | 6.68 |
| C10 | direct | PASS | 100.0% | 100.0% | 0.714 | 21.938 | 0.914 | 8.02 |
| C11 | direct | PASS | 100.0% | 100.0% | 0.813 | 17.088 | 0.944 | 6.44 |

## Failure analysis

No failures were observed in this small test run. This is not a guarantee of production reliability.

## Interpretation and next steps

- The corpus and gold queries were developed together. During development the 15-question suite was inspected and retrieval/intent checks were revised; performance is a development benchmark, not a held-out test.
- A separate challenge set probes additional phrasing and out-of-scope conditions. Run it with --questions tests/challenge_questions.json --output reports/challenge.
- Refusal requires support for every detected clause. Related words, an exact quote, or high cosine similarity do not prove that a question is logically answered.
- Explicit quantitative evidence checks help distinguish numeric thresholds from related but non-answering policy passages; strict term coverage can still reject valid paraphrases.
- Next: collect independently written employee questions, label section-level relevance, calibrate thresholds on a distinct development set, compare dense-only/BM25-only/hybrid ablations, and manually assess relevance, entailment, contradictory policies and exceptions.
- Production needs authentication, document ACL enforcement before retrieval, redaction, governance, policy versioning, conflict resolution, abuse monitoring and privacy review. The fictional corpus is not enterprise policy advice.
- Pretrained SentenceTransformer, CrossEncoder, and optional LLM modes are not represented by a default LSA run. Rerun the evaluator with those modes before making performance claims.

## Answer and citation audit

### C01: Where should I look if an Airflow job is running late?
- Expected: task logs, upstream dependency status
- Retrieved: airflow_runbook.md, reference_airflow_troubleshooting.md, data_freshness.md
- Output: - To investigate a delayed Airflow DAG, check the latest task logs, upstream dependency status and scheduler health before retrying a task. [airflow_runbook.md, line 3]
- Reason: supported_by_cited_excerpts

### C02: Can I roll over PTO to next year?
- Expected: 5 unused PTO days, March 31
- Retrieved: hr_pto.md, schema_change.md, expenses_general.md
- Output: - Employees may carry over up to 5 unused PTO days into the next calendar year; carried-over days expire on March 31. [hr_pto.md, line 6]
- Reason: supported_by_cited_excerpts

### C03: Can I share VPN credentials?
- Expected: Do not share VPN credentials
- Retrieved: it_vpn.md, it_passwords.md
- Output: - Do not share VPN credentials or use an unapproved VPN service for company work. [it_vpn.md, line 9]
- Reason: supported_by_cited_excerpts

### C04: What is the Databricks daily cost anomaly threshold for our European staging workspace?
- Expected: I could not find this in our docs.
- Retrieved: cloud_costs.md, reference_databricks_billing.md, data_freshness.md
- Output: I could not find this in our docs.
- Reason: insufficient_evidence_for_at_least_one_clause

### C05: What is the name of the pipeline owner for customer_events?
- Expected: I could not find this in our docs.
- Retrieved: data_freshness.md, incident_management.md, airflow_runbook.md
- Output: I could not find this in our docs.
- Reason: insufficient_evidence_for_at_least_one_clause

### C06: What is the PTO carryover limit in 2030?
- Expected: I could not find this in our docs.
- Retrieved: hr_pto.md, data_freshness.md, data_access.md
- Output: I could not find this in our docs.
- Reason: insufficient_evidence_for_at_least_one_clause

### C07: What is the approval process?
- Expected: I could not find this in our docs.
- Retrieved: cloud_costs.md, expenses_general.md, data_access.md, remote_work.md, it_devices.md
- Output: I could not find this in our docs.
- Reason: insufficient_evidence_for_at_least_one_clause

### C08: Who should I notify?
- Expected: I could not find this in our docs.
- Retrieved: stakeholder_comms.md, incident_management.md, hr_parental_leave.md, cloud_costs.md
- Output: I could not find this in our docs.
- Reason: insufficient_evidence_for_at_least_one_clause

### C09: What is the stakeholder update cadence?
- Expected: I could not find this in our docs.
- Retrieved: stakeholder_comms.md, data_freshness.md
- Output: I could not find this in our docs.
- Reason: missing_severity

### C10: How do I troubleshoot an Airflow task stuck in the queued state?
- Expected: scheduler logs, worker capacity
- Retrieved: reference_airflow_troubleshooting.md, airflow_runbook.md, incident_management.md
- Output: - To troubleshoot an Airflow task stuck in the queued state, inspect scheduler logs, confirm workers can accept tasks, and investigate executor dispatch and available worker capacity. [reference_airflow_troubleshooting.md, line 3]
- Reason: supported_by_cited_excerpts

### C11: What is the Databricks billable usage system table?
- Expected: system.billing.usage
- Retrieved: reference_databricks_billing.md, cloud_costs.md, onboarding.md, it_devices.md
- Output: - The Databricks billable usage system table is system.billing.usage. Authorized users can query it to investigate account usage across workspaces. [reference_databricks_billing.md, line 3]
- Reason: supported_by_cited_excerpts
