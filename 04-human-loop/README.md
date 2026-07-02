# 04 — Human-in-the-Loop

## What it is
The agent pauses mid-task to ask for human input or approval before
continuing. LangGraph supports this via checkpointing + interrupts: the
graph execution stops at a designated point, returns control to the
caller, and resumes later with the human's response injected into state.

## When to use it
- An action is risky or irreversible enough to need human sign-off
  (e.g., quarantining a device, pushing a firmware update).
- The agent is uncertain and would benefit from a human tie-breaker.
- Compliance/audit requirements mandate a human checkpoint.

## When *not* to use it
- The task is fully automatable and low-risk -> any of the other three
  patterns without an interrupt.

## This example
Domain: IoT device compliance checking, same mock fleet as `01-react`. An
`audit` node runs the same deterministic checks as `02-plan-execute`
(firmware, ports, check-in). If the device is compliant, the graph
finishes immediately. If it's NON-COMPLIANT, an `approval` node calls
`interrupt(...)` to pause the graph and surface a pending action —
"Quarantine it? (y/n)" — to the caller. `demo.py` reads a real answer
from the terminal and resumes the graph with `Command(resume=answer)`,
which either quarantines the device or flags it for manual follow-up.

A `MemorySaver` checkpointer is required for this to work: it's what lets
the graph save its state at the interrupt and pick back up later.

This pattern is about the pause/resume mechanism itself, so the checks
here are plain Python (like `02-plan-execute`) with no LLM call — no
API key needed.

## Run it
```bash
pip install -r ../requirements.txt
python demo.py
```
