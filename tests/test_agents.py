"""Tests for the agent adapters and the shared cost meter."""
from __future__ import annotations

from perpetua.agents import (AGENTS, FullContextAgent, PerpetuaAgent,
                             SlidingWindowAgent, TopKRAGAgent)
from perpetua.cost import MockLLM, count_tokens


def test_mock_llm_requires_full_gold_in_context():
    llm = MockLLM()
    _, ok = llm.answer("q", "the answer is banana split today", "banana split")
    assert ok
    _, no = llm.answer("q", "the answer is banana today", "banana split")
    assert not no  # partial match must not count


def test_all_agents_registered():
    assert set(AGENTS) == {"full_context", "sliding_window", "topk_rag", "perpetua"}


def test_sliding_window_forgets_old():
    a = SlidingWindowAgent(window=3)
    for i in range(10):
        a.observe(f"turn {i}")
    ctx = a.build_context("q")
    assert "turn 9" in ctx and "turn 0" not in ctx


def test_full_context_keeps_everything():
    a = FullContextAgent()
    for i in range(10):
        a.observe(f"turn {i}")
    ctx = a.build_context("q")
    assert "turn 0" in ctx and "turn 9" in ctx


def test_perpetua_agent_answers_superseded_latest():
    a = PerpetuaAgent(episodic_capacity=2)
    a.observe("my city is Denver", subject="user.city", session=0, step=0)
    a.observe("my city is Austin", subject="user.city", session=1, step=1)
    assert a.ask("where do I live now?", "Austin")
    # stale value should NOT be answerable as current
    assert not a.ask("where do I live now?", "Denver")


def test_topk_rag_returns_stale_and_current_both():
    a = TopKRAGAgent(k=10)
    a.observe("my city is Denver")
    a.observe("my city is Austin")
    ctx = a.build_context("where do I live")
    # vanilla RAG has no supersession: both values sit in context
    assert "Denver" in ctx and "Austin" in ctx


def test_meter_charges_context():
    a = FullContextAgent()
    a.observe("alpha beta gamma")
    a.ask("what?", "nothing")
    assert a.meter.work_tokens == count_tokens("alpha beta gamma" + " " + "what?")
    assert a.meter.answer_calls == 1
