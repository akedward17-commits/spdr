"""
Performance Testing Script for SPDR API
Tests response times and system load handling
"""
import asyncio
import time
import statistics
from typing import List, Dict
import httpx
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))


class PerformanceTester:
    """Performance testing for SPDR API endpoints"""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.results = {}

    async def test_endpoint(
        self,
        endpoint: str,
        name: str,
        iterations: int = 10,
        concurrent: int = 1
    ) -> Dict:
        """Test an endpoint's performance"""
        print(f"\nTesting: {name}")
        print(f"  URL: {self.base_url}{endpoint}")
        print(f"  Iterations: {iterations}, Concurrent: {concurrent}")

        response_times = []
        errors = 0

        async with httpx.AsyncClient(timeout=30.0) as client:
            for i in range(iterations):
                if concurrent > 1:
                    # Concurrent requests
                    tasks = []
                    for _ in range(concurrent):
                        tasks.append(self._make_request(client, endpoint))

                    start_time = time.time()
                    results = await asyncio.gather(*tasks, return_exceptions=True)
                    elapsed = time.time() - start_time

                    # Count errors
                    for result in results:
                        if isinstance(result, Exception):
                            errors += 1

                    response_times.append(elapsed)
                else:
                    # Single request
                    start_time = time.time()
                    try:
                        response = await client.get(f"{self.base_url}{endpoint}")
                        response.raise_for_status()
                        elapsed = time.time() - start_time
                        response_times.append(elapsed)
                    except Exception as e:
                        errors += 1
                        print(f"    Error on iteration {i + 1}: {str(e)}")

        # Calculate statistics
        if response_times:
            avg_time = statistics.mean(response_times)
            min_time = min(response_times)
            max_time = max(response_times)
            median_time = statistics.median(response_times)

            if len(response_times) > 1:
                stddev = statistics.stdev(response_times)
            else:
                stddev = 0

            result = {
                "endpoint": endpoint,
                "name": name,
                "iterations": iterations,
                "concurrent": concurrent,
                "avg_ms": round(avg_time * 1000, 2),
                "min_ms": round(min_time * 1000, 2),
                "max_ms": round(max_time * 1000, 2),
                "median_ms": round(median_time * 1000, 2),
                "stddev_ms": round(stddev * 1000, 2),
                "errors": errors,
                "success_rate": round((iterations - errors) / iterations * 100, 2),
            }

            # Print results
            print(f"  ✅ Avg: {result['avg_ms']}ms, "
                  f"Min: {result['min_ms']}ms, "
                  f"Max: {result['max_ms']}ms")
            if errors > 0:
                print(f"  ❌ Errors: {errors}/{iterations} ({result['success_rate']}% success)")

            return result
        else:
            return {
                "endpoint": endpoint,
                "name": name,
                "errors": errors,
                "status": "FAILED"
            }

    async def _make_request(self, client: httpx.AsyncClient, endpoint: str):
        """Make a single request"""
        response = await client.get(f"{self.base_url}{endpoint}")
        response.raise_for_status()
        return response

    async def run_all_tests(self):
        """Run all performance tests"""
        print("=" * 60)
        print("SPDR PERFORMANCE TESTS")
        print("=" * 60)
        print(f"Base URL: {self.base_url}")
        print()

        # Test health endpoint (basic)
        self.results["health"] = await self.test_endpoint(
            "/health",
            "Health Check",
            iterations=20,
            concurrent=1
        )

        # Test health detailed (database query)
        self.results["health_detailed"] = await self.test_endpoint(
            "/health/detailed",
            "Health Detailed (DB Query)",
            iterations=10,
            concurrent=1
        )

        # Test matchweek endpoint
        self.results["matchweek"] = await self.test_endpoint(
            "/api/fixtures/matchweek?days_ahead=7",
            "Matchweek List",
            iterations=10,
            concurrent=1
        )

        # Test fixture detail (need to get a fixture ID first)
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{self.base_url}/api/fixtures/matchweek?days_ahead=30")
                if response.status_code == 200 and len(response.json()) > 0:
                    fixture_id = response.json()[0]["id"]

                    # Test fixture detail
                    self.results["fixture_detail"] = await self.test_endpoint(
                        f"/api/fixtures/{fixture_id}",
                        "Fixture Detail",
                        iterations=10,
                        concurrent=1
                    )

                    # Test fixture analysis (most intensive)
                    self.results["fixture_analysis"] = await self.test_endpoint(
                        f"/api/fixtures/{fixture_id}/analysis",
                        "Fixture Analysis (Complex Calculation)",
                        iterations=5,
                        concurrent=1
                    )

                    # Test concurrent load on analysis
                    self.results["analysis_concurrent"] = await self.test_endpoint(
                        f"/api/fixtures/{fixture_id}/analysis",
                        "Fixture Analysis (5 Concurrent Requests)",
                        iterations=3,
                        concurrent=5
                    )
        except Exception as e:
            print(f"  ⚠️  Could not test fixture endpoints: {str(e)}")

        # Test top picks
        self.results["top_picks"] = await self.test_endpoint(
            "/api/predictions/top?min_ev=0.05",
            "Top Picks (EV Filter)",
            iterations=10,
            concurrent=1
        )

        # Test bankroll
        self.results["bankroll"] = await self.test_endpoint(
            "/api/bankroll/",
            "Bankroll Status",
            iterations=10,
            concurrent=1
        )

        # Test leagues
        self.results["leagues"] = await self.test_endpoint(
            "/api/leagues/",
            "Leagues List",
            iterations=10,
            concurrent=1
        )

        # Print summary
        self.print_summary()

    def print_summary(self):
        """Print performance summary"""
        print("\n" + "=" * 60)
        print("PERFORMANCE SUMMARY")
        print("=" * 60)
        print()

        # Sort by average time
        sorted_results = sorted(
            [(name, result) for name, result in self.results.items() if "avg_ms" in result],
            key=lambda x: x[1]["avg_ms"]
        )

        print("Endpoint Performance (sorted by avg response time):")
        print("-" * 60)
        print(f"{'Endpoint':<40} {'Avg (ms)':<12} {'Status':<8}")
        print("-" * 60)

        for name, result in sorted_results:
            avg_ms = result["avg_ms"]
            success_rate = result.get("success_rate", 100)

            # Color code by speed
            if avg_ms < 100:
                speed_indicator = "🟢"
            elif avg_ms < 500:
                speed_indicator = "🟡"
            else:
                speed_indicator = "🔴"

            status = "✅" if success_rate == 100 else "⚠️"

            print(f"{result['name']:<40} {avg_ms:<12} {speed_indicator} {status}")

        print("-" * 60)
        print()

        # Performance recommendations
        print("Performance Recommendations:")
        print("-" * 60)

        slow_endpoints = [
            result for result in self.results.values()
            if "avg_ms" in result and result["avg_ms"] > 1000
        ]

        if slow_endpoints:
            print("⚠️  Slow endpoints detected (>1000ms):")
            for result in slow_endpoints:
                print(f"   - {result['name']}: {result['avg_ms']}ms")
                print(f"     Consider: caching, query optimization, or async processing")
        else:
            print("✅ All endpoints responding within acceptable limits")

        print()

        # Check for errors
        error_endpoints = [
            result for result in self.results.values()
            if result.get("errors", 0) > 0
        ]

        if error_endpoints:
            print("❌ Endpoints with errors:")
            for result in error_endpoints:
                print(f"   - {result['name']}: {result['errors']} errors "
                      f"({result['success_rate']}% success rate)")
        else:
            print("✅ No errors detected in any endpoint")

        print()
        print("=" * 60)


async def main():
    """Run performance tests"""
    import argparse

    parser = argparse.ArgumentParser(description="SPDR Performance Tests")
    parser.add_argument(
        "--url",
        default="http://localhost:8000",
        help="Base URL of SPDR API (default: http://localhost:8000)"
    )
    args = parser.parse_args()

    tester = PerformanceTester(base_url=args.url)

    try:
        await tester.run_all_tests()
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Error running performance tests: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
