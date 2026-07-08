# SPDR Testing Guide

Comprehensive testing documentation for the SPDR system. This guide covers all testing methodologies to ensure your model works perfectly before hosting.

## Table of Contents

1. [Testing Philosophy](#testing-philosophy)
2. [Test Setup](#test-setup)
3. [Unit Tests](#unit-tests)
4. [Integration Tests](#integration-tests)
5. [Model Validation](#model-validation)
6. [Performance Tests](#performance-tests)
7. [Manual Testing](#manual-testing)
8. [Continuous Testing](#continuous-testing)
9. [Troubleshooting](#troubleshooting)

---

## Testing Philosophy

The SPDR testing strategy follows a multi-layered approach:

```
┌─────────────────────────────────────────┐
│     Manual Testing (User Flow)          │
├─────────────────────────────────────────┤
│     Performance Tests (Load/Speed)      │
├─────────────────────────────────────────┤
│     Integration Tests (API Endpoints)   │
├─────────────────────────────────────────┤
│     Model Validation (ML Consistency)   │
├─────────────────────────────────────────┤
│     Unit Tests (Individual Functions)   │
└─────────────────────────────────────────┘
```

Each layer tests different aspects of the system, providing comprehensive coverage.

---

## Test Setup

### 1. Install Testing Dependencies

```bash
cd backend
pip install -r requirements.txt
```

This installs:
- `pytest` - Test framework
- `pytest-asyncio` - Async test support
- `pytest-cov` - Code coverage reporting

### 2. Ensure Database is Seeded

```bash
# If database doesn't exist or is empty
python -m app.db.seed
```

### 3. Verify Backend is Running (for integration tests)

```bash
uvicorn main:app --reload
```

The backend should be accessible at `http://localhost:8000`

---

## Unit Tests

Unit tests verify individual ML prediction functions work correctly and maintain mathematical consistency.

### Location
`backend/tests/unit/test_analysis.py`

### What They Test

- **Score Matrix Generation**: Poisson distribution calculations
- **Confidence Classification**: 6-tier confidence system
- **Advanced Handicaps**: Handicap probability calculations
- **Team Goal Achievements**: Goal threshold probabilities
- **BTTS Detailed**: Both Teams To Score combinations
- **Exact Winning Margins**: Margin probability distributions
- **Exact Goal Totals**: Total goals distribution
- **Mathematical Consistency**: Probabilities sum to 1.0

### Run Unit Tests

```bash
# Run all unit tests
pytest tests/unit/ -v

# Run with coverage report
pytest tests/unit/ -v --cov=app.ml.analysis --cov-report=html

# Run specific test class
pytest tests/unit/test_analysis.py::TestScoreMatrix -v

# Run specific test
pytest tests/unit/test_analysis.py::TestScoreMatrix::test_matrix_sum -v
```

### Expected Output

```
tests/unit/test_analysis.py::TestConfidenceLevel::test_elite_confidence PASSED
tests/unit/test_analysis.py::TestScoreMatrix::test_matrix_sum PASSED
tests/unit/test_analysis.py::TestAdvancedHandicaps::test_handicap_probabilities_sum PASSED
...
======================== 25 passed in 2.34s ========================
```

### What Success Looks Like

✅ All tests pass
✅ Mathematical consistency verified
✅ Edge cases handled correctly
✅ No assertion errors

### Common Issues

**Issue**: Import errors for `app.ml.analysis`
**Solution**: Ensure you're in the `backend/` directory and the module path is correct

**Issue**: Tests fail on probability sums
**Solution**: Check that Poisson calculations haven't been modified incorrectly

---

## Integration Tests

Integration tests verify API endpoints work end-to-end with real database queries.

### Location
`backend/tests/integration/test_api.py`

### What They Test

- **Health Endpoint**: `/health` returns OK
- **Fixtures API**: Matchweek listings, fixture details, analysis
- **Predictions API**: Top picks with EV filtering
- **Bankroll API**: Bankroll management, bet history
- **Leagues API**: Available leagues
- **Response Formats**: Data structure validation
- **Error Handling**: 404s, validation errors
- **Advanced Predictions**: All advanced prediction fields present

### Run Integration Tests

**Important**: Backend must be running first!

```bash
# Terminal 1: Start backend
uvicorn main:app --reload

# Terminal 2: Run integration tests
pytest tests/integration/ -v

# Run specific test class
pytest tests/integration/test_api.py::TestFixturesAPI -v

# Run with detailed output
pytest tests/integration/ -v -s
```

### Expected Output

```
tests/integration/test_api.py::TestHealthEndpoint::test_health_check PASSED
tests/integration/test_api.py::TestFixturesAPI::test_matchweek_endpoint PASSED
tests/integration/test_api.py::TestFixturesAPI::test_fixture_analysis PASSED
...
======================== 15 passed in 8.21s ========================
```

### What Success Looks Like

✅ All endpoints return 200 status codes
✅ Response data structures are valid
✅ Advanced predictions present in analysis
✅ Error handling works correctly
✅ No database errors

### Common Issues

**Issue**: Connection refused errors
**Solution**: Ensure backend is running at `http://localhost:8000`

**Issue**: 404 errors on fixture endpoints
**Solution**: Database may be empty - run seed script

**Issue**: Tests timeout
**Solution**: Increase timeout or check for slow database queries

---

## Model Validation

Model validation performs comprehensive checks on the entire prediction system.

### Location
`backend/tests/validate_model.py`

### What It Tests

- **Database Integrity**: Fixtures, teams, leagues exist
- **Prediction Quality**: Probabilities in valid ranges (0-1)
- **Mathematical Consistency**: 1x2 markets sum to 1.0
- **Advanced Predictions**: All fields present and valid
- **Top 20 Rankings**: Properly sorted by probability
- **Handicap Calculations**: Success + Push + Failure = 1.0

### Run Model Validation

```bash
# Run validation script
python tests/validate_model.py
```

### Expected Output

```
============================================================
SPDR MODEL VALIDATION
============================================================

📊 Checking Database Integrity...
   ✅ Found 380 fixtures
   ✅ 156 upcoming fixtures
   ✅ 40 unique teams
   ✅ 5 unique leagues

🎯 Validating Predictions...
   ✅ Found 4560 predictions (sample)
   ✅ All probabilities in valid range [0, 1]
   ✅ EV values in reasonable range

🧮 Checking Mathematical Consistency...
   ✅ 10 fixtures passed consistency check

🔬 Checking Advanced Predictions...
   ✅ 5 fixtures analyzed successfully

============================================================
VALIDATION REPORT
============================================================

Total Fixtures: 380
Analyzed Fixtures: 5

✅ ALL CHECKS PASSED

Your model is ready for production!

============================================================
```

### What Success Looks Like

✅ No errors reported
✅ Database has sufficient data
✅ All probability checks pass
✅ Advanced predictions generate correctly
✅ Exit code 0

### Common Issues

**Issue**: "No fixtures in database"
**Solution**: Run `python -m app.db.seed`

**Issue**: "No predictions found"
**Solution**: Predictions may not be generated - check model is trained

**Issue**: "Probabilities sum to X.XX" (not ~1.0)
**Solution**: Bug in probability calculation - review `analysis.py`

---

## Performance Tests

Performance tests measure response times and system load handling.

### Location
`backend/tests/performance/test_performance.py`

### What They Test

- **Response Times**: Average, min, max, median for each endpoint
- **Concurrent Load**: Multiple simultaneous requests
- **Heavy Calculations**: Fixture analysis performance
- **Database Queries**: Query efficiency
- **Overall System Health**: Success rates and error detection

### Run Performance Tests

**Important**: Backend must be running!

```bash
# Terminal 1: Start backend
uvicorn main:app --reload

# Terminal 2: Run performance tests
python tests/performance/test_performance.py

# Test against production URL
python tests/performance/test_performance.py --url https://yourdomain.com
```

### Expected Output

```
============================================================
SPDR PERFORMANCE TESTS
============================================================
Base URL: http://localhost:8000

Testing: Health Check
  URL: http://localhost:8000/health
  Iterations: 20, Concurrent: 1
  ✅ Avg: 12.45ms, Min: 8.32ms, Max: 24.56ms

Testing: Fixture Analysis (Complex Calculation)
  URL: http://localhost:8000/api/fixtures/123/analysis
  Iterations: 5, Concurrent: 1
  ✅ Avg: 456.78ms, Min: 423.12ms, Max: 512.34ms

...

============================================================
PERFORMANCE SUMMARY
============================================================

Endpoint Performance (sorted by avg response time):
------------------------------------------------------------
Endpoint                                 Avg (ms)     Status
------------------------------------------------------------
Health Check                             12.45        🟢 ✅
Leagues List                             45.67        🟢 ✅
Bankroll Status                          52.34        🟢 ✅
Matchweek List                           123.45       🟡 ✅
Fixture Detail                           234.56       🟡 ✅
Top Picks (EV Filter)                    345.67       🟡 ✅
Fixture Analysis (Complex Calculation)   456.78       🟡 ✅
------------------------------------------------------------

Performance Recommendations:
------------------------------------------------------------
✅ All endpoints responding within acceptable limits

✅ No errors detected in any endpoint

============================================================
```

### Performance Targets

- 🟢 **Excellent**: <100ms average
- 🟡 **Good**: 100-500ms average
- 🔴 **Needs Optimization**: >500ms average

### What Success Looks Like

✅ All endpoints < 1000ms average
✅ No timeouts or errors
✅ Consistent performance across iterations
✅ Concurrent requests handled well

### Common Issues

**Issue**: Slow fixture analysis (>2s)
**Solution**: Consider caching, database indexing, or query optimization

**Issue**: High variance (large stddev)
**Solution**: System resource contention - check CPU/memory usage

**Issue**: Timeouts on concurrent tests
**Solution**: Increase timeout or reduce concurrency level

---

## Manual Testing

Manual testing ensures the user experience is smooth and complete.

### Frontend Testing Checklist

#### Home Page (Match Week)
- [ ] Page loads without errors
- [ ] Fixtures display in day groups
- [ ] League filter works
- [ ] Days ahead slider updates results
- [ ] EV badges show correct colors
- [ ] Click on match navigates to detail page

#### Fixture Detail Page
- [ ] Header shows teams and match info
- [ ] Quick summary cards display
- [ ] Outcome probabilities shown
- [ ] Expected goals calculated
- [ ] Correct scores grid (top 8)
- [ ] Goals markets table
- [ ] Team form comparison
- [ ] **Advanced Predictions Section**
  - [ ] Top 20 predictions ranked correctly
  - [ ] Confidence badges color-coded
  - [ ] Advanced handicaps display
  - [ ] Team goal achievements shown
  - [ ] BTTS detailed combinations
  - [ ] Exact goal totals ranked
  - [ ] All sections render without errors

#### Top Picks Page
- [ ] Top EV picks display
- [ ] EV filter buttons work
- [ ] Ranked cards show #1, #2, #3 badges
- [ ] Prediction details grid complete
- [ ] Click on fixture navigates correctly

#### Bankroll Management Page
- [ ] Current bankroll displays
- [ ] 5-stat dashboard shows all metrics
- [ ] Bankroll update form works
- [ ] Bet history table displays
- [ ] Win rate calculates correctly
- [ ] P&L color-coded (green/red)

### Backend API Testing

Use curl or Postman to test API endpoints:

```bash
# Health check
curl http://localhost:8000/health

# Detailed health
curl http://localhost:8000/health/detailed

# Matchweek fixtures
curl "http://localhost:8000/api/fixtures/matchweek?days_ahead=7"

# Fixture detail
curl http://localhost:8000/api/fixtures/1

# Fixture analysis
curl http://localhost:8000/api/fixtures/1/analysis

# Top picks
curl "http://localhost:8000/api/predictions/top?min_ev=0.05"

# Leagues
curl http://localhost:8000/api/leagues/
```

### What to Look For

✅ No console errors in browser
✅ All data loads correctly
✅ Navigation is smooth
✅ Design system applied consistently
✅ Mobile responsive (test on phone)
✅ No broken images or missing data

---

## Continuous Testing

### Run All Tests with One Command

```bash
# Comprehensive test runner
cd backend
python run_tests.py
```

This runs:
1. Unit tests
2. Integration tests (if backend running)
3. Model validation

And generates a comprehensive report.

### Pre-Commit Testing

Before committing code, always run:

```bash
# Quick test
pytest tests/unit/ -v

# Full test
python run_tests.py
```

### Pre-Deployment Testing

Before deploying to production, run:

```bash
# 1. All tests
python run_tests.py

# 2. Performance tests
python tests/performance/test_performance.py

# 3. Manual smoke test
# - Check all pages in browser
# - Verify data displays correctly
```

---

## Troubleshooting

### Tests Won't Run

**Problem**: `pytest` command not found
**Solution**:
```bash
pip install pytest pytest-asyncio
```

**Problem**: Module import errors
**Solution**: Ensure you're in the `backend/` directory

### Tests Fail Unexpectedly

**Problem**: Database errors
**Solution**:
```bash
# Reset database
rm spdr.db
python -m app.db.seed
```

**Problem**: Mathematical consistency failures
**Solution**: Check recent changes to `app/ml/analysis.py`

### Performance Issues

**Problem**: Tests timeout
**Solution**: Increase timeout in test configuration or check system resources

**Problem**: Slow queries
**Solution**: Add database indexes, review query efficiency

---

## Test Coverage Goals

Target coverage percentages:

- **Unit Tests**: 80%+ coverage of ML functions
- **Integration Tests**: 100% of API endpoints
- **Model Validation**: All prediction fields validated
- **Performance Tests**: All user-facing endpoints tested

### Check Coverage

```bash
pytest tests/unit/ --cov=app.ml --cov-report=html
# Open htmlcov/index.html in browser
```

---

## Summary: Pre-Deployment Test Checklist

Before deploying, ensure:

- [ ] ✅ All unit tests pass
- [ ] ✅ All integration tests pass
- [ ] ✅ Model validation passes with no errors
- [ ] ✅ Performance tests show acceptable response times
- [ ] ✅ Manual testing checklist complete
- [ ] ✅ No console errors in browser
- [ ] ✅ All advanced predictions display correctly

**If all checks pass, your SPDR system is ready for production deployment!** 🚀

Refer to `DEPLOYMENT_CHECKLIST.md` for deployment steps.

---

## Additional Resources

- **FastAPI Testing Docs**: https://fastapi.tiangolo.com/tutorial/testing/
- **Pytest Documentation**: https://docs.pytest.org/
- **SQLAlchemy Testing**: https://docs.sqlalchemy.org/en/20/orm/session_transaction.html

For questions or issues, refer to the main `README.md` or `QUICK_START.md`.
