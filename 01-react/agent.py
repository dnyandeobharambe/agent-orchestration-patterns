"""ReAct pattern: a single agent alternates between reasoning and tool calls
until it has enough evidence to answer.

Domain: IoT device compliance checking. Given a device ID, the agent
gathers evidence (firmware, open ports, check-in freshness) via tools and
reasons its way to a COMPLIANT / NON-COMPLIANT verdict.
"""
import os

from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent

load_dotenv()

# --- Mock device fleet -------------------------------------------------------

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


# --- Tools the agent can call -------------------------------------------------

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

SYSTEM_PROMPT = """You are a device compliance auditor for an IoT fleet.
Given a device ID, use the available tools to gather evidence, then reason
step by step about whether the device is COMPLIANT or NON-COMPLIANT.
A device is NON-COMPLIANT if its firmware is outdated, it has risky open
ports, or it hasn't checked in within 30 days.
Always finish with a clear verdict and the specific reasons behind it."""


def build_agent():
    """Build the ReAct agent graph (reason -> act -> observe, looped by LangGraph)."""
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    llm = ChatGoogleGenerativeAI(model=model_name, temperature=0)
    return create_react_agent(llm, TOOLS, prompt=SYSTEM_PROMPT)


def extract_text(content) -> str:
    """Gemini can return message content as a plain string or as a list of
    content blocks (e.g. text + thought-signature blocks); normalize to text."""
    if isinstance(content, str):
        return content
    parts = [block["text"] for block in content if isinstance(block, dict) and "text" in block]
    return "\n".join(parts)
