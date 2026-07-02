"""Run the plan-execute compliance agent against a few sample devices."""
from agent import DEVICE_DB, build_agent


def audit_device(agent, device_id: str) -> None:
    print(f"\n=== Auditing {device_id} ===")
    result = agent.invoke({"device_id": device_id})
    print(f"Verdict: {result['verdict']}")


def main() -> None:
    agent = build_agent()
    for device_id in DEVICE_DB:
        audit_device(agent, device_id)


if __name__ == "__main__":
    main()
