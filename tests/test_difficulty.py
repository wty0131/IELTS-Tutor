"""Unit tests for difficulty analysis module."""
import pytest
from engine.difficulty import (
    calculate_ielts_band,
    flesch_kincaid_reading_ease,
    awl_density,
    _simple_tokenize,
    _count_syllables,
)


class TestFleschKincaid:
    def test_simple_text_high_score(self):
        """Simple short sentences → high FK score (easier)."""
        text = "The cat sat on the mat. It was a good day. The sun was warm."
        score = flesch_kincaid_reading_ease(text)
        assert score > 60  # Should be easy/standard

    def test_complex_text_low_score(self):
        """Long sentences with academic words → low FK score (harder)."""
        text = (
            "Notwithstanding the considerable methodological challenges inherent in the analysis, "
            "the fundamental assumptions underlying the theoretical framework appear to retain "
            "their conceptual validity and empirical significance."
        )
        score = flesch_kincaid_reading_ease(text)
        assert score < 60  # Should be harder

    def test_empty_text_returns_zero(self):
        assert flesch_kincaid_reading_ease("") == 0.0
        assert flesch_kincaid_reading_ease("...") == 0.0


class TestSyllableCounting:
    def test_short_words(self):
        assert _count_syllables("cat") == 1
        assert _count_syllables("the") == 1
        assert _count_syllables("a") == 1

    def test_common_words(self):
        assert _count_syllables("water") == 2
        assert _count_syllables("computer") == 3
        assert _count_syllables("education") >= 3


class TestAWLDensity:
    def test_awl_text_high_density(self):
        """Text with many AWL words should have high density."""
        text = (
            "The research methodology provides a significant framework for analysis. "
            "The data indicates consistent patterns across the economic sector. "
            "This approach establishes a fundamental principle for subsequent investigation."
        )
        density = awl_density(text)
        assert density > 0.05  # At least 5% AWL words

    def test_simple_text_low_density(self):
        """Everyday text should have low AWL density."""
        text = "I went to the store to buy some bread and milk for breakfast."
        density = awl_density(text)
        assert density < 0.08  # Very few AWL words

    def test_empty_text_zero(self):
        assert awl_density("") == 0.0


class TestIELTSBand:
    def test_academic_text_high_band(self):
        """Academic text → band 7.0+"""
        text = (
            "The comprehensive analysis of economic data indicates a significant correlation "
            "between policy frameworks and environmental outcomes. Researchers have established "
            "methodological approaches to evaluate the fundamental factors contributing to "
            "sustainable development and resource allocation."
        )
        result = calculate_ielts_band(text)
        assert result["ielts_band"] >= 6.5

    def test_simple_text_low_band(self):
        """Simple text → band 5.0-5.5"""
        text = "My name is John. I like to play football with my friends. The weather is nice today."
        result = calculate_ielts_band(text)
        assert result["ielts_band"] <= 6.0

    def test_result_structure(self):
        """Result dict should have all expected keys."""
        result = calculate_ielts_band("The analysis demonstrates the significance of the data.")
        assert "ielts_band" in result
        assert "fk_score" in result
        assert "fk_grade" in result
        assert "awl_density" in result
        assert "base_band" in result
        assert "awl_adjustment" in result
        assert 5.0 <= result["ielts_band"] <= 9.0


class TestTokenization:
    def test_simple_tokenize(self):
        tokens = _simple_tokenize("The cat sat on the mat, and it was happy!")
        assert "cat" in tokens
        assert "happy" in tokens
        assert "," not in tokens
        assert "!" not in tokens
        assert all(t.isalpha() for t in tokens)
