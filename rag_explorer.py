"""Streamlit inspection of the indexed corpus and the real copilot workflow."""
from pathlib import Path

import pandas as pd
import streamlit as st

from copilot import Copilot, PROMPT
from ingest import PUBLIC_REFERENCES


def show_explorer(rag, config, ready, model):
    st.header("RAG Explorer")
    st.caption("Inspect the knowledge base, stored embeddings, and the evidence used by the LangGraph workflow.")

    manifest = rag.manifest
    a, b, c, d = st.columns(4)
    a.metric("Indexed documents", len(manifest["source_hashes"]))
    b.metric("Indexed chunks", len(rag.chunks))
    c.metric("Embedding dimensions", rag.vectors.shape[1])
    d.metric("Retrieval top-k", rag.top_k)
    st.caption(f'{manifest["embedding_model"]} · FAISS IndexFlatIP · BM25 · Reciprocal rank fusion')

    corpus_tab, vectors_tab, run_tab = st.tabs(
        ["Documents & chunks", "Stored embeddings", "Retrieval & generation"]
    )

    with corpus_tab:
        source = st.selectbox("Explore document", sorted(manifest["source_hashes"]),
                              key="explorer_source")
        chunks = [chunk for chunk in rag.chunks if chunk.source == source]
        selected = st.selectbox("Explore chunk", [chunk.id for chunk in chunks],
                                format_func=lambda chunk_id: f"{chunk_id} · {rag.by_id[chunk_id].section}",
                                key="explorer_chunk")
        chunk = rag.by_id[selected]
        if source in PUBLIC_REFERENCES:
            st.markdown(f"[Official reference]({PUBLIC_REFERENCES[source]}) · Indexed public reference summary")
        else:
            st.caption("Simulated internal policy")

        left, right = st.columns(2)
        with left:
            st.subheader("Indexed document")
            lines = {p.line: p.text for item in chunks for p in item.passages}
            st.code("\n".join(f"{number:>3}  {text}" for number, text in sorted(lines.items())),
                    language=None, wrap_lines=True)
        with right:
            st.subheader("Selected chunk")
            st.caption(f"{manifest['chunk_size_words']}-word target · "
                       f"{manifest['overlap_words_target']}-word target overlap")
            st.code(chunk.text, language=None, wrap_lines=True)
            words = sum(len(p.text.split()) for p in chunk.passages)
            st.metric("Passage words", words)
            st.caption("Source lines " + ", ".join(str(p.line) for p in chunk.passages))
            position = chunks.index(chunk)
            if position:
                previous = {p.line: p.text for p in chunks[position - 1].passages}
                shared = [p for p in chunk.passages if previous.get(p.line) == p.text]
                st.write(f"Actual overlap with previous chunk: {sum(len(p.text.split()) for p in shared)} words")
            else:
                st.caption("First chunk of this document.")
            st.caption("The splitter preserves whole source lines and section boundaries.")

    with vectors_tab:
        vector_id = st.selectbox("Inspect stored vector", [chunk.id for chunk in rag.chunks],
                                 format_func=lambda chunk_id: f"{chunk_id} · {rag.by_id[chunk_id].section}",
                                 key="explorer_vector")
        index = next(i for i, item in enumerate(rag.chunks) if item.id == vector_id)
        vector = rag.vectors[index]
        st.caption(f'Actual stored vector from {Path(rag.index_dir).name}/vectors.npz')
        left, right = st.columns([1, 2])
        with left:
            st.metric("Vector dimensions", len(vector))
            st.metric("L2 norm", f"{float((vector @ vector)**0.5):.4f}")
            st.write(rag.by_id[vector_id].text)
        with right:
            preview_count = min(24, len(vector))
            st.bar_chart(pd.DataFrame({"Dimension": range(preview_count),
                                       "Value": vector[:preview_count]}).set_index("Dimension"),
                         x_label="Dimension index", y_label="Embedding value")
        st.caption("Signed values are learned embedding coordinates. The chart shows the first 24 dimensions.")
        with st.expander("View full vector"):
            st.dataframe(pd.DataFrame({"Dimension": range(len(vector)), "Value": vector}),
                         hide_index=True, width="stretch")

    with run_tab:
        st.subheader("Inspect a question")
        source_mode = st.radio("Trace source", ["Run a new question", "Latest Policy Copilot answer"],
                               horizontal=True, key="explorer_trace_source")
        if source_mode == "Run a new question":
            with st.form("explorer_query_form"):
                query = st.text_area("Explorer question",
                                     value="How do I investigate a delayed Airflow DAG and what is the SEV-2 escalation?",
                                     max_chars=1200, key="explorer_question")
                generate = st.checkbox("Include OpenRouter generation", disabled=not ready,
                                       help="Sends the question and selected excerpts to OpenRouter. API credits may be used.")
                run = st.form_submit_button("Run pipeline", type="primary")
            if run:
                with st.spinner("Running LangGraph…"):
                    st.session_state["explorer_result"] = Copilot(
                        rag, online=generate and ready, memory=False
                    ).answer(query)
                    st.session_state["explorer_config"] = config
            result = (st.session_state.get("explorer_result")
                      if st.session_state.get("explorer_config") == config else None)
        else:
            result = st.session_state.get("qa_result")

        if result is None:
            st.info("Run a question here, or search in Policy Copilot and inspect its latest answer.")
            return

        st.markdown("**Executed workflow**")
        st.write(" → ".join(result.workflow))
        st.caption(f"Resolved question: {result.resolved_question or result.question}")
        if "retry" in result.workflow:
            st.caption("The ranking below shows the final retrieval attempt after the rewrite.")
        a, b, c = st.columns(3)
        a.metric("Retrieval time", f"{result.retrieval_ms:.1f} ms")
        b.metric("Accepted citations", len(result.evidence))
        c.metric("Total response time", f"{result.latency_ms:.1f} ms")

        cited_chunks = {e.chunk_id for e in result.evidence}
        for detail, hits in zip(result.clause_details, result.retrieved):
            st.markdown(f"**Search clause** · {detail['clause']}")
            st.caption(f"{len(hits)} ranked chunks · {detail['candidate_count']} passage candidates passed evidence checks")
            if not hits:
                st.info("No ranked chunks returned.")
                continue
            ranking = pd.DataFrame([
                {"Rank": i, "Chunk": hit.chunk_id, "Dense cosine": hit.dense,
                 "BM25": hit.bm25, "RRF": hit.rrf, "Coverage": hit.coverage,
                 "Rerank": hit.rerank, "Cited in answer": hit.chunk_id in cited_chunks}
                for i, hit in enumerate(hits, 1)
            ])
            st.bar_chart(ranking.set_index("Chunk")["Rerank"], horizontal=True)
            st.dataframe(ranking.round(4), hide_index=True, width="stretch")
        st.caption("Ranking scores have different scales and do not represent answer probabilities.")

        st.subheader("Evidence and answer")
        if result.refused:
            st.warning(result.answer)
            st.caption(f"Decision reason: {result.reason} · Generation skipped.")
        else:
            for i, evidence in enumerate(result.evidence, 1):
                with st.container(border=True):
                    st.markdown(f"**Source {i}** · {evidence.source}, line {evidence.line}")
                    st.write(evidence.quote)
                    if evidence.source in PUBLIC_REFERENCES:
                        st.markdown(f"[Official vendor documentation]({PUBLIC_REFERENCES[evidence.source]})")
                    if result.summaries:
                        st.caption("Generated summary")
                        st.write(result.summaries[i - 1])
            if result.summaries:
                st.success("OpenRouter summary passed citation ID, vocabulary, quantity and qualifier checks.")
            elif "generate" in result.workflow:
                st.warning(f"Generation fell back to source excerpts ({result.generation_status}).")
            else:
                st.info("Local cited answer. Enable OpenRouter generation to inspect model output.")
            st.caption("Text checks cannot establish semantic entailment.")
        with st.expander("Generation instructions"):
            st.code(PROMPT.messages[0].prompt.template, language=None, wrap_lines=True)
            st.caption(f"Configured model: {model}")
