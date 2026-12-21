"""DataOps Flight Deck. Run: python -m streamlit run app.py"""
from pathlib import Path
import json
import os
import sys
from copilot import Copilot, DEFAULT_MODEL, valid_router_key
import pandas as pd
import streamlit as st
from ingest import ROOT, DEFAULT_INDEX, PUBLIC_REFERENCES
from rag_pipeline import PolicyRAG, REFUSAL
from incident import simulate
from rag_explorer import show_explorer

st.set_page_config(page_title="DataOps Flight Deck",page_icon="🛰️",layout="wide")
st.markdown("""
<style>
.block-container {max-width:1300px;padding-top:2rem}
h1 {font-size:2.65rem;letter-spacing:-0.065rem}
[data-testid="stMetricValue"] {font-size:2.15rem}
[data-testid="stMetric"] {background:#142237;border:1px solid #304762;border-radius:12px;padding:14px}
[data-testid="stSidebar"] {min-width:265px}
</style>
""",unsafe_allow_html=True)

@st.cache_resource
def runtime_backends():
    return set()


@st.cache_resource
def get_rag(path, stamp, cross=False):
    return PolicyRAG(Path(path),cross_encoder=cross,answer_mode="extractive")

st.sidebar.title("FLIGHT DECK")
st.sidebar.caption("Data reliability & policy intelligence")
st.sidebar.info("Fictional scenario environment. No live data, tickets, or notifications are accessed.")
ml_index = ROOT / "index_ml"
default_index = ml_index if (ml_index/"manifest.json").is_file() else DEFAULT_INDEX
index_path=Path(st.sidebar.text_input("Vector index",os.getenv("POLICY_INDEX",str(default_index)))).expanduser()
manifest=index_path/"manifest.json"
if not manifest.is_file():
    st.error("Create the index first: python generate_corpus.py && python ingest.py")
    st.stop()
cross=st.sidebar.checkbox("Neural cross-encoder",value=False,help="Optional; needs ML dependencies and model download.")
try:
    stamp=manifest.stat().st_mtime_ns
    # On macOS a late PyTorch import can abort the process after FAISS loads OpenMP.
    if (sys.platform=="darwin" and "lsa" in runtime_backends() and "torch" not in sys.modules
            and (cross or json.loads(manifest.read_text())["backend"]=="st")):
        st.error("Restart Streamlit with the MiniLM index selected at startup. Loading PyTorch after local FAISS searches can crash this Mac.")
        st.stop()
    rag=get_rag(str(index_path.resolve()),stamp,cross)
    runtime_backends().add(rag.backend)
except Exception as exc:
    st.error(f"Could not load index/ranker ({type(exc).__name__}). Check your optional dependencies or use the default local configuration.")
    st.stop()
st.sidebar.divider()
st.sidebar.metric("Documents indexed",len(rag.manifest["source_hashes"]))
st.sidebar.caption("Internal policy and public reference documents")
st.sidebar.metric("Vector chunks",len(rag.chunks))
st.sidebar.caption(f"Embedding backend: {rag.backend} · cosine gate: {rag.min_dense:.2f}")

st.title("DataOps Flight Deck")
st.caption("Simulate, diagnose and explain incidents using policy-grounded evidence.")
inc_tab,qa_tab,explorer_tab,eval_tab,docs_tab=st.tabs(["Incident simulator","Policy copilot","RAG Explorer","Evaluation lab","Policy library"])

def show_evidence(e):
    st.write(e.quote)
    st.caption(f"📄 {e.source} · {e.section} · line {e.line}")
    if e.source in PUBLIC_REFERENCES:
        st.markdown(f"[Official vendor documentation]({PUBLIC_REFERENCES[e.source]}) · Public reference summary")

def show_trace(traces):
    with st.expander("Evidence & retrieval trace"):
        st.caption("Raw cosine, BM25 and reranking scores are ranking signals, not probabilities.")
        for trace in traces:
            st.write(trace["question"], "→", trace["reason"])
            if trace.get("workflow"):
                st.caption("LangGraph · " + " → ".join(trace["workflow"]))
            for hits in trace["retrieved"]:
                if hits:
                    st.dataframe([{"document":h["source"],"section":h["section"],
                        "cosine":round(h["dense"],3),"BM25":round(h["bm25"],3),
                        "coverage":round(h["coverage"],3),"rerank":round(h["rerank"],3)} for h in hits],
                        hide_index=True,width="stretch")

with inc_tab:
    st.subheader("Mission control")
    st.caption("Change the scenario to see how the retrieved SLA and severity policy drive the decision.")
    left,right=st.columns([1,2],gap="large")
    with left:
        with st.container(border=True):
            st.markdown("**Scenario input**")
            dataset=st.selectbox("Affected dataset",["marketing_daily","orders_fact","patient_events_demo","inventory_snapshot"])
            tier=st.radio("Dashboard tier",["critical","standard"],horizontal=True,format_func=str.title)
            delay=st.slider("Freshness delay (minutes)",0,240,20,step=5)
            st.caption("All dataset names, delays and tier selections are simulated.")
    outcome=simulate(rag,dataset,delay,tier)
    with right:
        if outcome.refused:
            st.warning(REFUSAL)
            st.caption(outcome.reason)
        else:
            c1,c2,c3=st.columns(3)
            c1.metric("Status",outcome.severity)
            c2.metric("Observed delay",f"{delay} min")
            c3.metric("Retrieved SLA",f"{outcome.sla_minutes} min")
            if outcome.sla_breached:
                st.error(f"Freshness SLA breached by {delay-outcome.sla_minutes} minutes. Escalation required.")
            elif outcome.severity=="WATCH":
                st.warning(f"Watch state. {outcome.sla_minutes-delay} minutes remaining before SLA breach.")
            else:
                st.success("Within policy thresholds; routine monitoring.")
            ratio=min(1.0,delay/outcome.sla_minutes)
            st.progress(ratio,text=f"{delay}/{outcome.sla_minutes} minutes · policy-based SLA")
            st.markdown("**Policy decision evidence**")
            for source in outcome.citations[:2]:
                show_evidence(source)
    if not outcome.refused:
        st.divider()
        main,side=st.columns([3,2],gap="large")
        with main:
            st.subheader("Recommended actions")
            for i,e in enumerate(outcome.actions,1):
                with st.container(border=True):
                    st.markdown(f"**Action {i}**")
                    show_evidence(e)
        with side:
            st.subheader("Stakeholder draft")
            if outcome.draft:
                st.code(outcome.draft,language=None,wrap_lines=True)
                st.download_button("Download draft",outcome.draft,file_name="simulated_incident_update.txt",mime="text/plain",width="stretch")
            else:
                st.info("No escalation message required by the retrieved rule.")
            st.caption("Read-only recommendation; no message or incident ticket is sent.")
            st.download_button("Export incident decision",json.dumps(outcome.to_dict(),indent=2),
                               file_name="incident_trace.json",mime="application/json",width="stretch")
    show_trace(outcome.trace)

with qa_tab:
    st.subheader("Ask about company policies")
    st.caption("Search simulated DataOps, IT, and employee policies plus official technical reference summaries. Ask about procedures, limits, approvals, or incident response.")
    ready = valid_router_key()
    model = os.getenv("OPENROUTER_MODEL") or DEFAULT_MODEL
    online = st.toggle("Generate with OpenRouter", disabled=not ready,
                       help="Sends the resolved question and matched policy excerpts to OpenRouter. API credits may be used.")
    online = online and ready
    if not ready and os.getenv("OPENROUTER_API_KEY"):
        st.warning("Check OPENROUTER_API_KEY in .streamlit/secrets.toml. Use the full sk-or-v1- key from OpenRouter, then restart Streamlit. Local search is available.")
    elif not ready:
        st.caption("Local cited answers active. Set OPENROUTER_API_KEY in .streamlit/secrets.toml and restart to enable generation.")
    elif online:
        st.caption(f"{model} · Questions and matching excerpts go to OpenRouter. API charges may apply.")
    config = (str(index_path.resolve()),stamp,cross,online,model)
    if st.session_state.get("graph_config") != config:
        st.session_state["graph_config"] = config
        st.session_state["copilot"] = Copilot(rag, online=online)
        st.session_state.pop("qa_result",None)
    def reset_chat():
        for key in ("copilot", "graph_config", "qa_result", "question"):
            st.session_state.pop(key,None)
    st.button("New conversation",on_click=reset_chat)
    def choose(question):
        st.session_state["question"] = question
        st.session_state.pop("qa_result", None)

    examples = [
        ("Airflow investigation and escalation", "How do I investigate a delayed Airflow DAG and what is the SEV-2 escalation?"),
        ("Dashboard freshness SLA", "What is the dashboard freshness SLA?"),
        ("Cloud cost thresholds", "What is the Databricks daily cost anomaly?"),
        ("Production data access", "What is the production database access approval?"),
        ("Password requirements", "What is the password character requirement?"),
        ("PTO carryover", "What is the policy for carrying over unused PTO?"),
        ("Airflow queued tasks", "How do I troubleshoot an Airflow task stuck in the queued state?"),
        ("Databricks billing table", "What is the Databricks billable usage system table?"),
    ]
    with st.expander("Try an example question", expanded=not bool(st.session_state.get("qa_result"))):
        st.caption("Select a question to fill the search box, or enter your own below.")
        for topic, question_text in examples:
            st.button(question_text, key=f"example_{topic}", on_click=choose,
                      args=(question_text,), width="stretch")
        st.caption("For live system status, personal information, or future costs, the copilot will ask for more context or decline if the policies lack evidence.")
    with st.form("qa"):
        question=st.text_area("Question",key="question",height=100,max_chars=1200,placeholder="What is the dashboard freshness SLA?")
        asked=st.form_submit_button("Search policies",type="primary",width="stretch")
    if asked:
        with st.spinner("Searching and validating evidence…"):
            st.session_state["qa_result"]=st.session_state["copilot"].answer(question)
    result=st.session_state.get("qa_result")
    if result:
        if result.resolved_question != result.question:
            st.text(f"Searched for “{result.resolved_question}”")
        if online and not result.refused and not result.summaries:
            st.warning(f"OpenRouter returned no usable summary ({result.generation_status}). Showing local evidence.")
        if result.summaries:
            st.markdown("**Answer**")
            for i, summary in enumerate(result.summaries,1):
                st.text(f"{summary} [{i}]")
            st.caption("Compare each generated statement with the corresponding policy excerpt below.")
        if not result.refused and "SEV-" in result.resolved_question.upper():
            st.caption("Try a follow-up such as “And the stakeholder update cadence?”")
        if result.refused:
            st.warning(result.answer)
            if result.reason=="missing_severity":
                st.info("Specify SEV-2 or SEV-3 to get the matching update instructions.")
            for detail in result.clause_details:
                if not detail["candidate_count"]:
                    st.text(f'Insufficient evidence for “{detail["clause"]}”')
        else:
            for i,e in enumerate(result.evidence,1):
                with st.container(border=True):
                    st.markdown(f"**Source {i}**")
                    show_evidence(e)
        a,b,c=st.columns(3)
        a.metric("Decision","Refused" if result.refused else "Cited")
        b.metric("Source documents",len({e.source for e in result.evidence}))
        c.metric("Response time",f"{result.latency_ms:.2f} ms")
        show_trace([result.to_dict()])
        st.download_button("Export Q&A trace",json.dumps(result.to_dict(),indent=2),file_name="qa_trace.json",mime="application/json")

with explorer_tab:
    show_explorer(rag, (str(index_path.resolve()), stamp, cross, model), ready, model)

with eval_tab:
    st.subheader("Measured evaluation")
    reports = ROOT/"reports"
    if rag.backend=="st" and (reports/"minilm/evaluation_results.json").is_file():
        reports = reports/"minilm"
    rfile=reports/"evaluation_results.json"
    if rfile.is_file():
        report=json.loads(rfile.read_text())
        s=report["summary"]
        st.caption(f"{report['config']['backend']} · {report['config']['answer_mode']} · {report['run_utc']} · synthetic development cases")
        if online or report["config"]["backend"]!=rag.backend or report["config"]["cross_encoder"]!=cross or report["config"]["answer_mode"]!=rag.answer_mode:
            st.warning("Saved metrics were measured using a different configuration than your current session.")
        a,b,c,d=st.columns(4)
        a.metric("Assignment questions passed",f"{s['correct']}/{s['count']}")
        b.metric("Recall@5",f"{s['recall_at_k']:.0%}")
        c.metric("Correct refusals",f"{s['refusal_recall']:.0%}")
        d.metric("p95 latency",f"{s['latency_p95_ms']:.2f} ms")
        st.caption(f"Exact-source faithfulness proxy: {s['faithfulness_proxy']:.0%}. Does not establish semantic entailment.")
        st.markdown("**Evaluation by category**")
        category=pd.DataFrame([{"Category":k,"Correct":v["correct"],"Total":v["count"]} for k,v in report["by_category"].items()]).set_index("Category")
        st.bar_chart(category[["Correct","Total"]],stack=False)
        st.dataframe([{"ID":r["id"],"Category":r["category"],"Question":r["question"],
                       "Pass":r["correct"],"Decision":r["reason"],"Latency ms":round(r["latency_ms"],2)}
                       for r in report["cases"]],hide_index=True,width="stretch")
        st.download_button("Download evaluation report",(reports/"evaluation_report.md").read_text(),file_name="evaluation_report.md",mime="text/markdown")
    else:
        st.info("Run python eval.py to generate measured results.")
    st.divider()
    st.subheader("Retrieval experiment")
    abfile=ROOT/"reports/retrieval_comparison.json"
    if abfile.is_file():
        ab=json.loads(abfile.read_text())
        df=pd.DataFrame([{"Method":r["mode"],"Recall@1":r["recall_at_1"],"Recall@3":r["recall_at_3"],
                         "Recall@5":r["recall_at_k"],"nDCG@5":r["ndcg_at_k"],
                         "Mean retrieval ms":round(r["retrieval_ms"],2)} for r in ab["runs"]]).set_index("Method")
        st.caption(f"Same {ab['answerable_cases']} answerable cases and gold source docs. LSA retrieval-only comparison.")
        st.bar_chart(df[["Recall@1","Recall@3","Recall@5"]],stack=False)
        st.dataframe(df,width="stretch")
        st.caption("On a small synthetic corpus, methods may tie. Do not claim a hybrid improvement unless the data shows it.")
        st.download_button("Download retrieval comparison",(ROOT/"reports/retrieval_comparison.md").read_text(),file_name="retrieval_comparison.md",mime="text/markdown")
    challenge=reports/"challenge/evaluation_results.json"
    if challenge.is_file():
        st.divider()
        h=json.loads(challenge.read_text())
        st.subheader("Additional challenge cases")
        st.metric("Challenge questions passed",f"{h['summary']['correct']}/{h['summary']['count']}")
        for case in h["cases"]:
            if not case["correct"]:
                st.warning(f"{case['id']}: {case['question']} — {case['failure']}")
                st.caption(f"Retrieved: {', '.join(case['ranked_documents'])}; missing facts: {', '.join(case['missing_facts'])}")
        st.caption("Development cases include paraphrases and unsupported constraints.")

with docs_tab:
    st.subheader("Enterprise knowledge base")
    doc=st.selectbox("Document",sorted(rag.manifest["source_hashes"]))
    if doc in PUBLIC_REFERENCES:
        st.caption("Public technical reference summary")
        st.markdown(f"[Read official documentation]({PUBLIC_REFERENCES[doc]})")
    else:
        st.caption("Fictional internal policy for the simulation")
    entries={}
    for chunk in rag.chunks:
        if chunk.source==doc:
            for p in chunk.passages:
                entries[p.line]=(chunk.section,p.text)
    section=None
    for line,(heading,quote) in sorted(entries.items()):
        if heading!=section:
            st.markdown(f"**{heading}**")
            section=heading
        st.write(quote)
        st.caption(f"Line {line}")
