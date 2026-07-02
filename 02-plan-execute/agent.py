"""Plan-Execute pattern: a planner produces a complete, ordered list of
steps up front; an executor then works through them one at a time with no
further LLM involvement until all steps are done. A final synthesis step
turns the collected evidence into a verdict.

This is the key difference from ReAct (01-react): the model decides the
*whole* plan once, instead of deciding one action at a time based on the
latest observation.

Domain: IoT device compliance checking (same mock fleet as 01-react).
"""
import os
from typing import List, Literal, TypedDict

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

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


# --- Step functions -----------------------------------------------------------
# Plain functions, not LLM tools: once the plan is set, execution is
# deterministic and doesn't need the model to decide what to call next.

def get_device_info(device_id: str) -> str:
    device = DEVICE_DB.get(device_id)
    if not device:
        return f"No device found with ID '{device_id}'."
    return (
        f"firmware_version={device['firmware_version']}, "
        f"open_ports={device['open_ports']}, "
        f"last_checkin_days_ago={device['last_checkin_days_ago']}"
    )


def check_firmware(device_id: str) -> str:
    device = DEVICE_DB.get(device_id)
    if not device:
        return f"No device found with ID '{device_id}'."
    current = device["firmware_version"]
    if current == LATEST_FIRMWARE:
        return f"Firmware {current} is up to date."
    return f"Firmware {current} is OUTDATED. Latest is {LATEST_FIRMWARE}."


def check_open_ports(device_id: str) -> str:
    device = DEVICE_DB.get(device_id)
    if not device:
        return f"No device found with ID '{device_id}'."
    risky = [p for p in device["open_ports"] if p in RISKY_PORTS]
    if risky:
        return f"RISKY open ports found: {risky}."
    return "No risky open ports found."


def check_checkin_freshness(device_id: str) -> str:
    device = DEVICE_DB.get(device_id)
    if not device:
        return f"No device found with ID '{device_id}'."
    days = device["last_checkin_days_ago"]
    if days > MAX_CHECKIN_GAP_DAYS:
        return f"STALE: last check-in was {days} days ago (limit is {MAX_CHECKIN_GAP_DAYS})."
    return f"Fresh: last check-in was {days} days ago."


StepName = Literal[
    "get_device_info", "check_firmware", "check_open_ports", "check_checkin_freshness"
]

STEP_FUNCTIONS = {
    "get_device_info": get_device_info,
    "check_firmware": check_firmware,
    "check_open_ports": check_open_ports,
    "check_checkin_freshness": check_checkin_freshness,
}


# --- Planner output schema -----------------------------------------------------

class Plan(BaseModel):
    steps: List[StepName] = Field(
        description="Ordered list of compliance checks to run for this device."
    )


# --- Graph state ----------------------------------------------------------------

class ComplianceState(TypedDict):
    device_id: str
    plan: List[str]
    step_results: List[str]
    current_step: int
    verdict: str


def get_llm() -> ChatGoogleGenerativeAI:
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    return ChatGoogleGenerativeAI(model=model_name, temperature=0)


# --- Nodes ------------------------------------------------------------------------

def plan_node(state: ComplianceState) -> dict:
    """Ask the model for a complete ordered plan before any execution happens."""
    planner = get_llm().with_structured_output(Plan)
    prompt = (
        f"Create an ordered plan of compliance checks for device '{state['device_id']}'.\n"
        f"Available checks: {', '.join(STEP_FUNCTIONS)}.\n"
        "Always start with get_device_info to gather context, then run the "
        "checks needed to determine compliance."
    )
    plan = planner.invoke(prompt)
    print(f"Plan for {state['device_id']}: {plan.steps}")
    return {"plan": plan.steps, "current_step": 0, "step_results": []}


def execute_node(state: ComplianceState) -> dict:
    """Execute the next step in the plan. No LLM call — the plan is already fixed."""
    step_name = state["plan"][state["current_step"]]
    result = STEP_FUNCTIONS[step_name](state["device_id"])
    print(f"  [{state['current_step'] + 1}/{len(state['plan'])}] {step_name} -> {result}")
    return {
        "step_results": state["step_results"] + [f"{step_name}: {result}"],
        "current_step": state["current_step"] + 1,
    }


def has_more_steps(state: ComplianceState) -> str:
    return "execute" if state["current_step"] < len(state["plan"]) else "synthesize"


def synthesize_node(state: ComplianceState) -> dict:
    """Turn the collected evidence from every executed step into a final verdict."""
    evidence = "\n".join(state["step_results"])
    prompt = (
        f"Based on this evidence for device '{state['device_id']}', give a final "
        "COMPLIANT or NON-COMPLIANT verdict with the specific reasons behind it.\n\n"
        f"Evidence:\n{evidence}"
    )
    response = get_llm().invoke(prompt)
    return {"verdict": response.content}


def build_agent():
    """Build the plan-execute graph: plan once, then execute steps until done."""
    graph = StateGraph(ComplianceState)
    graph.add_node("plan", plan_node)
    graph.add_node("execute", execute_node)
    graph.add_node("synthesize", synthesize_node)

    graph.add_edge(START, "plan")
    graph.add_edge("plan", "execute")
    graph.add_conditional_edges(
        "execute", has_more_steps, {"execute": "execute", "synthesize": "synthesize"}
    )
    graph.add_edge("synthesize", END)

    return graph.compile()
