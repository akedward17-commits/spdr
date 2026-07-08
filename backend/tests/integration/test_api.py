"""
Integration tests for API endpoints
Tests end-to-end functionality and response formats
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from main import app


@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)


class TestHealthEndpoint:
    """Test health check endpoint"""

    def test_health_check(self, client):
        """Health endpoint should return OK"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"


class TestFixturesAPI:
    """Test fixtures endpoints"""

    def test_matchweek_endpoint(self, client):
        """GET /api/fixtures/matchweek should return list"""
        response = client.get("/api/fixtures/matchweek?days_ahead=7")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_matchweek_with_league_filter(self, client):
        """Matchweek should support league filtering"""
        response = client.get("/api/fixtures/matchweek?days_ahead=7&league_code=PL")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # All fixtures should be from PL if any returned
        if len(data) > 0:
            assert all(f.get("league_code") == "PL" for f in data)

    def test_fixture_detail(self, client):
        """GET /api/fixtures/{id} should return fixture details"""
        # First get a fixture ID
        response = client.get("/api/fixtures/matchweek?days_ahead=30")
        if response.status_code == 200 and len(response.json()) > 0:
            fixture_id = response.json()[0]["id"]

            # Now get detail
            detail_response = client.get(f"/api/fixtures/{fixture_id}")
            assert detail_response.status_code == 200
            fixture = detail_response.json()
            assert "id" in fixture
            assert "home_team" in fixture
            assert "away_team" in fixture

    def test_fixture_analysis(self, client):
        """GET /api/fixtures/{id}/analysis should return full analysis"""
        # Get a fixture
        response = client.get("/api/fixtures/matchweek?days_ahead=30")
        if response.status_code == 200 and len(response.json()) > 0:
            fixture_id = response.json()[0]["id"]

            # Get analysis
            analysis_response = client.get(f"/api/fixtures/{fixture_id}/analysis")

            # May return 404 if insufficient data, that's OK for testing
            if analysis_response.status_code == 200:
                analysis = analysis_response.json()

                # Check standard fields
                assert "fixture" in analysis
                assert "outcome_probabilities" in analysis
                assert "expected_goals" in analysis
                assert "correct_scores" in analysis

                # Check advanced predictions fields
                assert "advanced_handicaps" in analysis
                assert "team_goal_achievements" in analysis
                assert "btts_detailed" in analysis
                assert "exact_winning_margins" in analysis
                assert "exact_goal_totals" in analysis
                assert "match_result_combinations" in analysis
                assert "btts_combinations" in analysis
                assert "team_totals_advanced" in analysis
                assert "top_20_predictions" in analysis

                # Validate structure
                assert "home" in analysis["advanced_handicaps"]
                assert "away" in analysis["advanced_handicaps"]
                assert isinstance(analysis["top_20_predictions"], list)
                assert len(analysis["top_20_predictions"]) <= 20


class TestPredictionsAPI:
    """Test predictions endpoints"""

    def test_top_picks(self, client):
        """GET /api/predictions/top should return top EV picks"""
        response = client.get("/api/predictions/top?min_ev=0.05")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

        # If picks exist, verify structure
        if len(data) > 0:
            pick = data[0]
            assert "id" in pick
            assert "fixture" in pick
            assert "market" in pick
            assert "predicted_outcome" in pick
            assert "probability" in pick
            assert "ev" in pick
            assert "kelly_fraction" in pick

            # Verify EV filtering works
            assert pick["ev"] >= 0.05


class TestBankrollAPI:
    """Test bankroll management endpoints"""

    def test_get_bankroll(self, client):
        """GET /api/bankroll/ should return bankroll info"""
        response = client.get("/api/bankroll/")
        assert response.status_code == 200
        data = response.json()
        assert "amount" in data

    def test_set_bankroll(self, client):
        """POST /api/bankroll/ should update bankroll"""
        response = client.post("/api/bankroll/", json={"amount": 1000, "note": "Test"})
        assert response.status_code == 200

        # Verify it was set
        get_response = client.get("/api/bankroll/")
        assert get_response.json()["amount"] == 1000

    def test_get_bets(self, client):
        """GET /api/bankroll/bets should return bet history"""
        response = client.get("/api/bankroll/bets")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestLeaguesAPI:
    """Test leagues endpoints"""

    def test_get_leagues(self, client):
        """GET /api/leagues/ should return available leagues"""
        response = client.get("/api/leagues/")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestResponseFormats:
    """Test response format consistency"""

    def test_fixture_response_format(self, client):
        """Fixture responses should have consistent format"""
        response = client.get("/api/fixtures/matchweek?days_ahead=7")
        if response.status_code == 200 and len(response.json()) > 0:
            fixture = response.json()[0]

            required_fields = ["id", "league", "home_team", "away_team", "match_date", "status"]
            for field in required_fields:
                assert field in fixture, f"Missing required field: {field}"

    def test_analysis_probabilities_valid(self, client):
        """All probabilities in analysis should be 0-1"""
        response = client.get("/api/fixtures/matchweek?days_ahead=30")
        if response.status_code == 200 and len(response.json()) > 0:
            fixture_id = response.json()[0]["id"]
            analysis_response = client.get(f"/api/fixtures/{fixture_id}/analysis")

            if analysis_response.status_code == 200:
                analysis = analysis_response.json()

                # Check outcome probabilities
                outcome = analysis["outcome_probabilities"]
                assert 0 <= outcome["home_win"] <= 1
                assert 0 <= outcome["draw"] <= 1
                assert 0 <= outcome["away_win"] <= 1

                # Check sum equals 1
                total = outcome["home_win"] + outcome["draw"] + outcome["away_win"]
                assert 0.99 <= total <= 1.01, f"Probabilities sum to {total}"

                # Check advanced predictions
                for pred in analysis["top_20_predictions"]:
                    assert 0 <= pred["probability"] <= 1, f"Invalid probability: {pred['probability']}"


class TestErrorHandling:
    """Test error responses"""

    def test_invalid_fixture_id(self, client):
        """Should return 404 for non-existent fixture"""
        response = client.get("/api/fixtures/999999")
        assert response.status_code == 404

    def test_invalid_fixture_analysis(self, client):
        """Should return 404 for non-existent fixture analysis"""
        response = client.get("/api/fixtures/999999/analysis")
        assert response.status_code == 404

    def test_invalid_parameters(self, client):
        """Should handle invalid query parameters gracefully"""
        response = client.get("/api/fixtures/matchweek?days_ahead=invalid")
        # Should return 422 for validation error
        assert response.status_code == 422


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
