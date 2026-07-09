# Architecture

perpetua turns aleph-memory's cheap associative *lookup* into a *lifelong memory*
by adding a consolidation hierarchy on top of it. This document explains each
layer and the design decisions behind the honest benchmark numbers.

```
  observe(text, subject?)                      question
        │                                          │
        ▼                                          ▼
  ┌───────────────┐   overflow    ┌───────────────────────┐   retrieve(cue,k)
  │  EPISODIC     │ ───────────▶  │  consolidate()         │ ─────────────────▶ top-k
  │  buffer       │               │  · decay all traces    │   (current facts
  │  (bounded)    │               │  · upsert keyed facts  │    only, O(N_sem))
  └───────────────┘               │  · dedup non-keyed     │
                                  │  · enforce budget      │
                                  └───────────┬────────────┘
                                              ▼
                                  ┌───────────────────────┐
                                  │  SEMANTIC store        │
                                  │  addr → MemoryItem     │  by_subject: subj→addr (current)
                                  │  (budget-bounded)      │  provenance: subj→history
                                  └───────────────────────┘
```

## 1. Retrieval primitive (inherited from aleph-memory)

`perpetua/embedding.py` vendors aleph's two functions:

- `embed(text)` — a signed hashed bag-of-words vector. O(tokens) to build,
  dependency-free, deterministic. Not a strong encoder; a **stand-in** for a
  learned/photonic/quantum feature map. Swap it and the cost/growth/supersession
  results are unchanged.
- `cosine(a, b)` — dot product of unit vectors.
- `content_address(x)` — stable BLAKE2b address; equal payloads → one address,
  giving free dedup.

Retrieval is a single linear scan scoring every candidate by cosine — **O(N)** in
the number of candidates, tiny constant. Because the candidate set is
budget-bounded (below), retrieval cost is effectively **O(1) in the horizon** once
the store is warm.

## 2. Episodic buffer

`observe()` appends a raw `MemoryItem` to a small ring (`episodic_capacity`, default
32). This is the short-term trace. When it fills, `consolidate()` fires
automatically; a query also forces a consolidation so it always sees durable
state. Initial importance is set here from three signals:

- the caller's `importance` hint,
- a **salience bonus** parsed from the text ("remember permanently", "never
  forget", "critical", …) via a small transparent regex — auditable, not a
  learned classifier,
- a standing bonus for **keyed** facts (a fact worth naming is worth keeping).

## 3. Consolidation (episodic → semantic)

`consolidate()` is the step that produces forgetting-resistance. In order:

1. **Decay.** Every semantic trace's importance is multiplied by `decay`
   (default 0.98). This is what bounds growth adaptively: unused traces fade and
   eventually lose the eviction contest. **But** current *keyed* facts decay only
   to a **floor** (`keyed_floor`, default 2.0), so committed knowledge survives an
   arbitrary horizon of unrelated chatter. (Without this floor, a permanent fact
   stated once in session 0 decays as 0.98^k and gets evicted — the exact
   catastrophic-forgetting bug we caught and fixed during development; see the
   test `test_permanent_fact_survives_long_horizon`.)

2. **Upsert keyed facts.** For an item with a `subject`:
   - identical re-assertion → **reinforce** the existing fact (importance up), no
     history fork;
   - different value → the prior value is marked `superseded_by` the new addr,
     the new value becomes current, and the old value is retained in
     `provenance[subject].history`. `overrides` is incremented.

3. **Dedup non-keyed facts** by content address; repeats reinforce.

4. **Enforce budget.** If the store exceeds `semantic_budget`, evict
   lowest-priority items first — *superseded/non-current before current*, then by
   importance. Evicted content is compacted to a one-line summary in
   `evicted_summaries` so recall **degrades gracefully** instead of silently
   dropping to zero.

## 4. Semantic store + supersession

Three structures keep truth current:

- `semantic: addr → MemoryItem` — the durable facts.
- `by_subject: subject → addr` — points at the **current** value of each subject.
- `provenance: subject → history[]` — the full chain of values (for "what was it
  before?" queries and auditability).

`retrieve()` returns **only `is_current` items**, so a query about a mutated
subject yields the latest truth. This single rule is why perpetua's `latest`-fact
accuracy is ~0.99 while vanilla RAG's collapses to ~0.26 at long horizons: RAG has
no supersession and returns every stale value it ever embedded.

## 5. Why the cost claims hold

- **Peak context is flat.** A query assembles at most `k` retrieved facts
  (default 6), independent of horizon → peak single-context tokens stay ~constant
  (~54 in the benchmark). Full-context's peak grows with the transcript.
- **Total work is O(questions), not O(horizon²).** Full-context re-reads the whole
  transcript per question (super-linear); perpetua reads a fixed-size context per
  question.
- **Store footprint is bounded** by `semantic_budget` regardless of how many
  observations arrive — verified under a 2000-observation flood in
  `test_bounded_growth_under_flood`.

## 6. Honesty boundary

The benchmark's default answerer (`cost.MockLLM`) marks an answer correct iff the
gold fact is a contiguous token subsequence of the assembled context. This
isolates **memory quality** from model reasoning by construction — the number
answers "did the memory system put the right fact in front of the model?" To test
the full stack, `ollama_llm.OllamaLLM` is a drop-in answerer that asks a real
local model; the harness is otherwise identical. CI always uses the mock so it
stays hermetic and deterministic.
