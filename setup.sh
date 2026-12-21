#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python generate_corpus.py
python ingest.py
python eval.py --strict
python ablation.py
python eval.py --questions tests/challenge_questions.json --output reports/challenge
echo "Ready. Run: source .venv/bin/activate; python -m streamlit run app.py"
