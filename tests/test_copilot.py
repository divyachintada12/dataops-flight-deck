import json
import os
import unittest
from unittest.mock import Mock, patch
from langchain_core.messages import AIMessage
from copilot import Copilot, openrouter_chain
from rag_pipeline import PolicyRAG, REFUSAL
from ingest import build_index
from tempfile import TemporaryDirectory


QUESTION = "How do I investigate a delayed Airflow DAG and what is the SEV-2 escalation?"


class CopilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        build_index(index_dir=temp.name)
        cls.rag = PolicyRAG(temp.name)

    def test_generation_with_real_prompt_and_mock_transport(self):
        summaries = ["Check the latest task logs, upstream dependency status and scheduler health before retrying a task.",
                     "For SEV-2, notify the data engineering on-call engineer within 15 minutes and open an incident ticket."]
        rows = [{"id":i,"summary":s} for i,s in enumerate(summaries,1)]
        with patch.dict(os.environ,OPENROUTER_API_KEY="test-key-only"):
            chain = openrouter_chain()
        with patch.object(type(chain.last), "invoke", return_value=AIMessage(content=json.dumps(rows))) as call:
            result = Copilot(self.rag,online=True,chain=chain).answer(QUESTION)
        self.assertIn("Airflow",str(call.call_args))
        self.assertEqual(result.summaries,summaries)
        self.assertIn("incident_management.md, line 6",result.answer)
        self.assertNotIn("test-key-only",str(result.to_dict()))

    def test_fallback_on_bad_citation_or_number(self):
        for raw in ['not JSON','[]','[{"id":9,"summary":"Open an incident ticket."}]',
                    '[{"id":1,"summary":"Notify the engineer within 60 minutes."}]']:
            chain = Mock()
            chain.invoke.return_value = AIMessage(content=raw)
            result = Copilot(self.rag,online=True,chain=chain).answer("What is the SEV-2 escalation?")
            self.assertEqual(result.generation_status,"invalid summary")
            self.assertIn("15 minutes",result.answer)
            self.assertFalse(result.summaries)

    def test_provider_failure_does_not_leak(self):
        chain = Mock()
        chain.invoke.side_effect = RuntimeError("do not display this")
        result = Copilot(self.rag,online=True,chain=chain).answer(QUESTION)
        self.assertNotIn("do not display",str(result.to_dict()))
        self.assertEqual(result.generation_status,"provider error")
        self.assertEqual(len(result.evidence),2)

    def test_retry_keeps_unsupported_parts(self):
        chain = Mock()
        chat = Copilot(self.rag,online=True,chain=chain)
        q = "Where should I look if an Airflow job is running late"
        result = chat.answer(q+" and what is the CEO salary?")
        self.assertEqual(result.answer,REFUSAL)
        self.assertEqual(result.workflow.count("retry"),1)
        chain.invoke.assert_not_called()
        self.assertFalse(Copilot(self.rag).answer(q).refused)

    def test_session_isolation(self):
        chat = Copilot(self.rag)
        chat.answer(QUESTION)
        q = "And the stakeholder update cadence?"
        self.assertIn("30 minutes",chat.answer(q).answer)
        self.assertEqual(Copilot(self.rag).answer(q).reason,"missing_severity")
