"""
Unit tests for ML analysis functions
Tests mathematical consistency and prediction accuracy
"""
import pytest
import numpy as np
from app.ml.analysis import (
    _confidence_level,
    _advanced_handicaps,
    _team_goal_achievements,
    _btts_detailed,
    _exact_winning_margins,
    _exact_goal_totals,
    _score_matrix,
    _fit_poisson,
)


class TestConfidenceLevel:
    """Test confidence classification"""

    def test_elite_confidence(self):
        assert _confidence_level(0.95) == "Elite Confidence"
        assert _confidence_level(0.90) == "Elite Confidence"

    def test_very_high_confidence(self):
        assert _confidence_level(0.89) == "Very High Confidence"
        assert _confidence_level(0.85) == "Very High Confidence"

    def test_high_confidence(self):
        assert _confidence_level(0.84) == "High Confidence"
        assert _confidence_level(0.80) == "High Confidence"

    def test_strong_confidence(self):
        assert _confidence_level(0.79) == "Strong Confidence"
        assert _confidence_level(0.75) == "Strong Confidence"

    def test_medium_confidence(self):
        assert _confidence_level(0.74) == "Medium Confidence"
        assert _confidence_level(0.65) == "Medium Confidence"

    def test_low_confidence(self):
        assert _confidence_level(0.64) == "Low Confidence"
        assert _confidence_level(0.30) == "Low Confidence"


class TestScoreMatrix:
    """Test Poisson score matrix generation"""

    def test_matrix_shape(self):
        """Matrix should be 11x11 for MAX_GOALS=10"""
        matrix = _score_matrix(1.5, 1.2)
        assert matrix.shape == (11, 11)

    def test_matrix_sum(self):
        """All probabilities should sum to ~1.0"""
        matrix = _score_matrix(1.5, 1.2)
        total = np.sum(matrix)
        assert abs(total - 1.0) < 0.0001, f"Matrix sum {total} != 1.0"

    def test_matrix_values(self):
        """All values should be probabilities (0-1)"""
        matrix = _score_matrix(2.0, 1.5)
        assert np.all(matrix >= 0), "Found negative probabilities"
        assert np.all(matrix <= 1), "Found probabilities > 1"

    def test_symmetric_home_advantage(self):
        """Higher home xG should shift probability toward home scores"""
        home_strong = _score_matrix(2.5, 1.0)
        home_weak = _score_matrix(1.0, 2.5)
        # Home strong should have higher probability for home>away
        assert np.sum(home_strong[2:, 0]) > np.sum(home_weak[2:, 0])


class TestAdvancedHandicaps:
    """Test handicap calculations"""

    def test_handicap_probabilities_sum(self):
        """Success + Push + Failure should sum to 1.0"""
        matrix = _score_matrix(1.8, 1.2)
        handicaps = _advanced_handicaps(matrix)

        for h in handicaps["home"]:
            total = h["success_probability"] + h["push_probability"] + h["failure_probability"]
            assert abs(total - 1.0) < 0.001, f"Handicap probabilities sum to {total}"

        for h in handicaps["away"]:
            total = h["success_probability"] + h["push_probability"] + h["failure_probability"]
            assert abs(total - 1.0) < 0.001, f"Handicap probabilities sum to {total}"

    def test_handicap_confidence_assigned(self):
        """All handicaps should have confidence levels"""
        matrix = _score_matrix(1.8, 1.2)
        handicaps = _advanced_handicaps(matrix)

        for h in handicaps["home"]:
            assert "confidence" in h
            assert h["confidence"] in [
                "Elite Confidence", "Very High Confidence", "High Confidence",
                "Strong Confidence", "Medium Confidence", "Low Confidence"
            ]

    def test_home_handicap_logic(self):
        """Home -1.5 should require home to win by 2+"""
        # Create matrix favoring home heavily
        matrix = _score_matrix(3.0, 0.5)
        handicaps = _advanced_handicaps(matrix)

        home_minus_15 = [h for h in handicaps["home"] if "-1.5" in h["line"]][0]
        # With strong home advantage, this should have decent success probability
        assert home_minus_15["success_probability"] > 0.3


class TestTeamGoalAchievements:
    """Test team goal threshold probabilities"""

    def test_monotonic_decrease(self):
        """P(1+) > P(2+) > P(3+) > P(4+) > P(5+)"""
        matrix = _score_matrix(2.0, 1.5)
        achievements = _team_goal_achievements(matrix)

        home_probs = [a["probability"] for a in achievements["home"]]
        assert home_probs == sorted(home_probs, reverse=True), "Home probabilities not monotonic"

        away_probs = [a["probability"] for a in achievements["away"]]
        assert away_probs == sorted(away_probs, reverse=True), "Away probabilities not monotonic"

    def test_one_plus_goals_reasonable(self):
        """P(1+ goals) should be high for normal xG"""
        matrix = _score_matrix(1.5, 1.5)
        achievements = _team_goal_achievements(matrix)

        home_1plus = achievements["home"][0]["probability"]
        away_1plus = achievements["away"][0]["probability"]

        assert home_1plus > 0.6, f"Home 1+ goals too low: {home_1plus}"
        assert away_1plus > 0.6, f"Away 1+ goals too low: {away_1plus}"


class TestBTTSDetailed:
    """Test BTTS combinations"""

    def test_btts_combinations_count(self):
        """Should return 12 BTTS combinations"""
        matrix = _score_matrix(1.8, 1.5)
        btts = _btts_detailed(matrix)
        assert len(btts) == 12, f"Expected 12 BTTS combos, got {len(btts)}"

    def test_btts_probabilities_valid(self):
        """All BTTS probabilities should be 0-1"""
        matrix = _score_matrix(1.8, 1.5)
        btts = _btts_detailed(matrix)

        for b in btts:
            assert 0 <= b["probability"] <= 1, f"Invalid probability: {b['probability']}"

    def test_btts_1plus_equals_standard(self):
        """'Both teams 1+ goals' should match standard BTTS"""
        matrix = _score_matrix(1.8, 1.5)
        btts = _btts_detailed(matrix)

        standard_btts = float(np.sum(matrix[1:, 1:]))
        btts_1plus = [b for b in btts if "Both teams 1+ goals" in b["outcome"]][0]

        assert abs(btts_1plus["probability"] - standard_btts) < 0.001


class TestExactWinningMargins:
    """Test winning margin calculations"""

    def test_margins_sum_check(self):
        """All home margins + all away margins + draw should sum to ~1.0"""
        matrix = _score_matrix(1.8, 1.5)
        margins = _exact_winning_margins(matrix)

        home_total = sum(m["probability"] for m in margins["home"])
        away_total = sum(m["probability"] for m in margins["away"])
        draw_prob = float(np.sum(np.diag(matrix)))

        total = home_total + away_total + draw_prob
        assert abs(total - 1.0) < 0.01, f"Margins sum to {total}, expected 1.0"


class TestExactGoalTotals:
    """Test exact goal total distribution"""

    def test_totals_sum_to_one(self):
        """All goal totals should sum to 1.0"""
        matrix = _score_matrix(2.0, 1.5)
        totals = _exact_goal_totals(matrix)

        total_prob = sum(t["probability"] for t in totals)
        assert abs(total_prob - 1.0) < 0.001, f"Goal totals sum to {total_prob}"

    def test_totals_ranked(self):
        """Goal totals should be sorted by probability descending"""
        matrix = _score_matrix(2.0, 1.5)
        totals = _exact_goal_totals(matrix)

        probs = [t["probability"] for t in totals]
        assert probs == sorted(probs, reverse=True), "Goal totals not properly ranked"


class TestMathematicalConsistency:
    """Test overall mathematical consistency"""

    def test_win_draw_loss_sum(self):
        """Win + Draw + Loss probabilities should sum to 1.0"""
        matrix = _score_matrix(1.8, 1.3)
        idx = np.arange(11)
        diff = np.subtract.outer(idx, idx)

        home_win = float(np.sum(matrix[diff > 0]))
        draw = float(np.sum(matrix[diff == 0]))
        away_win = float(np.sum(matrix[diff < 0]))

        total = home_win + draw + away_win
        assert abs(total - 1.0) < 0.0001, f"Win/Draw/Loss sum to {total}"

    def test_goal_line_consistency(self):
        """Over 2.5 + Under 2.5 should sum to 1.0"""
        matrix = _score_matrix(2.0, 1.5)
        idx = np.arange(11)
        total = np.add.outer(idx, idx)

        over_25 = float(np.sum(matrix[total > 2.5]))
        under_25 = float(np.sum(matrix[total < 2.5]))

        # Note: exactly 2.5 is impossible, so they should sum to 1.0
        total_prob = over_25 + under_25
        assert abs(total_prob - 1.0) < 0.0001, f"Over/Under 2.5 sum to {total_prob}"

    def test_btts_consistency(self):
        """BTTS Yes + BTTS No should sum to 1.0"""
        matrix = _score_matrix(1.8, 1.5)

        btts_yes = float(np.sum(matrix[1:, 1:]))
        btts_no = float(np.sum(matrix[0, :])) + float(np.sum(matrix[1:, 0]))

        total = btts_yes + btts_no
        assert abs(total - 1.0) < 0.0001, f"BTTS Yes/No sum to {total}"


class TestEdgeCases:
    """Test edge cases and boundary conditions"""

    def test_very_low_xg(self):
        """System should handle very low expected goals"""
        matrix = _score_matrix(0.3, 0.2)
        assert np.sum(matrix) > 0.99  # Should still sum to ~1

        achievements = _team_goal_achievements(matrix)
        # With very low xG, 1+ goals should be unlikely
        assert achievements["home"][0]["probability"] < 0.5

    def test_very_high_xg(self):
        """System should handle very high expected goals"""
        matrix = _score_matrix(4.0, 3.5)
        assert np.sum(matrix) > 0.95  # May lose some probability at high values

        achievements = _team_goal_achievements(matrix)
        # With high xG, 1+ goals should be very likely
        assert achievements["home"][0]["probability"] > 0.95

    def test_equal_teams(self):
        """Equal teams should have symmetric probabilities"""
        matrix = _score_matrix(1.5, 1.5)
        idx = np.arange(11)
        diff = np.subtract.outer(idx, idx)

        home_win = float(np.sum(matrix[diff > 0]))
        away_win = float(np.sum(matrix[diff < 0]))

        # Should be approximately equal
        assert abs(home_win - away_win) < 0.05, f"Equal teams not symmetric: {home_win} vs {away_win}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
