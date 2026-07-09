"""Optional real answerer backed by a local Ollama model.

Drop-in replacement for cost.MockLLM in the harness: same `.answer(question,
context, gold) -> (text, correct)` signature. Use it to confirm that the memory
system's context actually lets a *real* model answer, not just the deterministic
subsequence checker. It is optional on purpose — CI must stay hermetic, so the
default everywhere is MockLLM. No network calls happen unless you construct this.

Usage:
    from perpetua.ollama_llm import OllamaLLM
    from perpetua.harness import run_agent
    from perpetua.benchmark import generate
    llm = OllamaLLM(model="llama3.1")          # requires a running Ollama daemon
    r = run_agent("perpetua", generate(), answerer=llm)

Correctness here is graded by asking the model and checking whether the gold
string appears in its reply (same normalisation as MockLLM), so the metric is
comparable to the mock runs.
"""
from __future__ import annotations

import json
import re
import urllib.request

_norm = lambda s: re.sub(r"[^a-z0-9 ]", " ", s.lower()).split()


class OllamaLLM:
    def __init__(self, model: str = "llama3.1", host: str = "http://localhost:11434",
                 temperature: float = 0.0) -> None:
        self.model = model
        self.host = host.rstrip("/")
        self.temperature = temperature

    def _chat(self, prompt: str) -> str:
        payload = json.dumps({
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": self.temperature},
        }).encode()
        req = urllib.request.Request(self.host + "/api/generate", data=payload,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read()).get("response", "")

    def answer(self, question: str, context: str, gold: str) -> tuple[str, bool]:
        prompt = (
            "You are answering from the memory notes below. Answer with ONLY the "
            "specific fact requested, no sentences.\n\n"
            f"MEMORY NOTES:\n{context}\n\nQUESTION: {question}\nANSWER:"
        )
        reply = self._chat(prompt).strip()
        g = _norm(gold)
        r = _norm(reply)
        correct = bool(g) and any(r[i:i + len(g)] == g
                                  for i in range(len(r) - len(g) + 1))
        return (reply, correct)
