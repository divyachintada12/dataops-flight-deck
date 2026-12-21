# DataOps Flight Deck

**Policy-grounded incident decision support for data engineering teams.**

A simulated production dashboard is delayed. Flight Deck retrieves enterprise rules, determines the applicable SLA and incident state, recommends the source-backed response steps, and prepares a stakeholder update. It also supports enterprise policy Q&A and a measured retrieval evaluation lab.

The project uses 15 fictional internal policies and two source-attributed summaries of official public technical documentation. It does not access live data, systems, employee records, or real incidents, and does not send notifications or create tickets.

## Quick start for evaluators

The application runs locally using the included Markdown corpus. API credentials are optional. Use Python 3.12 or newer with compatible dependencies (the final project was tested with Python 3.15.2 on macOS ARM64).

### 1. Clone or download the repository

```bash
git clone https://github.com/divyachintada12/dataops-flight-deck.git
cd dataops-flight-deck
```

Alternatively, choose **Code → Download ZIP** on GitHub and extract it. Open the project folder in VS Code and start a terminal in the folder containing `app.py` and `requirements.txt`.

### 2. Install and run locally

On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python ingest.py
python -m streamlit run app.py
```

On Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe ingest.py
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the URL shown in the terminal (usually http://localhost:8501). This uses the local LSA embedding baseline and needs no API key or model download. The policy library is included. Generated indexes and private configuration are excluded from the repository. Press Ctrl+C to stop Streamlit.

### 3. Reproduce the MiniLM configuration shown in the demo

After the local setup, stop Streamlit and run these commands in the activated environment (on Windows, use the virtual environment Python executable as above).

```bash
python -m pip install -r requirements-ml.txt
python ingest.py --backend st --index-dir index_ml
python -m streamlit run app.py
```

The first build downloads the public all-MiniLM-L6-v2 embedding model. Streamlit automatically selects `index_ml` on startup if present. Confirm 17 documents, 47 vector chunks and 384 embedding dimensions in RAG Explorer. If model download or the neural runtime fails, use the local baseline with the sidebar Vector index set to the `index` directory and restart Streamlit.

### 4. Try the application

| Tab | What to test |
|---|---|
| Incident simulator | Set a critical dashboard to 120 minutes of delay. Observe SEV-2, then switch to standard for SEV-3. |
| Policy copilot | Ask “How do I investigate a delayed Airflow DAG and what is the SEV-2 escalation?” |
| Policy copilot | Ask “And the stakeholder update cadence?” immediately after the previous question. |
| Policy copilot | Ask “What is tomorrow's exact Databricks bill?” to see the refusal. |
| RAG Explorer | Inspect chunks, vectors, rankings and the latest Policy Copilot answer. |
| Evaluation lab | Inspect results and download evaluation reports. |

### 5. Run the evaluations

The recorded MiniLM results are included in [reports/minilm/evaluation_report.md](reports/minilm/evaluation_report.md) and [reports/minilm/challenge/evaluation_report.md](reports/minilm/challenge/evaluation_report.md). The local evaluation runs require no API credentials.

```bash
python eval.py --strict
python eval.py --questions tests/challenge_questions.json --output reports/challenge --strict
python ablation.py
python -m unittest discover -s tests -v
python tests/ui_smoke.py
```

For the MiniLM index:

```bash
python eval.py --index-dir index_ml --output reports/minilm --strict
python eval.py --index-dir index_ml --questions tests/challenge_questions.json --output reports/minilm/challenge --strict
```

The committed results record 15/15 standard and 11/11 challenge cases passed. These are local development results, with live OpenRouter generation verified separately. Optional generation setup is documented below.

## What makes it different

- **Policy-driven incident simulation.** Change the dashboard tier or delay to change the policy-based outcome.
- **Evidence gate and citations.** Every simulation rule and action is retrieved and cited. Rules are parsed from policy text, not a hardcoded threshold table. A missing rule or unrecognized rule format fails closed.
- **Counterfactual test:** changing the fictional critical SLA from 60 to 90 minutes changes the outcome at the same 60-minute delay. An automated test proves it.
- **Retrieval lab:** compare dense-only, BM25-only and hybrid retrieval on identical gold cases.
- **Honest evaluation:** synthetic development accuracy is not production accuracy. A separate diagnostic set checks paraphrases, constraints and refusals.

## Assignment mapping

| Requirement | Implementation |
|---|---|
| 10–15 enterprise Markdown docs | 15 simulated policies plus 2 public reference summaries: HR (PTO, parental leave), IT (VPN, device, password), expense, remote, onboarding, and seven DataOps policies |
| Ingestion and overlapping chunks | `ingest.py`: section-aware target 64 words, target 18 words overlap, preserved original line references |
| Dense embedding vector store | FAISS exact cosine search over persisted MiniLM or LSA vectors |
| Dense + BM25 hybrid and rerank | `rag_pipeline.py`: RRF candidate fusion, weighted coverage/cosine/BM25 reranking, optional neural cross-encoder |
| Strict fallback | Evidence gate across every clause; exact refusal: I could not find this in our docs. |
| 5 direct + 5 multi-document + 5 unanswerable | `tests/evaluation_questions.json` |
| Retrieval, faithfulness, latency, failures | `eval.py` measured Markdown, CSV, JSON; exact-source proxy, gold facts, recall, precision, MRR, nDCG, p95, failure reasons |
| Streamlit UI | Incident simulator, policy copilot, RAG Explorer, evaluation lab, policy library |
| Report, code, demo script | `reports/`, source files, `docs/DEMO_SCRIPT.md`, `docs/PROJECT_DOCUMENTATION.md` |

## Files in reading order

| File | What to understand for the demo |
|---|---|
| `generate_corpus.py` | Reproducible fictional knowledge base |
| `ingest.py` | Overlap, metadata and dense index |
| `text_utils.py` | Normalization, question decomposition and evidence shape checks |
| `rag_pipeline.py` | BM25, exact cosine search, rank fusion, rerank and refusal |
| `copilot.py` | LangChain retriever, LangGraph routing and memory, OpenRouter generation and citation checks |
| `incident.py` | Retrieve SLA and severity rules; parse numbers and apply explicit policy logic |
| `eval.py` | Evaluate 15 cases, quote provenance, latency and failure reasons |
| `ablation.py` | Measure retrieval-only dense vs BM25 vs hybrid |
| `rag_explorer.py` | Chunk, embedding and workflow inspection |
| `app.py` | Streamlit dashboard and trace exports |

## Architecture

```mermaid
flowchart LR
  A[17 Markdown documents] --> B[LangChain policy loader and section splitter]
  B --> C[FAISS]
  B --> D[BM25 corpus]
  Q[User question or simulation] --> C
  Q --> D
  C --> E[RRF + reranking]
  D --> E
  E --> F{Evidence acceptable?}
  F -->|No| R{Safe rewrite available?}
  R -->|Once| Q
  R -->|No| G[Exact refusal]
  F -->|Yes| H[Cited policy excerpts]
  H --> I[Local excerpts]
  H -->|Opt in| O[OpenRouter]
  O --> V{Citation and text checks}
  V -->|Pass| S[Summary with numbered evidence]
  V -->|Fail| I
  H --> J[Policy-driven simulator]
  J --> K[Severity / checklist / draft]
  I --> L[Evaluation traces]
  K --> L
```

## Test it

```bash
python -m unittest discover -s tests -v
python tests/ui_smoke.py
```

The simulator can also run without the UI:

```bash
python incident.py --delay 30 --tier critical
python incident.py --delay 120 --tier critical
python incident.py --delay 120 --tier standard
```

## Policy Copilot setup

Copy the following settings into the project’s private `.streamlit/secrets.toml`. Use the actual API key issued by [OpenRouter](https://openrouter.ai/settings/keys). Keep secrets out of archives, source control and screen recordings.

```toml
OPENROUTER_API_KEY = "replace-with-your-private-key"
OPENROUTER_MODEL = "openai/gpt-4.1-mini"
```

Restart Streamlit. Under **Policy copilot**, turn on **Generate with OpenRouter** and expand **Try an example question**, choose the delayed Airflow DAG question, then click **Search policies**. Only this mode sends the resolved question and selected passages to OpenRouter and its provider. It may consume API credits. The separate OpenAI key is unnecessary. Choose a different OpenRouter model ID if required by your account.

Try “And the stakeholder update cadence?” after the SEV-2 question. A session-specific LangGraph checkpoint supplies the previous severity for this narrow follow-up. **New conversation** discards that graph. No arbitrary chat history goes into the generation prompt.

The graph runs hybrid retrieval through a LangChain retriever, checks each clause, and allows one vocabulary rewrite for supported paraphrases. Failed evidence checks stop before generation. The model returns one numbered summary per excerpt. Code checks IDs, vocabulary, numbers and selected qualifiers and attaches citations from the local index. Read the excerpts to confirm meaning. These checks cannot establish semantic entailment. Provider errors or invalid summaries leave the cited excerpts visible.

The 15-case and challenge reports evaluate the local graph with generation disabled. The retrieval comparison uses LSA. The incident simulator always uses local policy evidence. The separate legacy CLI option `--answer-mode llm` uses an OpenAI selector and is independent of OpenRouter.

See the [LangChain integration](https://docs.langchain.com/oss/python/integrations/chat/openrouter) and [OpenRouter authentication guide](https://openrouter.ai/docs/api/reference/authentication).

## Public technical references

The two reference Markdown files are original summaries of public vendor manuals, reviewed December 20, 2026. Policy Copilot searches these together with the 15 fictional internal policies. The simulator still requires the specific internal policy sources for incident decisions.

- [Apache Airflow troubleshooting](https://airflow.apache.org/docs/apache-airflow/stable/troubleshooting.html)
- [Databricks billable usage system table](https://docs.databricks.com/aws/en/admin/system-tables/billing)
- [Databricks cost monitoring](https://docs.databricks.com/aws/en/admin/usage/system-tables)

The challenge evaluation includes ambiguous approval, notification and stakeholder cadence questions and two public reference questions. The original 15-question assignment set is preserved.

## RAG Explorer

Inspect actual indexed source lines and chunks, plot stored embedding coordinates, and run a question through the existing LangGraph pipeline. Choose **Latest Policy Copilot answer** to inspect an existing retrieval and generation trace without an additional model request. A new Explorer question runs independently of the Copilot conversation.
