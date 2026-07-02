# 02 — Plan-Execute

## What it is
A **planner** step produces an ordered list of steps up front. An
**executor** then works through the steps one at a time (optionally
re-planning if a step's result invalidates the rest of the plan). This
splits "figure out what to do" from "do it," unlike ReAct where both
happen interleaved, one decision at a time.

## When to use it
- The task decomposes cleanly into a known sequence of sub-tasks.
- You want visibility/control over the plan before execution starts
  (e.g., for logging, approval, or cost estimation).
- Steps are mostly independent, so re-planning on every tool result
  (as ReAct does) is wasted reasoning.

## When *not* to use it
- The next step genuinely depends on unpredictable intermediate results
  -> `01-react` is more flexible.
- The task is a single well-defined check -> plain ReAct is simpler.

## This example
Domain: IoT device compliance checking, same mock fleet as `01-react`.
A `plan` node asks Gemini for a complete ordered list of checks to run
(`get_device_info`, `check_firmware`, `check_open_ports`,
`check_checkin_freshness`) as structured output. An `execute` node then
runs each step in order with plain Python — no further LLM calls — and
collects the results. Once every step has run, a `synthesize` node feeds
all the evidence back to Gemini for a final COMPLIANT / NON-COMPLIANT
verdict.

Compare with `01-react`: there, the model decides one action at a time
based on the latest observation. Here, the whole plan is fixed before
any step executes.

## Run it
```bash
pip install -r ../requirements.txt
cp ../.env.example ../.env   # then fill in GOOGLE_API_KEY
python demo.py
```
