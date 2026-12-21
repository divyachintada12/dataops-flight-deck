# DataOps Flight Deck — Five-minute demo

**Recording target:** 4 minutes 40 seconds, with 20 seconds reserved for loading and transitions.

## Before recording

- In the project directory, run `source .venv/bin/activate` followed by `python -m streamlit run app.py`.
- Confirm that the sidebar shows 17 documents, 47 vector chunks and the MiniLM embedding backend.
- In Incident simulator, select marketing_daily, critical dashboard and a 20-minute delay.
- In RAG Explorer, select airflow_runbook.md and the first chunk. Select its corresponding vector in Stored embeddings. Return to Documents & chunks.
- In Policy Copilot, enable Generate with OpenRouter and click New conversation. Verify that the toggle remains enabled.
- Close secrets.toml and any terminal displaying credentials before sharing your screen.
- Open the app on the Incident simulator tab. Keep the prepared questions below available for copying.

## 0:00–0:25 | Introduce the business problem

**Screen action**

Show the DataOps Flight Deck title and incident simulator.

**Narration**

“Hi, I'm Divya. As a data engineer, I wanted to solve a common operational problem. When a critical dashboard is stale, engineers need to find the applicable SLA, investigate the pipeline and determine who to notify. I built DataOps Flight Deck, a policy-grounded RAG assistant that supports those decisions with citations.”

## 0:25–1:20 | Show how the RAG pipeline works

**Screen actions**

1. Click **RAG Explorer**. Point to 17 indexed documents, 47 chunks, 384 embedding dimensions and top-k 5.
2. Open **Documents & chunks**. Show `airflow_runbook.md`, the selected passage, and source lines.
3. Open **Stored embeddings**. Show the vector preview, L2 norm and dimensions. Expand View full vector briefly if time allows.

**Narration**

“The knowledge base contains 15 simulated company policies and two summaries of official Airflow and Databricks documentation. LangChain loads the Markdown files and splits them by section. I target 64 words with 18 words of overlap while preserving complete source lines for citations.

MiniLM converts each chunk into a normalized, 384-dimensional embedding. The Explorer shows the actual values stored in my local index.

For retrieval, FAISS finds semantic matches and BM25 finds keyword matches. Reciprocal rank fusion combines their rankings, and weighted reranking selects the top five candidates per question clause. LangGraph orchestrates retrieval, evidence checks, optional query rewriting and grounded generation through OpenRouter.”

## 1:20–2:05 | Demonstrate the operational use case

**Screen actions**

1. Click **Incident simulator**. Change the critical dashboard delay to 120 minutes.
2. Point to the SEV-2 status, 60-minute SLA, recommended actions and stakeholder draft.
3. Switch the dashboard tier to standard with the same delay. Point to SEV-3 and its 120-minute SLA.

**Narration**

“Let's simulate a delayed marketing dashboard. At 120 minutes, the critical dashboard breaches its retrieved 60-minute SLA and becomes SEV-2. Flight Deck recommends investigating Airflow, notifying the data engineering on-call within 15 minutes and preparing a stakeholder update.

Switching to a standard dashboard changes the retrieved SLA to 120 minutes and the incident to SEV-3. This demonstrates how the application uses retrieved rules to make a reproducible operational decision. No actual incident or notification is sent.”

## 2:05–3:35 | Demonstrate live generation, retrieval and refusal

### Supported question (2:05–2:40)

**Screen actions**

1. Click **Policy copilot**, enable **Generate with OpenRouter** if needed, and expand Try an example question.
2. Choose the Airflow and SEV-2 question, then click **Search policies**.

> How do I investigate a delayed Airflow DAG and what is the SEV-2 escalation?

**Narration while the query runs**

“This question requires evidence from two documents. The graph searches each clause, checks whether the evidence is adequate, and gives OpenRouter only the approved excerpts.”

**After the answer appears**

“The result identifies the investigation steps and the 15-minute escalation requirement, citing the Airflow runbook and incident management policy.”

If the screen displays a provider or validation fallback, say “The model output could not be validated, so the application returned the approved policy excerpts.”

### Inspect the actual execution (2:40–3:05)

**Screen actions**

1. Open **RAG Explorer** → **Retrieval & generation**.
2. Under Trace source, choose **Latest Policy Copilot answer**.
3. Point to Executed workflow, the per-clause ranking table, accepted citations and generated summaries.

**Narration**

“Here I can inspect the actual LangGraph execution, the dense and BM25 scores, rank fusion, reranking and the approved citations. I can see both the original evidence and the generated summary. The validator checks citation IDs, supported vocabulary, quantities and selected qualifiers.”

### Unsupported question (3:05–3:35)

**Screen actions**

1. Return to **Policy copilot** and enter the question below.
2. Click **Search policies**.
3. Show the refusal. If time permits, switch back to the Explorer to show the workflow ending in refuse.

> What is tomorrow's exact Databricks bill?

**Narration**

“The corpus contains cost-monitoring guidance, but has no future billing data. The evidence gate refuses the question before calling the model. This is how the application handles unsupported requests.”

## 3:35–4:25 | Evaluation and improvements

**Screen actions**

1. Open **Evaluation lab**. Point to Assignment questions passed, 15/15, and Recall@5.
2. Scroll to the retrieval experiment and Additional challenge cases, 11/11.

**Narration**

“I evaluated 15 assignment questions and 11 additional challenge questions, including ambiguous requests, paraphrases and questions requiring multiple documents. All 26 passed in my local development evaluation, with 100 percent document recall at five on answerable cases. The source-provenance check confirms that cited excerpts match their original lines.

Initially, the strict evidence gate refused a valid Airflow paraphrase even though it retrieved the correct document. I added a bounded query rewrite and retry, and that case now passes. I also compared dense, BM25 and hybrid retrieval. Their results tied on this small test set, which helped me understand the importance of evaluation design.

These are development results from a small corpus. Live OpenRouter generation was tested separately.”

## 4:25–4:40 | Closing

**Screen action**

Return to the project title and incident simulator.

**Narration**

“I used Codex to build and debug the pipeline, integrate LangChain, LangGraph and OpenRouter, and validate the workflow. My main learning was that reliable retrieval, traceable evidence and meaningful evaluation are essential when applying RAG to real operational problems. Thank you.”

## Optional demonstrations for rehearsal or questions after the recording

If you are comfortably ahead of time, ask the following immediately after the supported Airflow question.

> And the stakeholder update cadence?

Expected answer: every 30 minutes until recovery is confirmed. LangGraph retains the previous incident severity for this limited follow-up. Use New conversation to clear the context.

Try a public technical reference question.

> What is the Databricks billable usage system table?

Expected answer: system.billing.usage with a link to the official documentation.

Try the Airflow paraphrase that originally failed.

> Where should I look if an Airflow job is running late?

Expected workflow: resolve, retrieve, grade, retry, retrieve, grade, then answer.

## Code walkthrough reference

Use these locations if you want to briefly demonstrate the Python implementation or explain it after the demo. The RAG Explorer is the primary recording surface.

| File and function | Explanation |
|---|---|
| `ingest.py:61` PolicyLoader | LangChain document loading with source metadata |
| `ingest.py:73` chunk_documents | RecursiveCharacterTextSplitter, source lines, word count and overlap |
| `ingest.py:119` build_index | MiniLM encoding and vector persistence |
| `rag_pipeline.py:106` PolicyRAG | FAISS vector index initialization |
| `rag_pipeline.py:165` retrieve | Dense and BM25 retrieval, rank fusion, weighted reranking |
| `rag_pipeline.py:207` evidence_candidates | Evidence sufficiency checks |
| `copilot.py:36` PROMPT | Instructions for grounded answer generation |
| `copilot.py:48` openrouter_chain | LangChain and OpenRouter model integration |
| `copilot.py:56` validate_summaries | Citation mapping and text verification |
| `copilot.py:101` Copilot constructor | LangGraph nodes, routing and session checkpointer |
| `incident.py:24` simulate | Retrieve and apply operational policy rules |

## Submission checklist

- Google Doc with project overview, dataset and source links, architecture, prompts, iterations, observations and evaluation report.
- Video of five minutes or less, including live application functionality and use of AI coding tools.
- GitHub repository containing the project code, policy corpus, setup instructions and evaluation reports. Exclude the secrets file and virtual environment.
- Submit through the assignment form and ensure graders can access the shared links.
