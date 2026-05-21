"""Unit tests for AI self-review mechanism (without actual API calls)."""
import json
import pytest
from ai.self_review import _parse_review, review_output


class MockAIClient:
    """Mock AI client that returns predefined responses."""
    def __init__(self, available=True, model="claude-sonnet-4-6"):
        self.is_available = available
        self.model = model
        self._calls = []

    def send(self, prompt, system="", temperature=0.0, max_tokens=None):
        self._calls.append({"prompt": prompt, "system": system, "temperature": temperature})
        # Return a mock review response
        return json.dumps({
            "passed": True,
            "issues": [],
            "corrections": None,
        })


class TestSelfReviewParsing:
    def test_parse_clean_review(self):
        """Valid JSON review with no issues."""
        review = json.dumps({
            "passed": True,
            "issues": [],
            "corrections": None,
        })
        passed, issues, corrected = _parse_review(review, "original content")
        assert passed is True
        assert issues == []
        assert corrected == "original content"

    def test_parse_failed_review(self):
        """Review that found issues with corrections."""
        review = json.dumps({
            "passed": False,
            "issues": ["Band score inconsistent with criteria breakdown"],
            "corrections": "corrected content here",
        })
        passed, issues, corrected = _parse_review(review, "original")
        assert passed is False
        assert len(issues) == 1
        assert corrected == "corrected content here"

    def test_parse_invalid_json_returns_passed(self):
        """Malformed review text should default to passed."""
        passed, issues, corrected = _parse_review("not json at all", "fallback text")
        assert passed is True
        assert corrected == "fallback text"

    def test_parse_json_with_surrounding_text(self):
        """JSON embedded in markdown/text should still parse."""
        review = """Here is my review:
        ```json
        {"passed": false, "issues": ["Grammar error in correction #2"], "corrections": "fixed version"}
        ```
        That's my assessment."""
        passed, issues, corrected = _parse_review(review, "original")
        assert passed is False
        assert "Grammar error in correction #2" in issues
        assert corrected == "fixed version"


class TestSelfReviewDisabled:
    def test_review_disabled_when_client_unavailable(self):
        """When AI client is unavailable, review should pass through raw output."""
        client = MockAIClient(available=False)
        result = review_output(client, "some content", "writing_correction")
        assert result["review_passed"] is True
        assert result["reviewed_output"] == "some content"
        assert result["issues"] == []

    def test_review_empty_content(self):
        """Empty content should be passed through without review."""
        client = MockAIClient(available=True)
        result = review_output(client, "", "writing_correction")
        assert result["review_passed"] is True
        assert result["issues"] == []


class TestSelfReviewIntegration:
    def test_full_review_flow(self):
        """Simulate complete Pass1→Pass2 flow."""
        client = MockAIClient(available=True)

        # Simulate Pass 1: generating a writing correction
        raw_output = json.dumps({
            "overall_band": 7.0,
            "task_achievement": {"score": 7, "justification": "Good task response"},
            "coherence_cohesion": {"score": 7, "justification": "Well organized"},
            "lexical_resource": {"score": 7, "justification": "Good vocabulary"},
            "grammatical_range": {"score": 7, "justification": "Good grammar"},
        })

        # Pass 2: self-review
        result = review_output(client, raw_output, "writing_correction")
        assert result["raw_output"] == raw_output
        assert result["review_passed"] is True
