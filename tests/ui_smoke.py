from pathlib import Path
import sys
from unittest.mock import patch, Mock
import json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from streamlit.testing.v1 import AppTest

def status(at,label):
    return next(m.value for m in at.metric if m.label==label)

def main():
    at=AppTest.from_file(str(ROOT/"app.py"),default_timeout=35).run()
    assert not at.exception,[e.message for e in at.exception]
    assert status(at,"Status")=="NORMAL"
    at.slider[0].set_value(30).run()
    assert not at.exception and status(at,"Status")=="WATCH"
    at.slider[0].set_value(120).run()
    assert not at.exception and status(at,"Status")=="SEV-2"
    next(r for r in at.radio if r.label=="Dashboard tier").set_value("standard").run()
    assert not at.exception and status(at,"Status")=="SEV-3"
    for question,expected in [
        ("What is the policy for carrying over unused PTO?","Cited"),
        ("How do I investigate a delayed Airflow DAG and what is the SEV-2 escalation?","Cited"),
        ("What is tomorrow's exact Databricks bill?","Refused")]:
        at.text_area[0].set_value(question)
        next(b for b in at.button if b.label=="Search policies").click().run()
        assert not at.exception,[e.message for e in at.exception]
        assert status(at,"Decision")==expected,(question,status(at,"Decision"))
    next(b for b in at.button if b.label=="How do I investigate a delayed Airflow DAG and what is the SEV-2 escalation?").click().run()
    next(b for b in at.button if b.label=="Search policies").click().run()
    assert status(at,"Source documents")=="2"
    assert [e.source for e in at.session_state["qa_result"].evidence]==[
        "airflow_runbook.md","incident_management.md"]
    assert all(r.label!="Q&A answer mode" for r in at.radio)
    assert at.session_state["qa_result"].answer_mode=="extractive"
    assert "grade" in at.session_state["qa_result"].workflow
    at.text_area[0].set_value("And the stakeholder update cadence?")
    next(b for b in at.button if b.label=="Search policies").click().run()
    assert "30 minutes" in at.session_state["qa_result"].answer
    next(b for b in at.button if b.label=="New conversation").click().run()
    assert not at.exception and "qa_result" not in at.session_state
    assert not any("could not find" in w.value for w in at.warning)
    # Inspect real chunk/vector data and execute an independent Explorer trace.
    source = next(item for item in at.selectbox if item.label=="Explore document")
    source.select("incident_management.md").run()
    assert not at.exception
    assert status(at,"Embedding dimensions")==status(at,"Vector dimensions")
    next(b for b in at.button if b.label=="Run pipeline").click().run()
    assert not at.exception,[e.message for e in at.exception]
    assert status(at,"Accepted citations")=="2"
    assert at.session_state["explorer_result"].workflow[-1]=="extractive"
    at.text_area(key="explorer_question").set_value("What is tomorrow's exact Databricks bill?")
    next(b for b in at.button if b.label=="Run pipeline").click().run()
    assert not at.exception and at.session_state["explorer_result"].refused
    assert status(at,"Accepted citations")=="0"
    # Exercise the online UI without requiring credentials or a network request.
    chain = Mock()
    chain.invoke.return_value.content = json.dumps([
        {"id":1,"summary":"For SEV-2, notify the data engineering on-call engineer within 15 minutes and open an incident ticket."}
    ])
    with patch("copilot.valid_router_key",return_value=True), patch("copilot.openrouter_chain",return_value=chain):
        at.run()
        next(t for t in at.toggle if "OpenRouter" in t.label).set_value(True).run()
        at.text_area[0].set_value("What is the SEV-2 escalation?")
        next(b for b in at.button if b.label=="Search policies").click().run()
        assert not at.exception and at.session_state["qa_result"].answer_mode=="openrouter"
        assert any("15 minutes" in t.value for t in at.text)
        next(r for r in at.radio if r.label=="Trace source").set_value("Latest Policy Copilot answer").run()
        assert not at.exception
        assert status(at,"Accepted citations")=="1"
        assert any("OpenRouter summary passed" in item.value for item in at.success)
        at.text_area[0].set_value("What is tomorrow's exact Databricks bill?")
        next(b for b in at.button if b.label=="Search policies").click().run()
        assert status(at,"Decision")=="Refused"
        chain.invoke.assert_called_once()
    print("UI smoke test passed: NORMAL -> WATCH -> SEV-2 -> SEV-3; direct, multi-doc and refusal Q&A.")

if __name__=="__main__":
    main()
