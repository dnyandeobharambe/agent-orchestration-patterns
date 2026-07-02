"""Multi-Agent pattern: two agents with distinct roles hand off a task in
sequence. The Inspector gathers evidence and reaches a preliminary
finding; the Reviewer checks that finding against the evidence and issues
the final verdict. No back-and-forth — a simple one-way handoff.

Domain: IoT device compliance checking (same mock fleet as 01-react).
"""
import os
from typing import TypedDict

from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import create_react_agent

load_dotenv()

# --- Mock device fleet (same as 01-react) ------------------------------------

DEVICE_DB = {
    "sensor-042": {
        "firmware_version": "1.2.0",
        "open_ports": [22, 8080],
        "last_checkin_days_ago": 2,
    },
    "gateway-007": {
        "firmware_version": "2.1.0",
        "open_ports": [443],
        "last_checkin_days_ago": 45,
    },
    "camera-013": {
        "firmware_version": "0.9.5",
        "open_ports": [23, 80, 554],
        "last_checkin_days_ago": 1,
    },
}

LATEST_FIRMWARE = "2.1.0"
RISKY_PORTS = {21, 23, 80, 8080}  # unencrypted / legacy protocols
MAX_CHECKIN_GAP_DAYS = 30


# --- Tools available to the Inspector ------------------------------------------

@tool
def get_device_info(device_id: str) -> str:
    """Look up raw device data (firmware version, open ports, last check-in) by device ID."""
    device = DEVICE_DB.get(device_id)
    if not device:
        return f"No device found with ID '{device_id}'."
    return (
        f"firmware_version={device['firmware_version']}, "
        f"open_ports={device['open_ports']}, "
        f"last_checkin_days_ago={device['last_checkin_days_ago']}"
    )


@tool
def check_firmware(device_id: str) -> str:
    """Check whether a device's firmware is up to date against the latest known version."""
    device = DEVICE_DB.get(device_id)
    if not device:
        return f"No device found with ID '{device_id}'."
    current = device["firmware_version"]
    if current == LATEST_FIRMWARE:
        return f"Firmware {current} is up to date."
    return f"Firmware {current} is OUTDATED. Latest is {LATEST_FIRMWARE}."


@tool
def check_open_ports(device_id: str) -> str:
    """Check a device's open ports for known-risky/unencrypted protocols."""
    device = DEVICE_DB.get(device_id)
    if not device:
        return f"No device found with ID '{device_id}'."
    risky = [p for p in device["open_ports"] if p in RISKY_PORTS]
    if risky:
        return f"RISKY open ports found: {risky}."
    return "No risky open ports found."


@tool
def check_checkin_freshness(device_id: str) -> str:
    """Check whether a device has checked in within the allowed 30-day window."""
    device = DEVICE_DB.get(device_id)
    if not device:
        return f"No device found with ID '{device_id}'."
    days = device["last_checkin_days_ago"]
    if days > MAX_CHECKIN_GAP_DAYS:
        return f"STALE: last check-in was {days} days ago (limit is {MAX_CHECKIN_GAP_DAYS})."
    return f"Fresh: last check-in was {days} days ago."


TOOLS = [get_device_info, check_firmware, check_open_ports, check_checkin_freshness]

INSPECTOR_PROMPT = """You are the Inspector on a two-agent compliance team.
Use the available tools to gather evidence about the device, then write up
your findings and a preliminary COMPLIANT / NON-COMPLIANT verdict with the
evidence that supports it. Be specific — your findings will be checked by
a Reviewer, so cite the exact evidence for each claim."""

REVIEWER_PROMPT = """You are the Reviewer on a two-agent compliance team.
You receive the Inspector's findings and must check that the evidence
actually supports the stated verdict. Point out any gaps or unsupported
claims, then close with the FINAL verdict — COMPLIANT or NON-COMPLIANT —
and a short justification. If you agree with the Inspector, say so
explicitly."""


def get_llm() -> ChatGoogleGenerativeAI:
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    return ChatGoogleGenerativeAI(model=model_name, temperature=0)


# --- Graph state ----------------------------------------------------------------

class HandoffState(TypedDict):
    device_id: str
    inspector_findings: str
    final_verdict: str


# --- Nodes ------------------------------------------------------------------------

def extract_text(content) -> str:
    """Gemini can return message content as a plain string or as a list of
    content blocks (e.g. text + thought-signature blocks); normalize to text."""
    if isinstance(content, str):
        return content
    parts = [block["text"] for block in content if isinstance(block, dict) and "text" in block]
    return "\n".join(parts)


def inspector_node(state: HandoffState) -> dict:
    inspector = create_react_agent(get_llm(), TOOLS, prompt=INSPECTOR_PROMPT)
    query = (
        f"Investigate device '{state['device_id']}' and report your compliance "
        "findings with supporting evidence."
    )
    result = inspector.invoke({"messages": [("user", query)]})
    findings = extract_text(result["messages"][-1].content)
    print("--- Inspector findings ---")
    print(findings)
    return {"inspector_findings": findings}


def reviewer_node(state: HandoffState) -> dict:
    prompt = (
        f"Device: {state['device_id']}\n\n"
        f"Inspector's findings:\n{state['inspector_findings']}\n\n"
        "Review these findings for soundness and issue the final verdict."
    )
    response = get_llm().invoke([("system", REVIEWER_PROMPT), ("user", prompt)])
    print("\n--- Reviewer verdict ---")
    print(response.content)
    return {"final_verdict": response.content}


def build_agent():
    """Build the multi-agent graph: Inspector hands off findings to Reviewer."""
    graph = StateGraph(HandoffState)
    graph.add_node("inspector", inspector_node)
    graph.add_node("reviewer", reviewer_node)

    graph.add_edge(START, "inspector")
    graph.add_edge("inspector", "reviewer")
    graph.add_edge("reviewer", END)

    return graph.compile()
