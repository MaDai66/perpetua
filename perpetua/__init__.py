"""perpetua — a forgetting-resistant, bounded, O(N) lifelong memory for agents.

Built on the O(N) content-addressed associative recall from aleph-memory
(github.com/cognis-digital/aleph-memory), perpetua adds the hierarchy that turns
lookup into *memory*: episodic capture -> importance-weighted consolidation ->
semantic store, with fact-override + provenance and bounded growth via decay and
eviction. The claim it proves on a reproducible benchmark: near-full recall at a
fraction of the token cost, with correct handling of facts that change over a
very long horizon.
"""
from __future__ import annotations

from .store import PerpetuaStore, MemoryItem
from .agents import PerpetuaAgent, FullContextAgent, SlidingWindowAgent, TopKRAGAgent, AGENTS
from .harness import run_all, run_agent, horizon_sweep

__version__ = "0.1.0"

__all__ = [
    "PerpetuaStore", "MemoryItem", "PerpetuaAgent", "FullContextAgent",
    "SlidingWindowAgent", "TopKRAGAgent", "AGENTS",
    "run_all", "run_agent", "horizon_sweep", "__version__",
]
