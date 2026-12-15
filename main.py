"""Run the Researcher-Writer-Reviewer workflow."""
import logging
import sys

from graph import build_graph, save_diagram


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler("workflow.log", mode="w")],
    )


def main():
    setup_logging()
    topic = " ".join(sys.argv[1:]) or "Benefits of renewable energy"

    graph = build_graph()
    save_diagram(graph)

    initial_state = {"topic": topic, "revision_count": 0, "status": "pending"}
    final_state = graph.invoke(initial_state)

    print("\n" + "=" * 60 + "\nFINAL STATE\n" + "=" * 60)
    for key in ("topic", "status", "revision_count", "score", "feedback"):
        print(f"{key:15}: {final_state.get(key)}")
    print("\n--- EVIDENCE ---\n" + final_state["evidence"])
    print("\n--- GENERATED ANSWER (DRAFT) ---\n" + final_state["draft"])


if __name__ == "__main__":
    main()
