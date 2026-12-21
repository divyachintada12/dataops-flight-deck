"""Reproducible document-level retrieval and answer evaluation (offline by default)."""
from __future__ import annotations
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import csv
import json
import math
from pathlib import Path
from statistics import mean, median
from time import perf_counter
import numpy as np
from ingest import ROOT, DEFAULT_INDEX, DEFAULT_DOCS
from rag_pipeline import PolicyRAG, REFUSAL
from copilot import Copilot

DEFAULT_QUESTIONS = ROOT / "tests" / "evaluation_questions.json"
DEFAULT_REPORTS = ROOT / "reports"

def ranked_documents(retrieved, k):
    """Interleave per-clause rankings, de-duplicate documents, then truncate."""
    docs=[]
    for i in range(max((len(x) for x in retrieved), default=0)):
        for hits in retrieved:
            if i < len(hits):
                doc=hits[i].source
                if doc not in docs:
                    docs.append(doc)
                    if len(docs)==k:
                        return docs
    return docs

def retrieval_metrics(ranked, relevant, k):
    if not relevant:
        return dict(recall_at_k=None, precision_at_k=None, mrr_at_k=None, ndcg_at_k=None)
    r=set(relevant)
    found=[int(d in r) for d in ranked[:k]]
    dcg=sum(x/math.log2(i+2) for i,x in enumerate(found))
    idcg=sum(1/math.log2(i+2) for i in range(min(k,len(r))))
    return dict(recall_at_k=sum(found)/len(r), precision_at_k=sum(found)/k,
        mrr_at_k=next((1/(i+1) for i,x in enumerate(found) if x),0),
        ndcg_at_k=dcg/idcg)

def verify_quote(evidence, rag, docs):
    """Exact provenance: quote matches stored chunk AND original Markdown line."""
    chunk=rag.by_id.get(evidence.chunk_id)
    if chunk is None or chunk.source!=evidence.source:
        return False
    if not any(p.line==evidence.line and p.text==evidence.quote for p in chunk.passages):
        return False
    path=docs / evidence.source
    if not path.is_file():
        return False
    lines=path.read_text(encoding="utf-8").splitlines()
    return (0 < evidence.line <= len(lines) and
            lines[evidence.line-1].strip().removeprefix("- ").strip()==evidence.quote)

def evaluate(rag, questions_path, docs=DEFAULT_DOCS, k=5):
    cases=json.loads(Path(questions_path).read_text(encoding="utf-8"))
    rows=[]
    pipeline = Copilot(rag, memory=False) if rag.answer_mode=="extractive" else rag
    for case in cases:
        answer=pipeline.answer(case["question"])
        relevant=case["sources"]
        expected_refusal=case["category"]=="unanswerable"
        ranked=ranked_documents(answer.retrieved,k)
        retrieval=retrieval_metrics(ranked,relevant,k)
        citations=[e.source for e in answer.evidence]
        evidence_hits=[f for f in case["facts"] if f.lower() in answer.answer.lower()]
        fact_recall=len(evidence_hits)/len(case["facts"]) if case["facts"] else None
        provenance=[verify_quote(e,rag,Path(docs)) for e in answer.evidence]
        faithfulness=mean(provenance) if provenance else None
        matches_refusal=answer.refused and answer.answer==REFUSAL
        success=matches_refusal if expected_refusal else (
            not answer.refused and set(relevant).issubset(citations)
            and fact_recall==1 and faithfulness==1)
        if success:
            failure=""
        elif expected_refusal:
            failure="false_accept"
        elif retrieval["recall_at_k"]<1:
            failure="retrieval_miss"
        elif answer.refused:
            failure="false_refusal_after_retrieval"
        elif fact_recall!=1:
            failure="incomplete_or_wrong_evidence"
        elif faithfulness!=1:
            failure="citation_provenance_failure"
        else:
            failure="wrong_source"
        all_hits=[h for per_clause in answer.retrieved for h in per_clause]
        top_dense=max((h.dense for h in all_hits),default=None)
        top_bm25=max((h.bm25 for h in all_hits),default=None)
        top_rerank=max((h.rerank for h in all_hits),default=None)
        rows.append({**case,**retrieval,"ranked_documents":ranked,
            "answer":answer.answer,"refused":answer.refused,"reason":answer.reason,
            "expected_refusal":expected_refusal,"correct":bool(success),"failure":failure,
            "fact_recall":fact_recall,"missing_facts":[x for x in case["facts"] if x not in evidence_hits],
            "faithfulness_proxy":faithfulness,"citations":citations,"top_dense":top_dense,
            "top_bm25":top_bm25,"top_rerank":top_rerank,"retrieval_ms":answer.retrieval_ms,
            "latency_ms":answer.latency_ms,"diagnostics":answer.to_dict()})
    return rows

def safe_mean(rows,key):
    values=[r[key] for r in rows if r[key] is not None]
    return mean(values) if values else None

def summarize(rows):
    answerable=[r for r in rows if not r["expected_refusal"]]
    unanswerable=[r for r in rows if r["expected_refusal"]]
    return {
        "count":len(rows),"correct":sum(r["correct"] for r in rows),
        "accuracy":safe_mean(rows,"correct"),
        "recall_at_k":safe_mean(answerable,"recall_at_k"),
        "precision_at_k":safe_mean(answerable,"precision_at_k"),
        "mrr_at_k":safe_mean(answerable,"mrr_at_k"),
        "ndcg_at_k":safe_mean(answerable,"ndcg_at_k"),
        "fact_recall":safe_mean(answerable,"fact_recall"),
        "faithfulness_proxy":safe_mean(rows,"faithfulness_proxy"),
        "refusal_recall":safe_mean(unanswerable,"refused"),
        "false_accept_rate":None if not unanswerable else mean(not r["refused"] for r in unanswerable),
        "false_refusal_rate":safe_mean(answerable,"refused"),
        "retrieval_p50_ms":median([r["retrieval_ms"] for r in rows]),
        "retrieval_p95_ms":float(np.percentile([r["retrieval_ms"] for r in rows],95)),
        "latency_p50_ms":median([r["latency_ms"] for r in rows]),
        "latency_p95_ms":float(np.percentile([r["latency_ms"] for r in rows],95)),
    }

def pct(x):
    return "N/A" if x is None else f"{x:.1%}"

def num(x):
    return "N/A" if x is None else f"{x:.3f}"

def md(text):
    return str(text).replace("|","\\|").replace("\n"," / ")

def write_reports(rows, rag, output, k, questions_path, load_ms):
    output.mkdir(parents=True,exist_ok=True)
    summary=summarize(rows)
    groups=defaultdict(list)
    for r in rows:groups[r["category"]].append(r)
    stamp=datetime.now(timezone.utc).isoformat()
    config={"backend":rag.backend,"model":rag.manifest["embedding_model"],
            "answer_mode":rag.answer_mode,"cross_encoder":rag.cross is not None,
            "min_dense":rag.min_dense,"min_coverage":rag.min_coverage,"top_k":k,
            "question_file":Path(questions_path).name,"index_load_ms":load_ms,
            "document_count":len(rag.manifest["source_hashes"]),"chunk_count":len(rag.chunks)}
    (output/"evaluation_results.json").write_text(json.dumps(
        {"run_utc":stamp,"config":config,"summary":summary,"by_category":{c:summarize(v) for c,v in groups.items()},"cases":rows},
        indent=2),encoding="utf-8")
    with (output/"evaluation_results.csv").open("w",newline="",encoding="utf-8") as fp:
        fields=[k for k in rows[0] if k!="diagnostics"]
        writer=csv.DictWriter(fp,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        for r in rows:
            writer.writerow({k:json.dumps(r[k]) if isinstance(r[k],list) else r[k] for k in fields})
    lines=[
        "# DataOps Flight Deck — Evaluation report","",
        "**Measured execution, not estimated results.**", "",
        f"- UTC run: {stamp}",f"- Test set: {Path(questions_path).name} ({len(rows)} cases)",
        f"- Corpus: {config['document_count']} indexed Markdown documents, {config['chunk_count']} chunks",
        f"- Embeddings: {config['model']}; answer mode: {rag.answer_mode}; cross-encoder: {config['cross_encoder']}",
        f"- Top-k: {k}; dense cosine gate: {rag.min_dense}; passage term coverage gate: {rag.min_coverage:.0%}",
        f"- Index/model initialization: {load_ms:.2f} ms (excluded from per-query latency)",
        "", "## Overall metrics","",
        "| Metric | Observed | Interpretation |","|---|---:|---|",
        f"| End-to-end accuracy | {summary['correct']}/{summary['count']} ({pct(summary['accuracy'])}) | Correct refusal, or all gold facts + required citations + verified provenance |",
        f"| Document Recall@{k} | {pct(summary['recall_at_k'])} | Fraction of required source docs retrieved, averaged over answerable queries |",
        f"| Document Precision@{k} | {pct(summary['precision_at_k'])} | Relevant docs divided by {k}; missing positions count as nonrelevant |",
        f"| MRR@{k} | {num(summary['mrr_at_k'])} | Reciprocal rank of first relevant doc |",
        f"| nDCG@{k} | {num(summary['ndcg_at_k'])} | Binary-relevance ranking quality |",
        f"| Gold fact recall | {pct(summary['fact_recall'])} | Exact case-insensitive expected substrings; refused answerable queries score 0 |",
        f"| Quote faithfulness proxy | {pct(summary['faithfulness_proxy'])} | Verified exact source quotes among non-refusals only; NOT semantic entailment |",
        f"| Unanswerable refusal recall | {pct(summary['refusal_recall'])} | Unanswerable queries correctly refused |",
        f"| False acceptance rate | {pct(summary['false_accept_rate'])} | Unanswerable queries incorrectly answered |",
        f"| False refusal rate | {pct(summary['false_refusal_rate'])} | Answerable queries refused |",
        f"| Retrieval p50 / p95 | {summary['retrieval_p50_ms']:.2f} / {summary['retrieval_p95_ms']:.2f} ms | Includes ranking/evidence checks |",
        f"| End-to-end p50 / p95 | {summary['latency_p50_ms']:.2f} / {summary['latency_p95_ms']:.2f} ms | In-process; excludes UI and initialization |","",
        "## Category results","", "| Category | Correct | Recall@k | MRR | Fact recall | Refusals |","|---|---:|---:|---:|---:|---:|"]
    for category, group in groups.items():
        s=summarize(group)
        lines.append(f"| {category} | {s['correct']}/{s['count']} | {pct(s['recall_at_k'])} | {num(s['mrr_at_k'])} | {pct(s['fact_recall'])} | {sum(r['refused'] for r in group)}/{len(group)} |")
    lines.extend(["","## Per-question results","","| ID | Category | Result | Recall@k | Fact recall | Dense max | BM25 max | Rerank max | Latency (ms) |","|---|---|---|---:|---:|---:|---:|---:|---:|"])
    for r in rows:
        lines.append(f"| {r['id']} | {r['category']} | {'PASS' if r['correct'] else 'FAIL'} | {pct(r['recall_at_k'])} | {pct(r['fact_recall'])} | {num(r['top_dense'])} | {num(r['top_bm25'])} | {num(r['top_rerank'])} | {r['latency_ms']:.2f} |")
    lines.extend(["","## Failure analysis",""])
    failures=[r for r in rows if not r["correct"]]
    if not failures:
        lines.append("No failures were observed in this small test run. This is not a guarantee of production reliability.")
    for r in failures:
        lines.extend([f"### {r['id']} — {r['failure']}",f"- Query: {r['question']}",
            f"- Expected sources: {', '.join(r['sources']) or 'none'}",
            f"- Retrieved documents: {', '.join(r['ranked_documents']) or 'none'}",
            f"- Missing facts: {', '.join(r['missing_facts']) or 'none'}",
            f"- Answer: {r['answer']}", f"- Gate reason: {r['reason']}",""])
    lines.extend(["","## Interpretation and next steps","",
        "- The corpus and gold queries were developed together. During development the 15-question suite was inspected and retrieval/intent checks were revised; performance is a development benchmark, not a held-out test.",
        "- A separate challenge set probes additional phrasing and out-of-scope conditions. Run it with --questions tests/challenge_questions.json --output reports/challenge.",
        "- Refusal requires support for every detected clause. Related words, an exact quote, or high cosine similarity do not prove that a question is logically answered.",
        "- Explicit quantitative evidence checks help distinguish numeric thresholds from related but non-answering policy passages; strict term coverage can still reject valid paraphrases.",
        "- Next: collect independently written employee questions, label section-level relevance, calibrate thresholds on a distinct development set, compare dense-only/BM25-only/hybrid ablations, and manually assess relevance, entailment, contradictory policies and exceptions.",
        "- Production needs authentication, document ACL enforcement before retrieval, redaction, governance, policy versioning, conflict resolution, abuse monitoring and privacy review. The fictional corpus is not enterprise policy advice.",
        "- Pretrained SentenceTransformer, CrossEncoder, and optional LLM modes are not represented by a default LSA run. Rerun the evaluator with those modes before making performance claims.",
        "", "## Answer and citation audit",""])
    for r in rows:
        lines.extend([f"### {r['id']}: {r['question']}",f"- Expected: {', '.join(r['facts']) or REFUSAL}",
                      f"- Retrieved: {', '.join(r['ranked_documents']) or 'none'}",
                      f"- Output: {md(r['answer'])}",f"- Reason: {r['reason']}",""])
    (output/"evaluation_report.md").write_text("\n".join(lines).rstrip()+"\n",encoding="utf-8")
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--questions",type=Path,default=DEFAULT_QUESTIONS)
    p.add_argument("--index-dir",type=Path,default=DEFAULT_INDEX)
    p.add_argument("--docs",type=Path,default=DEFAULT_DOCS)
    p.add_argument("--output",type=Path,default=DEFAULT_REPORTS)
    p.add_argument("--top-k",type=int,default=5)
    p.add_argument("--min-dense",type=float)
    p.add_argument("--min-coverage",type=float,default=1.)
    p.add_argument("--cross-encoder",action="store_true")
    p.add_argument("--answer-mode",choices=["extractive","llm"],default="extractive")
    p.add_argument("--strict",action="store_true",help="Return exit code 1 if any case fails.")
    a=p.parse_args()
    t=perf_counter()
    rag=PolicyRAG(a.index_dir,top_k=a.top_k,min_dense=a.min_dense,min_coverage=a.min_coverage,
                  cross_encoder=a.cross_encoder,answer_mode=a.answer_mode)
    load_ms=(perf_counter()-t)*1000
    rows=evaluate(rag,a.questions,a.docs,a.top_k)
    summary=write_reports(rows,rag,a.output,a.top_k,a.questions,load_ms)
    print(json.dumps(summary,indent=2))
    print(f"Reports saved to {a.output}")
    return int(a.strict and summary["correct"]!=summary["count"])

if __name__=="__main__":
    raise SystemExit(main())
