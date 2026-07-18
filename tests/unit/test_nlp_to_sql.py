import pytest
from src.agents.nlp_to_sql import NLPToSQLAgent
from src.guardrails.sql_validator import SQLValidator

def test_nlp_agent_initialization():
    agent = NLPToSQLAgent()
    assert agent.schema is not None
    assert "fact_resale_transaction" in agent.schema

def test_nlp_agent_translate():
    agent = NLPToSQLAgent()
    result = agent.translate_to_sql("What is the total resale price in Bedok?")
    assert result["success"]
    assert "SELECT" in result["query"].upper()
    assert result["reasoning"]

def test_nlp_agent_query():
    agent = NLPToSQLAgent()
    response = agent.query("Show resale prices in Bedok")
    assert "generated_sql" in response
    assert "reasoning" in response

def test_sql_validator_read_only():
    assert SQLValidator.is_read_only("SELECT * FROM fact_resale_transaction")
    assert not SQLValidator.is_read_only("DELETE FROM fact_resale_transaction")
    assert not SQLValidator.is_read_only("INSERT INTO fact_resale_transaction VALUES (1)")

def test_sql_validator_allowed_tables():
    assert SQLValidator.uses_allowed_tables("SELECT * FROM fact_resale_transaction")
    assert not SQLValidator.uses_allowed_tables("SELECT * FROM forbidden_table")

def test_sql_validator_full():
    result = SQLValidator.validate("SELECT COUNT(*) FROM fact_resale_transaction")
    assert result["valid"]
    assert result["checks"]["read_only"]
