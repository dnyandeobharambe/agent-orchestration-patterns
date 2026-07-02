"""Run the ReAct compliance agent against a few sample devices."""
from agent import DEVICE_DB, build_agent, extract_text


def check_device(agent, device_id: str) -> None:
    print(f"\n=== Checking {device_id} ===")
    query = f"Is device '{device_id}' compliant? Walk through your reasoning."
    result = agent.invoke({"messages": [("user", query)]})
    print(extract_text(result["messages"][-1].content))


def main() -> None:
    agent = build_agent()
    for device_id in DEVICE_DB:
        check_device(agent, device_id)


if __name__ == "__main__":
    main()
