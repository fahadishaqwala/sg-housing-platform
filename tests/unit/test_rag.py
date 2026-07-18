import pytest
from src.agents.rag import rag_agent

def test_rag_initialization():
    assert rag_agent.vector_store is not None
    assert rag_agent.vector_store.documents is not None

def test_rag_retrieve():
    results = rag_agent.retrieve("SSD rates")
    assert len(results) > 0
    assert "text" in results[0]
    assert "source" in results[0]

def test_rag_query():
    response = rag_agent.query("What is the lease extension cost?")
    assert response["success"]
    assert "answer" in response
    assert len(response["sources"]) > 0

def test_rag_citations():
    response = rag_agent.query("MOP period")
    assert "[" in response["answer"] and "]" in response["answer"]
