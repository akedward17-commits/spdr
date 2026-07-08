"""
Comprehensive Test Runner for SPDR System
Runs all tests and generates a detailed report before deployment
"""
import subprocess
import sys
import asyncio
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from tests.validate_model import ModelValidator


class TestRunner:
    """Comprehensive test runner for SPDR system"""

    def __init__(self):
        self.results = {
            "unit_tests": None,
            "integration_tests": None,
            "model_validation": None,
            "overall_status": "PENDING"
        }

    def run_pytest_tests(self, test_path: str, name: str) -> dict:
        """Run pytest tests and capture results"""
        print(f"\n{'=' * 60}")
        print(f"Running {name}...")
        print(f"{'=' * 60}\n")

        try:
            result = subprocess.run(
                ["pytest", test_path, "-v", "--tb=short"],
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )

            print(result.stdout)
            if result.stderr:
                print(result.stderr)

            return {
                "status": "PASSED" if result.returncode == 0 else "FAILED",
                "return_code": result.returncode,
                "output": result.stdout
            }
        except subprocess.TimeoutExpired:
            print(f"❌ {name} timed out after 5 minutes")
            return {"status": "TIMEOUT", "return_code": -1, "output": ""}
        except FileNotFoundError:
            print(f"❌ pytest not found. Please install: pip install pytest pytest-asyncio")
            return {"status": "ERROR", "return_code": -1, "output": "pytest not installed"}
        except Exception as e:
            print(f"❌ Error running {name}: {str(e)}")
            return {"status": "ERROR", "return_code": -1, "output": str(e)}

    async def run_model_validation(self) -> dict:
        """Run model validation script"""
        print(f"\n{'=' * 60}")
        print("Running Model Validation...")
        print(f"{'=' * 60}\n")

        try:
            validator = ModelValidator()
            success = await validator.validate_all()

            return {
                "status": "PASSED" if success else "FAILED",
                "return_code": 0 if success else 1,
                "errors": validator.results["errors"],
                "warnings": validator.results["warnings"]
            }
        except Exception as e:
            print(f"❌ Model validation error: {str(e)}")
            return {
                "status": "ERROR",
                "return_code": -1,
                "errors": [str(e)],
                "warnings": []
            }

    async def run_all_tests(self):
        """Run all test suites"""
        print("=" * 60)
        print("SPDR COMPREHENSIVE TEST SUITE")
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)

        # Run unit tests
        self.results["unit_tests"] = self.run_pytest_tests(
            "tests/unit/",
            "Unit Tests (ML Functions)"
        )

        # Run integration tests
        self.results["integration_tests"] = self.run_pytest_tests(
            "tests/integration/",
            "Integration Tests (API Endpoints)"
        )

        # Run model validation
        self.results["model_validation"] = await self.run_model_validation()

        # Determine overall status
        all_passed = all(
            result.get("status") == "PASSED"
            for result in self.results.values()
            if result is not None
        )
        self.results["overall_status"] = "PASSED" if all_passed else "FAILED"

        # Print final report
        self.print_final_report()

        return self.results["overall_status"] == "PASSED"

    def print_final_report(self):
        """Print comprehensive final report"""
        print("\n" + "=" * 60)
        print("FINAL TEST REPORT")
        print("=" * 60)
        print()

        # Summary table
        print("Test Suite Results:")
        print("-" * 60)

        status_emoji = lambda s: "✅" if s == "PASSED" else "❌" if s == "FAILED" else "⚠️"

        for suite_name, result in self.results.items():
            if suite_name == "overall_status":
                continue
            if result:
                status = result.get("status", "UNKNOWN")
                print(f"{status_emoji(status)} {suite_name.replace('_', ' ').title()}: {status}")

        print("-" * 60)
        print()

        # Overall status
        overall = self.results["overall_status"]
        print(f"{'=' * 60}")
        if overall == "PASSED":
            print("✅ ALL TESTS PASSED")
            print()
            print("Your SPDR system is ready for deployment!")
        else:
            print("❌ TESTS FAILED")
            print()
            print("Please fix the errors above before deploying to production.")

        print(f"{'=' * 60}")
        print()

        # Warnings summary
        if self.results.get("model_validation"):
            warnings = self.results["model_validation"].get("warnings", [])
            if warnings:
                print("⚠️  WARNINGS:")
                for warning in warnings[:5]:
                    print(f"   - {warning}")
                if len(warnings) > 5:
                    print(f"   ... and {len(warnings) - 5} more warnings")
                print()

        print(f"Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()


async def main():
    """Main entry point"""
    runner = TestRunner()
    success = await runner.run_all_tests()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())
