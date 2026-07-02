"""Run the human-in-the-loop compliance workflow against a few sample
devices, pausing for a real y/n answer whenever a device is non-compliant.
"""
import uuid

from agent import DEVICE_DB, build_agent
from langgraph.types import Command


def audit_device(agent, device_id: str) -> None:
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    result = agent.invoke({"device_id": device_id}, config=config)

    if "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        print(f"\n[PENDING ACTION] {payload['question']}")
        answer = input("> ").strip()
        result = agent.invoke(Command(resume=answer), config=config)

    print(f"Outcome: {result['outcome']}")


def main() -> None:
    agent = build_agent()
    for device_id in DEVICE_DB:
        audit_device(agent, device_id)


if __name__ == "__main__":
    main()
