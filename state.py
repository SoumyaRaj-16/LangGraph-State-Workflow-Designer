"""Typed shared state for the Researcher-Writer-Reviewer workflow."""
from typing import TypedDict


class WorkflowState(TypedDict, total=False):
    topic: str            # subject to research and write about
    evidence: str         # research notes produced by the Researcher
    draft: str            # article produced by the Writer
    feedback: str         # review comments produced by the Reviewer
    score: int            # review score (1-10)
    revision_count: int   # number of drafts written so far
    status: str           # pending -> researched -> drafted -> reviewed
