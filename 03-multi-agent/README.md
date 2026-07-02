# 03 — Multi-Agent

## What it is
Two (or more) agents with distinct roles coordinate on a single task,
handing off control to each other. Each agent has its own system prompt,
its own subset of tools, and its own area of responsibility. A router
(or the agents themselves) decides when to hand off.

## When to use it
- The task needs distinct expertise or perspectives that don't fit well
  into one prompt (e.g., an investigator that gathers evidence, and a
  reviewer that judges it).
- You want to isolate tool access per role for clarity or safety.
- Separating concerns makes each agent's prompt simpler and easier to
  reason about than one agent doing everything.

## When *not* to use it
- One agent with a good tool set already solves the task -> `01-react`.
- The task is fully sequential and doesn't need distinct roles ->
  `02-plan-execute`.

## This example
Domain: IoT device compliance checking, same mock fleet as `01-react`. An
**Inspector** agent (a ReAct sub-agent with the same compliance tools as
`01-react`) investigates a device and writes up findings with a
preliminary verdict. Those findings are handed off — via LangGraph state,
no back-and-forth — to a **Reviewer** agent, which checks that the
evidence actually supports the verdict and issues the final
COMPLIANT / NON-COMPLIANT call.

## Run it
```bash
pip install -r ../requirements.txt
cp ../.env.example ../.env   # then fill in GOOGLE_API_KEY
python demo.py
```
