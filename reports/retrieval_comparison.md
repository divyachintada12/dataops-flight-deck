# Retrieval ablation — DataOps Flight Deck

Same 10 answerable queries, gold documents, query decomposition and top-5 document ranking. Retrieval only; excludes evidence gating, generation and model initialization.

| Mode | Recall@1 | Recall@3 | Recall@5 | Precision@5 | MRR@5 | nDCG@5 | Mean ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| dense | 75.0% | 100.0% | 100.0% | 30.0% | 1.000 | 1.000 | 1.02 |
| bm25 | 75.0% | 100.0% | 100.0% | 30.0% | 1.000 | 1.000 | 0.84 |
| hybrid | 75.0% | 100.0% | 100.0% | 30.0% | 1.000 | 1.000 | 0.83 |

These are measured development results, not a claim that hybrid always improves retrieval. A small synthetic corpus can make several methods tie. Mean timings may vary between runs.
