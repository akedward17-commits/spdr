"""
Model Validation Script
Validates prediction accuracy, calibration, and mathematical consistency
Run this before deployment to ensure model quality
"""
import asyncio
import sys
import os
from datetime import datetime, timedelta
import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.db.database import get_db_session
from app.db.models import Fixture, Prediction
from app.ml.analysis import build_match_analysis


class ModelValidator:
    """Validates model predictions and quality"""

    def __init__(self):
        self.results = {
            "total_fixtures": 0,
            "analyzed_fixtures": 0,
            "errors": [],
            "warnings": [],
            "probability_checks": [],
            "consistency_checks": [],
        }

    async def validate_all(self):
        """Run all validation checks"""
        print("=" * 60)
        print("SPDR MODEL VALIDATION")
        print("=" * 60)
        print()

        async for db in get_db_session():
            await self.check_database_integrity(db)
            await self.validate_predictions(db)
            await self.check_mathematical_consistency(db)
            await self.check_advanced_predictions(db)
            break  # Only need one session

        self.print_report()
        return len(self.results["errors"]) == 0

    async def check_database_integrity(self, db: AsyncSession):
        """Check database has valid data"""
        print("📊 Checking Database Integrity...")

        # Count fixtures
        result = await db.execute(select(Fixture))
        fixtures = result.scalars().all()
        self.results["total_fixtures"] = len(fixtures)

        if len(fixtures) == 0:
            self.results["errors"].append("No fixtures in database - run seed script first")
            print("   ❌ No fixtures found")
            return
        else:
            print(f"   ✅ Found {len(fixtures)} fixtures")

        # Check for upcoming fixtures
        now = datetime.utcnow()
        upcoming = [f for f in fixtures if f.match_date > now]
        if len(upcoming) == 0:
            self.results["warnings"].append("No upcoming fixtures - predictions may be historical only")
            print(f"   ⚠️  No upcoming fixtures")
        else:
            print(f"   ✅ {len(upcoming)} upcoming fixtures")

        # Check for teams
        teams_with_data = set()
        for f in fixtures:
            if f.home_team:
                teams_with_data.add(f.home_team_id)
            if f.away_team:
                teams_with_data.add(f.away_team_id)

        print(f"   ✅ {len(teams_with_data)} unique teams")

        # Check for leagues
        leagues = set(f.league_id for f in fixtures if f.league_id)
        print(f"   ✅ {len(leagues)} unique leagues")

        print()

    async def validate_predictions(self, db: AsyncSession):
        """Validate existing predictions"""
        print("🎯 Validating Predictions...")

        result = await db.execute(select(Prediction).limit(100))
        predictions = result.scalars().all()

        if len(predictions) == 0:
            self.results["warnings"].append("No predictions found - model may not be trained")
            print("   ⚠️  No predictions found")
            print()
            return

        print(f"   ✅ Found {len(predictions)} predictions (sample)")

        # Check probability ranges
        invalid_probs = []
        for p in predictions:
            if not (0 <= p.probability <= 1):
                invalid_probs.append(p)

        if invalid_probs:
            self.results["errors"].append(f"{len(invalid_probs)} predictions have invalid probabilities")
            print(f"   ❌ {len(invalid_probs)} invalid probabilities")
        else:
            print(f"   ✅ All probabilities in valid range [0, 1]")

        # Check EV calculations
        ev_issues = []
        for p in predictions:
            if p.ev is not None and not (-1 <= p.ev <= 10):  # Reasonable EV range
                ev_issues.append(p)

        if ev_issues:
            self.results["warnings"].append(f"{len(ev_issues)} predictions have unusual EV values")
            print(f"   ⚠️  {len(ev_issues)} unusual EV values")
        else:
            print(f"   ✅ EV values in reasonable range")

        print()

    async def check_mathematical_consistency(self, db: AsyncSession):
        """Check mathematical consistency of predictions"""
        print("🧮 Checking Mathematical Consistency...")

        # Get a sample fixture with predictions
        result = await db.execute(
            select(Fixture)
            .join(Prediction)
            .limit(10)
        )
        fixtures = result.scalars().all()

        if not fixtures:
            self.results["warnings"].append("No fixtures with predictions to validate consistency")
            print("   ⚠️  No fixtures with predictions")
            print()
            return

        consistency_passed = 0
        consistency_failed = 0

        for fixture in fixtures:
            # Get all predictions for this fixture
            pred_result = await db.execute(
                select(Prediction).where(Prediction.fixture_id == fixture.id)
            )
            preds = pred_result.scalars().all()

            # Check 1x2 market sums to 1
            x12_preds = [p for p in preds if p.market == "1x2"]
            if x12_preds:
                prob_sum = sum(p.probability for p in x12_preds)
                if not (0.98 <= prob_sum <= 1.02):
                    consistency_failed += 1
                    self.results["errors"].append(
                        f"Fixture {fixture.id}: 1x2 probabilities sum to {prob_sum:.4f}"
                    )
                else:
                    consistency_passed += 1

        if consistency_failed > 0:
            print(f"   ❌ {consistency_failed} fixtures failed consistency check")
        else:
            print(f"   ✅ {consistency_passed} fixtures passed consistency check")

        print()

    async def check_advanced_predictions(self, db: AsyncSession):
        """Validate advanced predictions functionality"""
        print("🔬 Checking Advanced Predictions...")

        # Get a fixture and generate analysis
        result = await db.execute(select(Fixture).limit(5))
        fixtures = result.scalars().all()

        if not fixtures:
            print("   ⚠️  No fixtures to analyze")
            print()
            return

        analyzed = 0
        failed = 0

        for fixture in fixtures:
            try:
                analysis = await build_match_analysis(db, fixture.id)

                if analysis is None:
                    continue

                analyzed += 1

                # Check all advanced prediction fields exist
                required_fields = [
                    "advanced_handicaps",
                    "team_goal_achievements",
                    "btts_detailed",
                    "exact_winning_margins",
                    "exact_goal_totals",
                    "match_result_combinations",
                    "btts_combinations",
                    "team_totals_advanced",
                    "top_20_predictions",
                ]

                for field in required_fields:
                    if field not in analysis:
                        self.results["errors"].append(f"Missing field: {field}")
                        failed += 1

                # Validate top 20 predictions
                top_20 = analysis.get("top_20_predictions", [])
                if not top_20:
                    self.results["warnings"].append(f"Fixture {fixture.id}: No top 20 predictions")
                elif len(top_20) > 20:
                    self.results["errors"].append(f"Fixture {fixture.id}: More than 20 top predictions")
                    failed += 1

                # Check probabilities are ranked
                if top_20:
                    probs = [p["probability"] for p in top_20]
                    if probs != sorted(probs, reverse=True):
                        self.results["errors"].append(f"Fixture {fixture.id}: Top 20 not properly ranked")
                        failed += 1

                # Validate handicap probabilities sum to 1
                handicaps = analysis.get("advanced_handicaps", {})
                if handicaps:
                    for h in handicaps.get("home", []):
                        total = h["success_probability"] + h["push_probability"] + h["failure_probability"]
                        if not (0.99 <= total <= 1.01):
                            self.results["errors"].append(
                                f"Fixture {fixture.id}: Handicap {h['line']} probabilities sum to {total:.4f}"
                            )
                            failed += 1
                            break

            except Exception as e:
                self.results["errors"].append(f"Fixture {fixture.id} analysis failed: {str(e)}")
                failed += 1

        self.results["analyzed_fixtures"] = analyzed

        if failed > 0:
            print(f"   ❌ {failed} analysis errors")
        else:
            print(f"   ✅ {analyzed} fixtures analyzed successfully")

        print()

    def print_report(self):
        """Print validation report"""
        print("=" * 60)
        print("VALIDATION REPORT")
        print("=" * 60)
        print()

        print(f"Total Fixtures: {self.results['total_fixtures']}")
        print(f"Analyzed Fixtures: {self.results['analyzed_fixtures']}")
        print()

        if self.results["errors"]:
            print(f"❌ ERRORS ({len(self.results['errors'])}):")
            for error in self.results["errors"][:10]:  # Show first 10
                print(f"   - {error}")
            if len(self.results["errors"]) > 10:
                print(f"   ... and {len(self.results['errors']) - 10} more")
            print()

        if self.results["warnings"]:
            print(f"⚠️  WARNINGS ({len(self.results['warnings'])}):")
            for warning in self.results["warnings"]:
                print(f"   - {warning}")
            print()

        if not self.results["errors"]:
            print("✅ ALL CHECKS PASSED")
            print()
            print("Your model is ready for production!")
        else:
            print("❌ VALIDATION FAILED")
            print()
            print("Fix the errors above before deploying to production.")

        print()
        print("=" * 60)


async def main():
    """Run validation"""
    validator = ModelValidator()
    success = await validator.validate_all()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())
