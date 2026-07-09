"""Tests for benchmark determinism and the honest headline results."""
from __future__ import annotations

from perpetua.benchmark import generate, summarize
from perpetua.harness import run_all, run_agent


def test_generation_is_deterministic():
    a = generate(seed=42, n_sessions=20)
    b = generate(seed=42, n_sessions=20)
    assert [(e.text, e.subject, e.gold) for e in a] == \
           [(e.text, e.subject, e.gold) for e in b]


def test_different_seeds_differ():
    a = generate(seed=1, n_sessions=20)
    b = generate(seed=2, n_sessions=20)
    assert [e.text for e in a] != [e.text for e in b]


def test_stream_has_all_question_types():
    events = generate(seed=7, n_sessions=40)
    s = summarize(events)
    assert s["questions"] > 0
    assert s["by_qtype"].get("static", 0) > 0
    assert s["by_qtype"].get("latest", 0) > 0


def test_full_context_is_accuracy_ceiling():
    events = generate(seed=7, n_sessions=30)
    r = run_agent("full_context", events)
    # full context sees everything -> should be perfect (validates the harness/answerer)
    assert r["accuracy_overall"] == 1.0


def test_perpetua_beats_baselines_on_cost_and_recall():
    run = run_all(seed=7, n_sessions=60, turns_per_session=40)
    res = {r["agent"]: r for r in run["results"]}

    # 1) perpetua is far cheaper than full context...
    assert res["perpetua"]["work_tokens"] < res["full_context"]["work_tokens"] / 50

    # 2) ...while keeping high overall accuracy
    assert res["perpetua"]["accuracy_overall"] >= 0.95

    # 3) perpetua keeps permanent facts that sliding_window forgets entirely
    assert res["perpetua"]["accuracy_static"] > res["sliding_window"]["accuracy_static"]

    # 4) perpetua handles updates that vanilla RAG cannot (supersession)
    assert res["perpetua"]["accuracy_latest"] > res["topk_rag"]["accuracy_latest"]


def test_rag_degrades_with_horizon_perpetua_does_not():
    """The core honest claim: RAG's 'latest' accuracy falls as the horizon grows
    (more stale contradictory values); perpetua's stays high."""
    short = run_all(seed=7, n_sessions=15, turns_per_session=40)
    long = run_all(seed=7, n_sessions=120, turns_per_session=40)

    def get(run, agent, key):
        return next(r[key] for r in run["results"] if r["agent"] == agent)

    assert get(long, "topk_rag", "accuracy_latest") < \
           get(short, "topk_rag", "accuracy_latest")
    # perpetua does not degrade materially over the same horizon growth
    assert get(long, "perpetua", "accuracy_latest") >= 0.95


def test_perpetua_peak_context_is_flat():
    short = run_all(seed=7, n_sessions=15)
    long = run_all(seed=7, n_sessions=120)

    def peak(run):
        return next(r["peak_context_tokens"] for r in run["results"]
                    if r["agent"] == "perpetua")

    # bounded retrieval -> peak context does not grow with horizon
    assert peak(long) <= peak(short) * 1.5
