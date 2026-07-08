from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class League(Base):
    __tablename__ = "leagues"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    code = Column(String, unique=True, nullable=False)
    country = Column(String)
    source = Column(String)
    external_id = Column(String)
    is_international = Column(Boolean, default=False)   # True for WC, EURO, etc.

    teams = relationship("Team", back_populates="league")
    fixtures = relationship("Fixture", back_populates="league")


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    short_name = Column(String)
    league_id = Column(Integer, ForeignKey("leagues.id"))
    external_id = Column(String)
    is_national = Column(Boolean, default=False)        # True for WC / international squads
    fifa_ranking = Column(Integer)                       # Current FIFA ranking (lower = better)

    league = relationship("League", back_populates="teams")
    home_fixtures = relationship("Fixture", foreign_keys="Fixture.home_team_id", back_populates="home_team")
    away_fixtures = relationship("Fixture", foreign_keys="Fixture.away_team_id", back_populates="away_team")
    stats = relationship("TeamStats", back_populates="team")


class Fixture(Base):
    __tablename__ = "fixtures"

    id = Column(Integer, primary_key=True)
    external_id = Column(String, unique=True)
    league_id = Column(Integer, ForeignKey("leagues.id"))
    home_team_id = Column(Integer, ForeignKey("teams.id"))
    away_team_id = Column(Integer, ForeignKey("teams.id"))
    match_date = Column(DateTime, nullable=False)
    season = Column(String)
    matchday = Column(Integer)
    stage = Column(String)                               # GROUP_STAGE | ROUND_OF_16 | QF | SF | FINAL
    status = Column(String, default="SCHEDULED")
    home_score = Column(Integer)
    away_score = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    league = relationship("League", back_populates="fixtures")
    home_team = relationship("Team", foreign_keys=[home_team_id], back_populates="home_fixtures")
    away_team = relationship("Team", foreign_keys=[away_team_id], back_populates="away_fixtures")
    odds = relationship("Odds", back_populates="fixture")
    stats = relationship("TeamStats", back_populates="fixture")
    predictions = relationship("Prediction", back_populates="fixture")


class Odds(Base):
    __tablename__ = "odds"

    id = Column(Integer, primary_key=True)
    fixture_id = Column(Integer, ForeignKey("fixtures.id"))
    bookmaker = Column(String)
    market = Column(String)
    home_odds = Column(Float)
    draw_odds = Column(Float)
    away_odds = Column(Float)
    yes_odds = Column(Float)
    no_odds = Column(Float)
    over_odds = Column(Float)
    under_odds = Column(Float)
    fetched_at = Column(DateTime, default=datetime.utcnow)

    fixture = relationship("Fixture", back_populates="odds")
    __table_args__ = (UniqueConstraint("fixture_id", "bookmaker", "market", name="uq_odds_fixture_book_market"),)


class TeamStats(Base):
    __tablename__ = "team_stats"

    id = Column(Integer, primary_key=True)
    fixture_id = Column(Integer, ForeignKey("fixtures.id"))
    team_id = Column(Integer, ForeignKey("teams.id"))
    is_home = Column(Boolean)
    goals_scored = Column(Integer)
    goals_conceded = Column(Integer)
    shots = Column(Integer)
    shots_on_target = Column(Integer)
    possession = Column(Float)
    corners = Column(Integer)
    yellow_cards = Column(Integer)
    red_cards = Column(Integer)
    # xG — real when available from data source, approximated otherwise
    xg_for = Column(Float)
    xg_against = Column(Float)
    xg_approx = Column(Boolean, default=True)            # False = real xG from StatsBomb/Opta

    fixture = relationship("Fixture", back_populates="stats")
    team = relationship("Team", back_populates="stats")
    __table_args__ = (UniqueConstraint("fixture_id", "team_id", name="uq_stats_fixture_team"),)


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True)
    fixture_id = Column(Integer, ForeignKey("fixtures.id"))
    model_version = Column(String)
    market = Column(String)
    predicted_outcome = Column(String)
    probability = Column(Float)
    market_implied_prob = Column(Float)
    ev = Column(Float)
    kelly_fraction = Column(Float)
    explanation = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    fixture = relationship("Fixture", back_populates="predictions")
    bet = relationship("Bet", back_populates="prediction", uselist=False)


class Bet(Base):
    __tablename__ = "bets"

    id = Column(Integer, primary_key=True)
    prediction_id = Column(Integer, ForeignKey("predictions.id"))
    stake = Column(Float, nullable=False)
    odds_taken = Column(Float, nullable=False)
    outcome = Column(String)
    profit_loss = Column(Float)
    placed_at = Column(DateTime, default=datetime.utcnow)
    settled_at = Column(DateTime)
    notes = Column(Text)

    prediction = relationship("Prediction", back_populates="bet")


class Bankroll(Base):
    __tablename__ = "bankroll"

    id = Column(Integer, primary_key=True)
    amount = Column(Float, nullable=False)
    note = Column(String)
    updated_at = Column(DateTime, default=datetime.utcnow)
