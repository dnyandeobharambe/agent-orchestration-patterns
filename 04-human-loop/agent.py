"""Human-in-the-Loop pattern: the agent pauses before taking a risky action
and waits for a human decision before proceeding. Implemented with
LangGraph's `interrupt` + a checkpointer: execution stops mid-graph,
control returns to the caller, and the graph resumes later with the
human's answer injected into state.

Domain: IoT device compliance checking (same mock fleet as 01-react).
"""
from typing import List, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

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
NON_COMPLIANT_FLAGS = ("OUTDATED", "RISKY", "STALE")


def check_firmware(device_id: str) -> str:
    device = DEVICE_DB[device_id]
    current = device["firmware_version"]
    if current == LATEST_FIRMWARE:
        return f"Firmware {current} is up to date."
    return f"Firmware {current} is OUTDATED. Latest is {LATEST_FIRMWARE}."


def check_open_ports(device_id: str) -> str:
    device = DEVICE_DB[device_id]
    risky = [p for p in device["open_ports"] if p in RISKY_PORTS]
    if risky:
        return f"RISKY open ports found: {risky}."
    return "No risky open ports found."


def check_checkin_freshness(device_id: str) -> str:
    device = DEVICE_DB[device_id]
    days = device["last_checkin_days_ago"]
    if days > MAX_CHECKIN_GAP_DAYS:
        return f"STALE: last check-in was {days} days ago (limit is {MAX_CHECKIN_GAP_DAYS})."
    return f"Fresh: last check-in was {days} days ago."


# --- Graph state ----------------------------------------------------------------

class AuditState(TypedDict):
    device_id: str
    findings: List[str]
    is_compliant: bool
    human_decision: str
    outcome: str


# --- Nodes ------------------------------------------------------------------------

def audit_node(state: AuditState) -> dict:
    device_id = state["device_id"]
    findings = [
        check_firmware(device_id),
        check_open_ports(device_id),
        check_checkin_freshness(device_id),
    ]
    is_compliant = not any(flag in f for f in findings for flag in NON_COMPLIANT_FLAGS)
    print(f"\n=== Auditing {device_id} ===")
    for f in findings:
        print(f"  - {f}")
    return {"findings": findings, "is_compliant": is_compliant}


def route_after_audit(state: AuditState) -> str:
    return "finish" if state["is_compliant"] else "approval"


def approval_node(state: AuditState) -> dict:
    """Pause here and hand control back to the caller until a human responds."""
    decision = interrupt(
        {
            "device_id": state["device_id"],
            "findings": state["findings"],
            "question": (
                f"Device '{state['device_id']}' is NON-COMPLIANT. "
                "Quarantine it? (y/n)"
            ),
        }
    )
    return {"human_decision": decision}


def act_node(state: AuditState) -> dict:
    if state["human_decision"].strip().lower().startswith("y"):
        outcome = f"Device '{state['device_id']}' quarantined."
    else:
        outcome = f"Quarantine declined for '{state['device_id']}'; flagged for manual follow-up."
    return {"outcome": outcome}


def finish_node(state: AuditState) -> dict:
    return {"outcome": f"Device '{state['device_id']}' is compliant. No action needed."}


def build_agent():
    """Build the human-in-the-loop graph. Requires a checkpointer so the
    graph can pause at `approval` and resume later with a human decision."""
    graph = StateGraph(AuditState)
    graph.add_node("audit", audit_node)
    graph.add_node("approval", approval_node)
    graph.add_node("act", act_node)
    graph.add_node("finish", finish_node)

    graph.add_edge(START, "audit")
    graph.add_conditional_edges(
        "audit", route_after_audit, {"approval": "approval", "finish": "finish"}
    )
    graph.add_edge("approval", "act")
    graph.add_edge("act", END)
    graph.add_edge("finish", END)

    return graph.compile(checkpointer=MemorySaver())
