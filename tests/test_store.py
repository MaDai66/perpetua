"""Unit tests for the memory hierarchy — the novel core."""
from __future__ import annotations

from perpetua.store import PerpetuaStore, salience_boost


def _consolidate(store):
    store.consolidate()


def test_observe_and_retrieve_basic():
    s = PerpetuaStore(episodic_capacity=4)
    s.observe("the sky above the harbor is teal", session=0, step=0)
    s.observe("the coffee was cold this morning", session=0, step=1)
    s.consolidate()
    hits = s.retrieve("harbor sky color")
    assert any("harbor" in h.text for h in hits)


def test_fact_override_supersedes():
    s = PerpetuaStore(episodic_capacity=2)
    s.observe("my city is Denver", subject="user.city", session=0, step=0)
    s.observe("my city is Austin", subject="user.city", session=1, step=1)
    s.consolidate()
    # only the latest value is current
    assert s.current_fact("user.city") == "my city is Austin"
    hits = s.retrieve("where do I live")
    texts = " ".join(h.text for h in hits)
    assert "Austin" in texts
    assert "Denver" not in texts  # superseded facts are never retrieved
    assert s.overrides >= 1


def test_provenance_retained():
    s = PerpetuaStore(episodic_capacity=2)
    for i, city in enumerate(["Denver", "Austin", "Miami"]):
        s.observe(f"my city is {city}", subject="user.city", session=i, step=i)
    s.consolidate()
    hist = s.provenance["user.city"].history
    assert [h["value"].split()[-1] for h in hist] == ["Denver", "Austin", "Miami"]


def test_repeated_assertion_reinforces_not_forks():
    s = PerpetuaStore(episodic_capacity=8)
    for i in range(5):
        s.observe("my city is Denver", subject="user.city", session=i, step=i)
    s.consolidate()
    # one current fact, high importance, no spurious overrides
    assert s.current_fact("user.city") == "my city is Denver"
    assert s.overrides == 0
    addr = s.by_subject["user.city"]
    assert s.semantic[addr].importance > 1.0


def test_bounded_growth_under_flood():
    s = PerpetuaStore(episodic_capacity=16, semantic_budget=50)
    for i in range(2000):
        s.observe(f"chatter number {i} about nothing in particular",
                  session=i // 40, step=i)
    s.consolidate()
    fp = s.footprint()
    assert fp["semantic_total"] <= 50          # footprint stays bounded
    assert fp["evictions"] > 0
    assert fp["evicted_summaries"] > 0         # nothing silently vanished


def test_permanent_fact_survives_long_horizon():
    s = PerpetuaStore(episodic_capacity=16, semantic_budget=64)
    s.observe("Remember this permanently: the vault code is alpha-7731",
              subject="secret.vault", session=0, step=0)
    # flood with thousands of distractors across many consolidation cycles
    for i in range(3000):
        s.observe(f"idle remark {i}", session=1 + i // 40, step=i)
    s.consolidate()
    # the salient, keyed fact is still current and retrievable
    assert s.current_fact("secret.vault") is not None
    hits = s.retrieve("what is the vault code")
    assert any("alpha-7731" in h.text for h in hits)


def test_salience_detection():
    assert salience_boost("remember this permanently") > 0
    assert salience_boost("never forget my allergy") > 0
    assert salience_boost("the coffee was fine") == 0


def test_retrieval_is_bounded_scan():
    s = PerpetuaStore(episodic_capacity=16, semantic_budget=40)
    for i in range(1000):
        s.observe(f"note {i}", session=i // 40, step=i)
    s.consolidate()

    class M:
        retrieval_scans = 0
        retrieval_seconds = 0.0
    m = M()
    s.retrieve("note", meter=m)
    # scan count is bounded by the budget, not by the 1000 observations
    assert m.retrieval_scans <= 40 + s.episodic_capacity
