"""Compare retrieval-only dense, BM25 and hybrid on the same gold queries."""
import argparse
import json
from pathlib import Path
from statistics import mean
from time import perf_counter
from eval import ranked_documents, retrieval_metrics, DEFAULT_QUESTIONS, DEFAULT_REPORTS
from ingest import DEFAULT_INDEX
from rag_pipeline import PolicyRAG
from text_utils import clauses

def compare(index_dir=DEFAULT_INDEX, questions=DEFAULT_QUESTIONS, output=DEFAULT_REPORTS, cross_encoder=False):
    rows=[]
    cases=[c for c in json.loads(Path(questions).read_text()) if c["sources"]]
    if not cases:
        raise ValueError("Need at least one answerable case with gold sources.")
    for mode in ["dense","bm25","hybrid"]:
        rag=PolicyRAG(index_dir,retrieval_mode=mode,cross_encoder=cross_encoder and mode=="hybrid")
        details=[]
        for case in cases:
            start=perf_counter()
            retrieved=[rag.retrieve(part) for part in clauses(case["question"])]
            latency=(perf_counter()-start)*1000
            ranking=ranked_documents(retrieved,5)
            m=retrieval_metrics(ranking,case["sources"],5)
            details.append({"id":case["id"],"gold":case["sources"],"ranked_docs":ranking,
              "recall_at_1":retrieval_metrics(ranking,case["sources"],1)["recall_at_k"],
              "recall_at_3":retrieval_metrics(ranking,case["sources"],3)["recall_at_k"],
              **m,"retrieval_ms":latency})
        rows.append({"mode":mode,"embedding_backend":rag.backend,"cross_encoder":rag.cross is not None,
                     **{key:mean(d[key] for d in details) for key in
                        ["recall_at_1","recall_at_3","recall_at_k","precision_at_k","mrr_at_k","ndcg_at_k","retrieval_ms"]},
                     "cases":details})
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    data={"questions_file":Path(questions).name,"answerable_cases":len(cases),"runs":rows}
    (output/"retrieval_comparison.json").write_text(json.dumps(data,indent=2))
    lines=["# Retrieval ablation — DataOps Flight Deck","",
           f"Same {len(cases)} answerable queries, gold documents, query decomposition and top-5 document ranking. Retrieval only; excludes evidence gating, generation and model initialization.","",
           "| Mode | Recall@1 | Recall@3 | Recall@5 | Precision@5 | MRR@5 | nDCG@5 | Mean ms |","|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        lines.append(f"| {r['mode']} | {r['recall_at_1']:.1%} | {r['recall_at_3']:.1%} | {r['recall_at_k']:.1%} | {r['precision_at_k']:.1%} | {r['mrr_at_k']:.3f} | {r['ndcg_at_k']:.3f} | {r['retrieval_ms']:.2f} |")
    lines.extend(["","These are measured development results, not a claim that hybrid always improves retrieval. A small synthetic corpus can make several methods tie. Mean timings may vary between runs.",""])
    (output/"retrieval_comparison.md").write_text("\n".join(lines))
    print("\n".join(lines))
    return data

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--index-dir",type=Path,default=DEFAULT_INDEX)
    p.add_argument("--questions",type=Path,default=DEFAULT_QUESTIONS)
    p.add_argument("--output",type=Path,default=DEFAULT_REPORTS)
    p.add_argument("--cross-encoder",action="store_true")
    a=p.parse_args()
    compare(a.index_dir,a.questions,a.output,a.cross_encoder)
