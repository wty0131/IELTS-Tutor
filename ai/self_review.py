"""AI self-review mechanism — two-pass verification for all AI outputs.

Every AI-generated output is reviewed by a second Claude call with:
- Different system prompt (QA focus)
- Temperature = 0 (deterministic, consistent)
- Structured checklist: accuracy, consistency, format, difficulty, naturalness

If issues are found, the CORRECTED version is returned.
Both raw and reviewed outputs are logged to the ai_reviews database table.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import time
from typing import Any

from core.database import get_db, AIReviewRepository
from core.models import AIReview

logger = logging.getLogger(__name__)


def review_output(
    ai_client,
    raw_output: str,
    content_type: str,
    input_summary: str = "",
) -> dict[str, Any]:
    """
    Run AI self-review on generated content.

    content_type: 'writing_correction' | 'speaking_assessment' | 'question_gen' | 'vocab_examples'

    Returns:
        {
            "raw_output": original AI output,
            "reviewed_output": corrected version (or original if clean),
            "review_passed": True if no issues found,
            "issues": list of issue descriptions,
        }
    """
    if not raw_output or not raw_output.strip():
        return {
            "raw_output": raw_output,
            "reviewed_output": raw_output,
            "review_passed": True,
            "issues": [],
        }

    from ai.prompts import SELF_REVIEW_SYSTEM, SELF_REVIEW_PROMPT
    from core.config import get_config

    config = get_config()
    if not config.ai_self_review_enabled:
        return {
            "raw_output": raw_output,
            "reviewed_output": raw_output,
            "review_passed": True,
            "issues": [],
        }

    if not ai_client.is_available:
        return {
            "raw_output": raw_output,
            "reviewed_output": raw_output,
            "review_passed": True,
            "issues": [],
        }

    prompt = SELF_REVIEW_PROMPT.format(
        content_type=content_type,
        input_summary=input_summary[:500],
        ai_output=raw_output[:8000],  # Truncate for review
    )

    start = time.monotonic()
    review_text = ai_client.send(
        prompt,
        system=SELF_REVIEW_SYSTEM,
        temperature=0.0,  # Always use 0 for review
    )
    latency = int((time.monotonic() - start) * 1000)

    # Parse review response
    passed, issues, corrected = _parse_review(review_text, raw_output)

    # If corrected output is empty or clearly not valid, keep the raw output
    if not corrected or len(corrected.strip()) < 20:
        corrected = raw_output

    # Log to database
    _log_review(
        content_type=content_type,
        input_hash=hashlib.sha256(input_summary.encode()).hexdigest()[:16],
        raw_output=raw_output[:5000],
        review_passed=passed,
        issues=issues,
        corrected_output=corrected[:5000] if corrected else raw_output[:5000],
        model=ai_client.model,
        latency_ms=latency,
    )

    if passed:
        logger.info("Self-review PASSED for %s", content_type)
    else:
        logger.warning("Self-review found %d issues for %s: %s", len(issues), content_type, "; ".join(issues))

    return {
        "raw_output": raw_output,
        "reviewed_output": corrected if not passed else raw_output,
        "review_passed": passed,
        "issues": issues,
    }


def _parse_review(review_text: str, fallback: str) -> tuple[bool, list[str], str]:
    """Parse the self-review JSON response."""
    try:
        # Try to extract JSON
        json_match = re.search(r"\{[\s\S]*\}", review_text)
        if json_match:
            data = json.loads(json_match.group())
            passed = data.get("passed", True)
            issues = data.get("issues", [])
            if isinstance(issues, str):
                issues = [issues]
            corrected = data.get("corrections") or data.get("corrected_output") or fallback
            return passed, issues, corrected if isinstance(corrected, str) else fallback
    except (json.JSONDecodeError, AttributeError):
        pass

    # If parsing fails, assume passed
    return True, [], fallback


def review_content(ai_client, raw_output: str, content_type: str) -> str:
    """Convenience: review and return corrected content (or original if clean)."""
    result = review_output(ai_client, raw_output, content_type)
    return result["reviewed_output"] or result["raw_output"]


def _log_review(
    content_type: str,
    input_hash: str,
    raw_output: str,
    review_passed: bool,
    issues: list[str],
    corrected_output: str,
    model: str,
    latency_ms: int,
) -> None:
    """Persist review to ai_reviews table."""
    try:
        db = get_db()
        repo = AIReviewRepository(db)
        review = AIReview(
            review_type=content_type,
            input_hash=input_hash,
            raw_output=raw_output,
            review_passed=review_passed,
            issues_found=issues,
            corrected_output=corrected_output,
            model_version=model,
            latency_ms=latency_ms,
        )
        repo.insert(review)
    except Exception as e:
        logger.warning("Failed to log AI review: %s", e)


def get_review_stats() -> dict[str, Any]:
    """Get statistics on AI self-review effectiveness."""
    try:
        db = get_db()
        repo = AIReviewRepository(db)
        return {
            "total_reviews": repo.count(),
            "fail_rate": repo.get_fail_rate(),
        }
    except Exception:
        return {"total_reviews": 0, "fail_rate": 0.0}
