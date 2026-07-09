"""A 60-second tour of perpetua: teach it facts, change some, then query across
a long horizon of noise. Run: python examples/demo.py
"""
from __future__ import annotations

from perpetua import PerpetuaAgent


def main() -> None:
    agent = PerpetuaAgent(episodic_capacity=16, semantic_budget=128)

    # session 1: plant a permanent fact + a mutable one
    agent.observe("Remember permanently: my safe combination is 04-19-88.",
                  subject="secret.safe", session=1, step=0)
    agent.observe("Update: I live in Denver now.", subject="user.city",
                  session=1, step=1)

    # thousands of turns of unrelated chatter across many "sessions"
    for i in range(3000):
        agent.observe(f"Random note {i}: the coffee was fine and the build was green.",
                      session=2 + i // 40, step=i)

    # the user moves twice more, deep into the horizon
    agent.observe("Update: I live in Austin now.", subject="user.city",
                  session=90, step=9001)
    agent.observe("Update: I live in Seattle now.", subject="user.city",
                  session=95, step=9500)

    print("== after ~3000 turns ==")
    print("Where do I live now? ->",
          "CORRECT" if agent.ask("Where do I live now?", "Seattle") else "WRONG")
    print("Still remember the old city Denver as current? ->",
          "leaked (bad)" if agent.ask("Where do I live now?", "Denver") else "no (good)")
    print("Safe combination (planted 3000 turns ago)? ->",
          "CORRECT" if agent.ask("What is my safe combination?", "04-19-88") else "WRONG")

    fp = agent.store.footprint()
    print("\n== memory footprint (bounded) ==")
    print(f"  semantic facts held : {fp['semantic_total']} (current: {fp['semantic_current']})")
    print(f"  consolidations      : {fp['consolidations']}")
    print(f"  evictions           : {fp['evictions']} (compacted, not lost)")
    print(f"  fact overrides       : {fp['overrides']}")
    print(f"  peak context tokens : {agent.meter.work_tokens} total attended")


if __name__ == "__main__":
    main()
