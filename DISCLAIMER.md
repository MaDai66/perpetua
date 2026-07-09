# Disclaimer & scope of claims

perpetua is a research reference implementation. Please read the claims exactly
as stated — they are deliberately narrow and fully reproducible.

- **What is measured.** All benchmark numbers come from replaying a deterministic
  synthetic stream (`LIFELONG-MEM`) and are reproducible with
  `python -m perpetua.report`. The metrics are recall, answer accuracy (via a
  deterministic answerer), work-token cost, peak context, and retrieval time.

- **What the accuracy number means.** The default answerer (`MockLLM`) marks an
  answer correct iff the gold fact appears in the context the agent assembled. It
  therefore measures **memory quality — did the system surface the right fact —
  not model reasoning.** Use the optional Ollama answerer for end-to-end
  validation with a real model.

- **The encoder is a stand-in.** The hashed bag-of-words embedding (inherited
  from aleph-memory) is intentionally weak. The cost, bounded-growth, and
  supersession results are encoder-independent. Raw retrieval recall would change
  with a stronger encoder.

- **No SOTA claims.** perpetua does **not** claim to beat full-context stuffing on
  accuracy (full-context is the ceiling), and it is roughly **tied** with vanilla
  RAG on token cost. Its honest wins are: ~332× cheaper than full-context at a
  long horizon, and far higher accuracy than RAG on facts that change over time.

- **Synthetic benchmark.** `LIFELONG-MEM` uses clean subject keys. Real dialogue
  needs subject extraction from free text, which is out of scope here (see open
  issues).

Nothing in this project fabricates results, relabels baselines, or reports
numbers it did not compute from a live run.
