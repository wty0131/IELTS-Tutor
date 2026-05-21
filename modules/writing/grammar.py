"""Local grammar checking using language_tool_python."""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

_language_tool = None


def _get_tool():
    global _language_tool
    if _language_tool is None:
        try:
            import language_tool_python
            _language_tool = language_tool_python.LanguageTool("en-US")
            logger.info("LanguageTool initialized")
        except ImportError:
            logger.warning("language_tool_python not installed")
            return None
        except Exception as e:
            logger.warning("LanguageTool init failed: %s", e)
            return None
    return _language_tool


def check_grammar(text: str) -> list[dict[str, Any]]:
    """
    Run local grammar check on text.
    Returns list of {message, replacements, context, offset, length, category}.
    """
    tool = _get_tool()
    if tool is None:
        return []

    try:
        matches = tool.check(text)
        issues = []
        for m in matches[:20]:  # Limit to 20 issues
            issues.append({
                "message": m.message,
                "replacements": m.replacements[:3] if m.replacements else [],
                "context": m.context,
                "offset": m.offset,
                "length": m.errorLength,
                "category": m.category,
                "rule_id": m.ruleId,
            })
        return issues
    except Exception as e:
        logger.warning("Grammar check error: %s", e)
        return []


def is_available() -> bool:
    return _get_tool() is not None
