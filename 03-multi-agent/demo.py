"""Run the multi-agent compliance workflow against a few sample devices."""
from agent import DEVICE_DB, build_agent


def audit_device(agent, device_id: str) -> None:
    print(f"\n=== Device: {device_id} ===")
    agent.invoke({"device_id": device_id})


def main() -> None:
    agent = build_agent()
    for device_id in DEVICE_DB:
        audit_device(agent, device_id)


if __name__ == "__main__":
    main()
