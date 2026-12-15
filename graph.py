
"""Graph definition: Researcher -> Writer -> Reviewer -> Revision loop."""
from langgraph.graph import END, START, StateGraph

from nodes import researcher_node, reviewer_node, writer_node
from state import WorkflowState

MAX_ATTEMPTS = 3
TARGET_SCORE = 10


def review_decision(state: WorkflowState) -> str:
    """Decide whether to revise the article or finish the workflow."""
    score = state.get("score", 0)
    attempts = state.get("revision_count", 0)

    if score >= TARGET_SCORE:
        return "end"

    if attempts >= MAX_ATTEMPTS:
        return "end"

    return "revise"


def build_graph():
    builder = StateGraph(WorkflowState)

    builder.add_node("researcher", researcher_node)
    builder.add_node("writer", writer_node)
    builder.add_node("reviewer", reviewer_node)

    builder.add_edge(START, "researcher")
    builder.add_edge("researcher", "writer")
    builder.add_edge("writer", "reviewer")

    builder.add_conditional_edges(
        "reviewer",
        review_decision,
        {
            "revise": "writer",
            "end": END,
        },
    )

    return builder.compile()


def save_diagram(graph, mermaid_path="workflow_diagram.mmd", png_path="workflow_diagram.png"):
    """Document the graph structure as Mermaid text (and PNG when possible)."""
    drawable = graph.get_graph()
    with open(mermaid_path, "w") as f:
        f.write(drawable.draw_mermaid())
    try:
        with open(png_path, "wb") as f:
            f.write(drawable.draw_mermaid_png())
    except Exception as exc:
        print(f"(PNG not generated: {exc.__class__.__name__}; Mermaid file saved)")
