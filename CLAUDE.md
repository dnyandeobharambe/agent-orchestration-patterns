# Agent Orchestration Patterns — Personal Learning Reference

## Purpose
Personal study repo. Working examples of orchestration patterns.
Not portfolio. Not production. Just understanding how patterns work.

## Stack
- Python 3.11+
- LangGraph — primary orchestration framework
- python-dotenv for config
- Gemini Flash — free tier, no API key cost

## Requirements
langchain
langgraph
langchain-google-genai
python-dotenv

## Patterns to Build
01-react        — single agent, reason + act loop
02-plan-execute — plan first, then execute steps  
03-multi-agent  — two agents coordinating on a task
04-human-loop   — pause mid-task for human input

## Structure per Pattern
├── README.md   — what the pattern is, when to use it
├── agent.py    — working implementation
└── demo.py     — run to see the pattern in action

## Domain
Keep it simple — device compliance checking.
Same IoT domain as mcp-security-patterns for consistency.