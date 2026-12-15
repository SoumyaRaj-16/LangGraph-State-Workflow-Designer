
"""Basic tests. The LLM is mocked so no Ollama server is needed."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

import nodes
from graph import build_graph


@pytest.fixture
def fake_llm(monkeypatch):
    def _fake(prompt, system=""):
        if "SCORE:" in prompt:
            return "SCORE: 8\nFEEDBACK: Clear and accurate. Add one more example."
        if "Write a well-structured article" in prompt:
            return "This is a generated draft article."
        return "- fact 1\n- fact 2"

    monkeypatch.setattr(nodes, "call_llm", _fake)


def test_graph_compiles():
    graph = build_graph()
    names = set(graph.get_graph().nodes)
    assert {"researcher", "writer", "reviewer"} <= names


def test_graph_reaches_final_state(fake_llm):
    final = build_graph().invoke(
        {"topic": "AI", "revision_count": 0, "status": "pending"}
    )
    assert final["status"] == "reviewed"
    assert final["evidence"] and final["draft"] and final["feedback"]
    assert final["score"] == 8
    assert final["revision_count"] == 3


def test_nodes_return_only_their_updates(fake_llm):
    assert set(nodes.researcher_node({"topic": "AI"})) == {"evidence", "status"}
    assert set(nodes.writer_node({"topic": "AI", "evidence": "x"})) == {
        "draft", "revision_count", "status"
    }
    assert set(nodes.reviewer_node({"evidence": "x", "draft": "y"})) == {
        "score", "feedback", "status"
    }
