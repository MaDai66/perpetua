"""Cost model + deterministic mock LLM.

The benchmark measures four things and three of them (recall, token cost,
retrieval latency) are computed *mechanically* — they do not depend on any
model's cleverness, so they are reproducible on any machine with no network.
The fourth (answer accuracy) needs an "answerer"; in CI we use a deterministic
`MockLLM` that answers correctly *iff the answer is present in the context it is
given*. That is the honest thing to measure: it isolates the memory system's
job (put the right facts in front of the model) from the model's reasoning.

  work_tokens : total context tokens the model had to attend to across the run.
                Transformer attention/prefill cost grows with context length, so
                cumulative context tokens is a defensible, model-independent proxy
                for FLOPs / $ / prefill-latency. This is the axis perpetua is
                built to win.

An optional Ollama-backed answerer (perpetua.ollama_llm) can replace MockLLM for
real end-to-end runs; the harness is identical either way.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


def count_tokens(text: str) -> int:
    """Whitespace token count. Consistent across all agents, so cross-agent
    comparisons are apples-to-apples even though it is not a real BPE count."""
    return len(text.split()) if text else 0


@dataclass
class Meter:
    """Accumulates the cost of a run. Shared by every agent so comparisons are fair."""
    work_tokens: int = 0          # context tokens attended to (compute/$ proxy)
    answer_calls: int = 0         # number of question-answering calls
    retrieval_scans: int = 0      # number of memory items scanned during retrieval
    retrieval_seconds: float = 0.0

    def charge_context(self, context: str) -> None:
        self.work_tokens += count_tokens(context)
        self.answer_calls += 1

    def snapshot(self) -> dict:
        return {
            "work_tokens": self.work_tokens,
            "answer_calls": self.answer_calls,
            "retrieval_scans": self.retrieval_scans,
            "retrieval_seconds": round(self.retrieval_seconds, 6),
        }


class MockLLM:
    """Deterministic answerer: returns the gold answer iff it literally appears
    in the provided context. This makes 'answer accuracy' a faithful readout of
    'did the memory system surface the needed fact', with zero randomness.

    Matching is token-normalised (lowercase, punctuation-stripped) and requires
    the *full* gold answer string to be a contiguous token subsequence of the
    context — so partial/near matches do not count as correct.
    """

    _norm = staticmethod(lambda s: re.sub(r"[^a-z0-9 ]", " ", s.lower()).split())

    def answer(self, question: str, context: str, gold: str) -> tuple[str, bool]:
        ctx = self._norm(context)
        g = self._norm(gold)
        if not g:
            return ("", False)
        # contiguous subsequence match
        correct = any(ctx[i:i + len(g)] == g for i in range(len(ctx) - len(g) + 1))
        return (gold if correct else "<unknown>", correct)
