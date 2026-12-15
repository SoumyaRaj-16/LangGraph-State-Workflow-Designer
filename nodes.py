
"""Agent node functions for the Researcher-Writer-Reviewer workflow."""
import logging
import re

from llm import call_llm
from state import WorkflowState

logger = logging.getLogger("workflow")

MIN_WORDS = 200
MAX_WORDS = 250


def count_words(text: str) -> int:
    """Count words in generated text."""
    return len(re.findall(r"\b[\w]+(?:[-'][\w]+)*\b", text))


def researcher_node(state: WorkflowState) -> dict:
    logger.info("[START] researcher | topic=%r", state["topic"])

    try:
        evidence = call_llm(
            f"Research '{state['topic']}' thoroughly.\n\n"
            "Prepare balanced research notes covering:\n"
            "1. Five major benefits.\n"
            "2. Three important challenges or limitations.\n"
            "3. Specific real-world examples.\n"
            "4. Reliable statistics with source and year, if available.\n"
            "5. Practical applications.\n\n"
            "Use clear bullet points. Never invent statistics, studies, "
            "or sources.",
            system=(
                "You are a careful research assistant. "
                "Prioritize factual accuracy and balanced evidence."
            ),
        )
    except Exception:
        logger.exception("[FAILED] researcher")
        raise

    logger.info("[DONE] researcher | evidence_chars=%d", len(evidence))
    return {"evidence": evidence, "status": "researched"}


def writer_node(state: WorkflowState) -> dict:
    revision = state.get("revision_count", 0)
    logger.info("[START] writer | revision=%d", revision)

    prompt = (
        f"Write a balanced, well-structured article about "
        f"'{state['topic']}'.\n\n"
        "STRICT REQUIREMENT: Write between 200 and 250 words. "
        "Aim for approximately 220 words.\n\n"
        "Include:\n"
        "1. A concise introduction.\n"
        "2. Major benefits supported by evidence.\n"
        "3. Specific real-world examples.\n"
        "4. Important challenges and limitations.\n"
        "5. A meaningful conclusion.\n\n"
        "Use only the supplied research. Do not invent facts or statistics. "
        "Avoid repetition and unnecessary explanations.\n"
        "Return only the article.\n\n"
        f"RESEARCH EVIDENCE:\n{state['evidence']}"
    )

    if state.get("feedback"):
        prompt += (
            f"\n\nPREVIOUS REVIEWER FEEDBACK:\n{state['feedback']}\n\n"
            "Address the specific weaknesses identified by the reviewer. "
            "Preserve correct information and stay within the word limit."
        )

    try:
        draft = call_llm(
            prompt,
            system=(
                "You are an expert evidence-based article writer. "
                "Follow word limits carefully. Write accurately and concisely."
            ),
        )

        # Allow up to two corrections when the generated length is invalid.
        for attempt in range(2):
            word_count = count_words(draft)

            if MIN_WORDS <= word_count <= MAX_WORDS:
                break

            logger.warning(
                "[WORD COUNT] Attempt %d: %d words. Correcting.",
                attempt + 1,
                word_count,
            )

            draft = call_llm(
                f"Rewrite the following article to contain approximately "
                f"220 words and strictly between {MIN_WORDS} and "
                f"{MAX_WORDS} words. Preserve the important facts, "
                "examples, challenges and conclusion. Remove repetition. "
                "Do not invent information. Return only the article.\n\n"
                f"ARTICLE:\n{draft}",
                system=(
                    "You are a precise editor. Follow the word limit "
                    "strictly while preserving meaning and accuracy."
                ),
            )

        word_count = count_words(draft)

        # Enforce the maximum without cutting a sentence in half.
        if word_count > MAX_WORDS:
            sentences = re.split(r'(?<=[.!?])\s+', draft.strip())
            kept = []

            for sentence in sentences:
                candidate = " ".join(kept + [sentence])

                if count_words(candidate) > MAX_WORDS:
                    break

                kept.append(sentence)

            draft = " ".join(kept)
            word_count = count_words(draft)

        if not MIN_WORDS <= word_count <= MAX_WORDS:
            logger.warning(
                "[WORD COUNT WARNING] Final draft has %d words; "
                "required range is %d-%d.",
                word_count,
                MIN_WORDS,
                MAX_WORDS,
            )

    except Exception:
        logger.exception("[FAILED] writer")
        raise

    revisions = revision + 1

    logger.info(
        "[DONE] writer | words=%d draft_chars=%d revision_count=%d",
        word_count,
        len(draft),
        revisions,
    )

    return {
        "draft": draft,
        "revision_count": revisions,
        "status": "drafted",
    }


def _parse_score(text: str) -> int:
    match = re.search(r"SCORE\s*[:=]\s*(10|[1-9])\b", text, re.IGNORECASE)

    if not match:
        match = re.search(r"\b(10|[1-9])\b", text)

    return max(1, min(10, int(match.group(1)))) if match else 5


def reviewer_node(state: WorkflowState) -> dict:
    logger.info("[START] reviewer")

    try:
        review = call_llm(
            "Evaluate the article against the supplied research evidence.\n\n"
            "Evaluate:\n"
            "1. Factual accuracy.\n"
            "2. Supporting evidence.\n"
            "3. Specific real-world examples.\n"
            "4. Coverage of benefits.\n"
            "5. Balanced challenges and limitations.\n"
            "6. Clarity, grammar and structure.\n"
            "7. Completeness and relevance.\n"
            "8. Compliance with the 200-250-word requirement.\n\n"
            "Scoring guide:\n"
            "9-10: Excellent, accurate, balanced and comprehensive.\n"
            "7-8: Good, with noticeable improvements needed.\n"
            "5-6: Adequate but missing important details.\n"
            "1-4: Incomplete or contains significant weaknesses.\n\n"
            "Award 10 only when all criteria are exceptionally well met. "
            "Do not demand statistics absent from the evidence. "
            "Do not reward unsupported claims. Give specific, actionable "
            "feedback in two or three sentences.\n\n"
            "Reply in exactly this format:\n"
            "SCORE: <1-10>\n"
            "FEEDBACK: <two or three sentences>\n\n"
            f"EVIDENCE:\n{state['evidence']}\n\n"
            f"ARTICLE:\n{state['draft']}",
            system=(
                "You are a strict, fair and consistent professional editor. "
                "Evaluate objectively. Never inflate scores or invent "
                "weaknesses."
            ),
        )
    except Exception:
        logger.exception("[FAILED] reviewer")
        raise

    score = _parse_score(review)
    feedback = review.split("FEEDBACK:", 1)[-1].strip()

    logger.info("[DONE] reviewer | score=%d", score)

    return {
        "score": score,
        "feedback": feedback,
        "status": "reviewed",
    }
