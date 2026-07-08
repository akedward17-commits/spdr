"""
One-shot migration: add columns introduced with xG + WC support.
Safe to run against a live DB — SQLite ALTER TABLE just adds the column.
Each statement is wrapped in its own try/except so it skips columns that
already exist (SQLite raises OperationalError for duplicate column adds).

Usage:
  cd backend
  python -m scripts.migrate_schema
"""
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.database import engine


MIGRATIONS = [
    # leagues
    "ALTER TABLE leagues ADD COLUMN is_international INTEGER DEFAULT 0",
    # teams
    "ALTER TABLE teams ADD COLUMN is_national INTEGER DEFAULT 0",
    "ALTER TABLE teams ADD COLUMN fifa_ranking INTEGER",
    # fixtures
    "ALTER TABLE fixtures ADD COLUMN stage VARCHAR",
    # team_stats
    "ALTER TABLE team_stats ADD COLUMN xg_for REAL",
    "ALTER TABLE team_stats ADD COLUMN xg_against REAL",
    "ALTER TABLE team_stats ADD COLUMN xg_approx INTEGER DEFAULT 1",
]


async def run():
    async with engine.begin() as conn:
        for sql in MIGRATIONS:
            col = sql.split("ADD COLUMN")[1].strip().split()[0]
            table = sql.split("ALTER TABLE")[1].strip().split()[0]
            try:
                await conn.exec_driver_sql(sql)
                print(f"  Added   {table}.{col}")
            except Exception as e:
                msg = str(e)
                if "duplicate column" in msg.lower():
                    print(f"  Skipped {table}.{col} (already exists)")
                else:
                    print(f"  ERROR   {table}.{col}: {e}")
    print("Migration complete.")


if __name__ == "__main__":
    asyncio.run(run())
