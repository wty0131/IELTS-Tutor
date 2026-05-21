"""Unit tests for SM-2 spaced repetition algorithm."""
import pytest
from modules.vocabulary.srs import sm2_update, SRSResult


class TestSM2:
    def test_perfect_response_first_time(self):
        """First perfect response → learning, interval=1, EF increases."""
        result = sm2_update(5, ease_factor=2.5, interval_days=0, repetitions=0)
        assert result.state == "learning"
        assert result.interval_days == 1
        assert result.repetitions == 1
        assert result.ease_factor > 2.5

    def test_perfect_response_progression(self):
        """Consecutive perfect responses should grow interval exponentially."""
        ef, interval, reps = 2.5, 0, 0
        intervals = []
        for q in [5, 5, 5, 5, 5]:
            result = sm2_update(q, ef, interval, reps)
            ef = result.ease_factor
            interval = result.interval_days
            reps = result.repetitions
            intervals.append(interval)
        # Should be: 1, 6, ~16, ~45, ~130
        assert intervals[0] == 1
        assert intervals[1] == 6
        assert intervals[2] >= 15
        assert intervals[3] >= 40
        assert intervals[4] >= 100

    def test_failure_resets_repetitions(self):
        """Quality < 3 should reset repetitions to 0 and interval to 1."""
        result = sm2_update(0, ease_factor=2.5, interval_days=30, repetitions=5)
        assert result.repetitions == 0
        assert result.interval_days == 1
        assert result.state in ("new", "learning")

    def test_barely_correct_first_time(self):
        """Quality=3 on first review → learning, interval=1."""
        result = sm2_update(3, ease_factor=2.5, interval_days=0, repetitions=0)
        assert result.state == "learning"
        assert result.interval_days == 1

    def test_ease_factor_never_below_1_3(self):
        """EF should never drop below 1.3."""
        ef = 1.3
        for _ in range(10):
            result = sm2_update(0, ef, interval_days=1, repetitions=0)
            ef = result.ease_factor
            assert ef >= 1.3

    def test_mastered_threshold(self):
        """After 5+ consecutive perfect reviews with high EF, state = mastered."""
        ef, interval, reps = 2.5, 0, 0
        for _ in range(6):
            result = sm2_update(5, ef, interval, reps)
            ef = result.ease_factor
            interval = result.interval_days
            reps = result.repetitions
        assert result.state == "mastered"

    def test_quality_out_of_range_raises(self):
        with pytest.raises(ValueError):
            sm2_update(6)
        with pytest.raises(ValueError):
            sm2_update(-1)

    def test_next_review_is_future_date(self):
        from datetime import date
        result = sm2_update(5, interval_days=7)
        today = date.today().isoformat()
        assert result.next_review > today

    def test_known_sm2_values(self):
        """Verify against known SM-2 outputs for specific inputs."""
        # Q=4, EF=2.5, interval=0, reps=0
        result = sm2_update(4, 2.5, 0, 0)
        assert result.interval_days == 1
        # EF formula: 2.5 + (0.1 - (5-4)*(0.08+(5-4)*0.02)) = 2.5 - 0.0 = 2.5
        assert result.ease_factor == 2.5
