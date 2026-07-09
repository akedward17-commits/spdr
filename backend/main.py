from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
from sqlalchemy import select, func

from app.db.database import init_db, get_db_session
from app.db.models import Fixture, Prediction
from app.api.routes import fixtures, predictions, bankroll, leagues
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="SPDR Parlay System", version="0.1.0", lifespan=lifespan)

# CORS origins are read from the ALLOWED_ORIGINS environment variable.
# In Railway, set ALLOWED_ORIGINS to your frontend domain, e.g.:
#   https://spdr-frontend.up.railway.app
# Multiple origins can be comma-separated.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(leagues.router, prefix="/api/leagues", tags=["leagues"])
app.include_router(fixtures.router, prefix="/api/fixtures", tags=["fixtures"])
app.include_router(predictions.router, prefix="/api/predictions", tags=["predictions"])
app.include_router(bankroll.router, prefix="/api/bankroll", tags=["bankroll"])


@app.get("/health")
async def health():
    """Basic health check - returns OK if server is running"""
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


@app.get("/health/detailed")
async def health_detailed():
    """Detailed health check with database connectivity and system status"""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "0.1.0",
        "checks": {}
    }

    # Check database connectivity
    try:
        async for db in get_db_session():
            # Test database query
            result = await db.execute(select(func.count(Fixture.id)))
            fixture_count = result.scalar()

            health_status["checks"]["database"] = {
                "status": "healthy",
                "fixtures_count": fixture_count,
                "message": "Database accessible"
            }

            # Check for predictions
            pred_result = await db.execute(select(func.count(Prediction.id)))
            prediction_count = pred_result.scalar()

            health_status["checks"]["predictions"] = {
                "status": "healthy" if prediction_count > 0 else "warning",
                "count": prediction_count,
                "message": "Predictions available" if prediction_count > 0 else "No predictions found"
            }

            # Check for upcoming fixtures
            now = datetime.utcnow()
            upcoming_result = await db.execute(
                select(func.count(Fixture.id)).where(Fixture.match_date > now)
            )
            upcoming_count = upcoming_result.scalar()

            health_status["checks"]["upcoming_fixtures"] = {
                "status": "healthy" if upcoming_count > 0 else "warning",
                "count": upcoming_count,
                "message": f"{upcoming_count} upcoming fixtures"
            }

            break  # Only need one session
    except Exception as e:
        health_status["status"] = "unhealthy"
        health_status["checks"]["database"] = {
            "status": "unhealthy",
            "message": f"Database error: {str(e)}"
        }

    # Set overall status
    unhealthy_checks = [
        check for check in health_status["checks"].values()
        if check["status"] == "unhealthy"
    ]
    if unhealthy_checks:
        health_status["status"] = "unhealthy"
        raise HTTPException(status_code=503, detail=health_status)

    return health_status


@app.get("/health/ready")
async def health_ready():
    """Readiness check - returns OK if system is ready to serve traffic"""
    try:
        async for db in get_db_session():
            # Check database has data
            result = await db.execute(select(func.count(Fixture.id)))
            fixture_count = result.scalar()

            if fixture_count == 0:
                raise HTTPException(
                    status_code=503,
                    detail={"status": "not_ready", "message": "No fixtures in database"}
                )

            # Check predictions exist
            pred_result = await db.execute(select(func.count(Prediction.id)))
            prediction_count = pred_result.scalar()

            if prediction_count == 0:
                raise HTTPException(
                    status_code=503,
                    detail={"status": "not_ready", "message": "No predictions available"}
                )

            break

        return {
            "status": "ready",
            "timestamp": datetime.utcnow().isoformat(),
            "message": "System ready to serve traffic"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail={"status": "not_ready", "message": str(e)}
        )
