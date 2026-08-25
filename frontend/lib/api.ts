const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface Prediction {
  market: "1x2" | "btts" | "ou25";
  predicted_outcome: string;
  probability: number;
  market_implied_prob: number | null;
  ev: number;
  kelly_fraction: number;
  explanation?: string;
}

export interface Fixture {
  id: number;
  league: string;
  league_code: string;
  home_team: string;
  away_team: string;
  match_date: string;
  status: string;
  home_score: number | null;
  away_score: number | null;
  odds: Record<string, Record<string, number>>;
  predictions: Record<string, Prediction>;
}

export interface TopPick {
  id: number;
  fixture_id: number;
  fixture: string;
  league: string;
  match_date: string;
  market: string;
  predicted_outcome: string;
  probability: number;
  ev: number;
  kelly_fraction: number;
  explanation?: string;
}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`API error ${res.status}: ${path}`);
  return res.json();
}

export interface OutcomeProbabilities {
  home_win: number;
  draw: number;
  away_win: number;
  source: string;
}

export interface ExpectedGoalsSummary {
  home_goals: number;
  away_goals: number;
  total_goals: number;
  btts_yes: number;
  btts_no: number;
}

export interface CorrectScore {
  score: string;
  probability: number;
}

export interface GoalsMarket {
  line: number;
  over: number;
  under: number;
  source?: string;
}

export interface FormStats {
  win_rate: number;
  goals_for_avg: number;
  goals_against_avg: number;
  xg_for_avg: number;
  xg_against_avg: number;
}

export interface MatchContext {
  home_form: FormStats;
  away_form: FormStats;
}

export interface ConfidenceRating {
  market: string;
  value: number;
  tier: string;
}

export interface RecommendedValuePick {
  market: string;
  pick: string;
  probability: number;
  kelly_fraction: number;
  ev: number;
}

export interface AnalysisSummary {
  predicted_winner: string;
  win_probability: number;
  expected_goals: string;
  most_likely_score: string;
}

export interface HandicapLine {
  line: string;
  confidence: string;
  success_probability: number;
  push_probability: number;
  failure_probability: number;
}

export interface HandicapSides {
  home: HandicapLine[];
  away: HandicapLine[];
}

export interface GoalAchievement {
  threshold: string;
  confidence: string;
  probability: number;
}

export interface TeamGoalAchievementSides {
  home: GoalAchievement[];
  away: GoalAchievement[];
}

export interface BttsOutcome {
  outcome: string;
  confidence: string;
  probability: number;
}

export interface ExactGoalTotal {
  goals: number | string;
  probability: number;
}

export interface TopPrediction {
  category: string;
  confidence: string;
  prediction: string;
  probability: number;
}

export interface MatchCombination {
  outcome: string;
  confidence: string;
  probability: number;
}

export interface WinningMargin {
  margin: string;
  confidence: string;
  probability: number;
}

export interface TeamTotalLine {
  line: number;
  over: number;
  under: number;
}

export interface MatchAnalysis {
  fixture: {
    id: number;
    competition: string;
    stage: string | null;
    is_international: boolean;
    match_date: string;
    home_team: string;
    away_team: string;
    venue: string | null;
  };
  outcome_probabilities: OutcomeProbabilities;
  expected_goals: ExpectedGoalsSummary;
  correct_scores: CorrectScore[];
  winning_margins: unknown;
  goals_markets: GoalsMarket[];
  btts: unknown;
  handicaps: unknown;
  team_goals: unknown;
  first_half: unknown;
  second_half: unknown;
  context: MatchContext;
  confidence_ratings: ConfidenceRating[];
  recommended_value: RecommendedValuePick[];
  summary: AnalysisSummary;
  data_gaps: string[];
  top_20_predictions?: TopPrediction[];
  advanced_handicaps?: HandicapSides;
  team_goal_achievements?: TeamGoalAchievementSides;
  exact_goal_totals?: ExactGoalTotal[];
  btts_detailed?: BttsOutcome[];
  match_result_combinations?: MatchCombination[];
  btts_combinations?: MatchCombination[];
  exact_winning_margins?: { home: WinningMargin[]; away: WinningMargin[] };
  team_totals_advanced?: { home: TeamTotalLine[]; away: TeamTotalLine[] };
}

export const api = {
  matchweek: (daysAhead = 7) => get<Fixture[]>(`/api/fixtures/matchweek?days_ahead=${daysAhead}`),
  fixture: (id: number) => get<Fixture>(`/api/fixtures/${id}`),
  fixtureAnalysis: (id: number) => get<MatchAnalysis>(`/api/fixtures/${id}/analysis`),
  topPicks: (minEv = 0.05) => get<TopPick[]>(`/api/predictions/top?min_ev=${minEv}`),
};
