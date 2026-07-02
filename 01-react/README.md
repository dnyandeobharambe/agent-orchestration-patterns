# 01 — ReAct

## What it is
A single agent loops through **Reason -> Act -> Observe** until it has
enough evidence to give a final answer. On each turn the LLM decides
either to call a tool or to respond. Tool results are fed back in as
observations, and the loop continues until the model stops calling tools.

LangGraph's `create_react_agent` implements this loop directly: it wires
an LLM with bound tools into a small graph (`agent` node <-> `tools` node)
and handles the looping for you.

## When to use it
- The task requires gathering evidence before answering (lookups,
  calculations, multi-step checks).
- You don't know in advance how many tool calls are needed — the agent
  decides dynamically, one step at a time.
- You want the simplest possible agent: no fixed plan, no multiple
  specialized roles, just one model with tools.

## When *not* to use it
- The steps are known ahead of time and don't depend on intermediate
  results -> see `02-plan-execute`.
- The task benefits from multiple specialized perspectives -> see
  `03-multi-agent`.
- A human needs to approve or provide input mid-task -> see
  `04-human-loop`.

## This example
Domain: IoT device compliance checking. Given a device ID, the agent uses
four tools (`get_device_info`, `check_firmware`, `check_open_ports`,
`check_checkin_freshness`) to gather evidence and reasons its way to a
COMPLIANT / NON-COMPLIANT verdict with justification.

## Run it
```bash
pip install -r ../requirements.txt
cp ../.env.example ../.env   # then fill in GOOGLE_API_KEY
python demo.py
```
