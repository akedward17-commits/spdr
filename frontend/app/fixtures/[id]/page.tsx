"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api, MatchAnalysis } from "@/lib/api";
import Card from "@/components/ui/Card";
import Badge from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import {
  HandicapSection,
  TeamGoalAchievements,
  BTTSDetailed,
  ExactGoalTotals,
  Top20Predictions,
  MatchCombinations,
} from "@/components/AdvancedPredictions";

export default function FixtureDetailPage() {
  const params = useParams();
  const id = parseInt(params.id as string);
  const [analysis, setAnalysis] = useState<MatchAnalysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (isNaN(id)) return;
    setLoading(true);
    api
      .fixtureAnalysis(id)
      .then(setAnalysis)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-20 gap-4">
        <div className="w-12 h-12 rounded-full border-4 border-gray-200 border-t-[#FF6B6B] animate-spin" />
        <p className="text-gray-600 font-medium">Loading match analysis...</p>
      </div>
    );
  }

  if (error || !analysis) {
    return (
      <div className="rounded-[15px] bg-red-50 border-2 border-red-200 p-6 text-red-700">
        <p className="font-semibold mb-2">Error loading analysis</p>
        <p className="text-sm">{error || "Match not found"}</p>
      </div>
    );
  }

  const { fixture, outcome_probabilities, expected_goals, correct_scores, winning_margins,
          goals_markets, btts, handicaps, team_goals, first_half, second_half,
          context, confidence_ratings, recommended_value, summary, data_gaps } = analysis;

  return (
    <div className="space-y-8">
      {/* Back button */}
      <a href="/" className="inline-block">
        <Button variant="ghost" size="sm">
          ← Back to Match Week
        </Button>
      </a>

      {/* Match Header */}
      <Card padding="lg" className="relative overflow-hidden">
        <div className="absolute top-0 left-0 right-0 h-2 bg-gradient-to-r from-[#FF6B6B] via-[#4ECDC4] to-[#45B7D1]" />

        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <Badge variant="info">{fixture.competition}</Badge>
            <span className="text-sm text-gray-500">
              {new Date(fixture.match_date).toLocaleString("en-GB", {
                weekday: "long",
                day: "numeric",
                month: "long",
                hour: "2-digit",
                minute: "2-digit",
              })}
            </span>
          </div>

          <div className="flex items-center justify-center gap-8 py-6">
            <div className="flex-1 text-right">
              <h1 className="text-3xl font-bold text-[#2C3E50]">{fixture.home_team}</h1>
            </div>
            <div className="px-6 py-3 bg-gray-100 rounded-full">
              <span className="text-2xl font-bold text-gray-600">VS</span>
            </div>
            <div className="flex-1 text-left">
              <h1 className="text-3xl font-bold text-[#2C3E50]">{fixture.away_team}</h1>
            </div>
          </div>

          {/* Summary */}
          <div className="bg-gradient-to-r from-[#FF6B6B]/10 via-[#4ECDC4]/10 to-[#45B7D1]/10 rounded-[12px] p-6">
            <h3 className="text-sm font-bold uppercase tracking-wider text-gray-600 mb-3">
              Quick Summary
            </h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <p className="text-xs text-gray-500 mb-1">Prediction</p>
                <p className="text-lg font-bold text-[#2C3E50]">{summary.predicted_winner}</p>
              </div>
              <div>
                <p className="text-xs text-gray-500 mb-1">Win Probability</p>
                <p className="text-lg font-bold text-[#FF6B6B]">
                  {(summary.win_probability * 100).toFixed(1)}%
                </p>
              </div>
              <div>
                <p className="text-xs text-gray-500 mb-1">Expected Score</p>
                <p className="text-lg font-bold text-[#4ECDC4]">{summary.expected_goals}</p>
              </div>
              <div>
                <p className="text-xs text-gray-500 mb-1">Most Likely</p>
                <p className="text-lg font-bold text-[#45B7D1]">{summary.most_likely_score}</p>
              </div>
            </div>
          </div>
        </div>
      </Card>

      {/* Recommended Value Picks */}
      {recommended_value && recommended_value.length > 0 && (
        <Card padding="lg">
          <h2 className="text-2xl font-bold text-[#2C3E50] mb-4">
            🎯 Recommended Value Bets
          </h2>
          <div className="space-y-3">
            {recommended_value.map((pick: any, idx: number) => (
              <div
                key={idx}
                className="flex items-center justify-between p-4 bg-emerald-50 border border-emerald-200 rounded-[12px]"
              >
                <div>
                  <p className="font-semibold text-gray-800">{pick.market.toUpperCase()} - {pick.pick}</p>
                  <p className="text-sm text-gray-600">
                    Model: {(pick.probability * 100).toFixed(1)}% | Kelly: {(pick.kelly_fraction * 100).toFixed(1)}%
                  </p>
                </div>
                <Badge variant="success" gradient>
                  +{(pick.ev * 100).toFixed(1)}% EV
                </Badge>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Outcome Probabilities */}
      <Card padding="lg">
        <h2 className="text-2xl font-bold text-[#2C3E50] mb-4">Match Outcome</h2>
        <div className="grid grid-cols-3 gap-4 mb-4">
          <div className="text-center p-4 bg-gray-50 rounded-[12px]">
            <p className="text-sm text-gray-600 mb-2">Home Win</p>
            <p className="text-3xl font-bold text-[#FF6B6B]">
              {(outcome_probabilities.home_win * 100).toFixed(1)}%
            </p>
          </div>
          <div className="text-center p-4 bg-gray-50 rounded-[12px]">
            <p className="text-sm text-gray-600 mb-2">Draw</p>
            <p className="text-3xl font-bold text-gray-700">
              {(outcome_probabilities.draw * 100).toFixed(1)}%
            </p>
          </div>
          <div className="text-center p-4 bg-gray-50 rounded-[12px]">
            <p className="text-sm text-gray-600 mb-2">Away Win</p>
            <p className="text-3xl font-bold text-[#4ECDC4]">
              {(outcome_probabilities.away_win * 100).toFixed(1)}%
            </p>
          </div>
        </div>
        <Badge variant="neutral">Source: {outcome_probabilities.source}</Badge>
      </Card>

      {/* Expected Goals & BTTS */}
      <div className="grid md:grid-cols-2 gap-6">
        <Card padding="lg">
          <h2 className="text-xl font-bold text-[#2C3E50] mb-4">Expected Goals</h2>
          <div className="space-y-4">
            <div className="flex justify-between items-center">
              <span className="text-gray-700">Home</span>
              <span className="text-2xl font-bold text-[#FF6B6B]">{expected_goals.home_goals}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-gray-700">Away</span>
              <span className="text-2xl font-bold text-[#4ECDC4]">{expected_goals.away_goals}</span>
            </div>
            <div className="flex justify-between items-center pt-3 border-t border-gray-200">
              <span className="text-gray-700 font-semibold">Total</span>
              <span className="text-2xl font-bold text-[#45B7D1]">{expected_goals.total_goals}</span>
            </div>
          </div>
        </Card>

        <Card padding="lg">
          <h2 className="text-xl font-bold text-[#2C3E50] mb-4">Both Teams To Score</h2>
          <div className="grid grid-cols-2 gap-4">
            <div className="text-center p-6 bg-emerald-50 rounded-[12px]">
              <p className="text-sm text-gray-600 mb-2">Yes</p>
              <p className="text-3xl font-bold text-emerald-700">
                {(expected_goals.btts_yes * 100).toFixed(1)}%
              </p>
            </div>
            <div className="text-center p-6 bg-gray-50 rounded-[12px]">
              <p className="text-sm text-gray-600 mb-2">No</p>
              <p className="text-3xl font-bold text-gray-700">
                {(expected_goals.btts_no * 100).toFixed(1)}%
              </p>
            </div>
          </div>
        </Card>
      </div>

      {/* Correct Scores */}
      <Card padding="lg">
        <h2 className="text-2xl font-bold text-[#2C3E50] mb-4">Most Likely Scores</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {correct_scores.slice(0, 8).map((score: any, idx: number) => (
            <div
              key={idx}
              className="text-center p-4 bg-gradient-to-br from-gray-50 to-gray-100 rounded-[12px] border border-gray-200"
            >
              <p className="text-2xl font-bold text-[#2C3E50] mb-1">{score.score}</p>
              <p className="text-sm text-gray-600">{(score.probability * 100).toFixed(1)}%</p>
            </div>
          ))}
        </div>
      </Card>

      {/* Goals Markets */}
      <Card padding="lg">
        <h2 className="text-2xl font-bold text-[#2C3E50] mb-4">Goals Markets</h2>
        <div className="space-y-3">
          {goals_markets.map((market: any, idx: number) => (
            <div key={idx} className="flex items-center gap-4 p-4 bg-gray-50 rounded-[12px]">
              <span className="font-semibold text-gray-800 w-24">Over {market.line}</span>
              <div className="flex-1 flex gap-4">
                <div className="flex-1 text-center p-3 bg-white rounded-lg">
                  <p className="text-xs text-gray-500 mb-1">Over</p>
                  <p className="text-lg font-bold text-[#4ECDC4]">
                    {(market.over * 100).toFixed(1)}%
                  </p>
                </div>
                <div className="flex-1 text-center p-3 bg-white rounded-lg">
                  <p className="text-xs text-gray-500 mb-1">Under</p>
                  <p className="text-lg font-bold text-gray-700">
                    {(market.under * 100).toFixed(1)}%
                  </p>
                </div>
              </div>
              {market.source === "model" && <Badge variant="success">Model</Badge>}
            </div>
          ))}
        </div>
      </Card>

      {/* Confidence Ratings */}
      <Card padding="lg">
        <h2 className="text-2xl font-bold text-[#2C3E50] mb-4">Confidence Ratings</h2>
        <div className="space-y-3">
          {confidence_ratings.map((rating: any, idx: number) => (
            <div key={idx} className="flex items-center gap-4">
              <span className="flex-1 text-gray-700">{rating.market}</span>
              <div className="flex-1">
                <div className="h-8 bg-gray-200 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-[#FF6B6B] to-[#4ECDC4] flex items-center justify-end pr-3"
                    style={{ width: `${rating.value}%` }}
                  >
                    <span className="text-xs font-bold text-white">{rating.value}%</span>
                  </div>
                </div>
              </div>
              <Badge variant={rating.tier === "model-backed" ? "success" : "neutral"}>
                {rating.tier === "model-backed" ? "Model" : "Derived"}
              </Badge>
            </div>
          ))}
        </div>
      </Card>

      {/* Team Form Context */}
      <div className="grid md:grid-cols-2 gap-6">
        <Card padding="lg">
          <h2 className="text-xl font-bold text-[#FF6B6B] mb-4">{fixture.home_team} Form</h2>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between">
              <span className="text-gray-600">Win Rate</span>
              <span className="font-semibold">{(context.home_form.win_rate * 100).toFixed(1)}%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">Goals For (avg)</span>
              <span className="font-semibold">{context.home_form.goals_for_avg}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">Goals Against (avg)</span>
              <span className="font-semibold">{context.home_form.goals_against_avg}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">xG For (avg)</span>
              <span className="font-semibold">{context.home_form.xg_for_avg}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">xG Against (avg)</span>
              <span className="font-semibold">{context.home_form.xg_against_avg}</span>
            </div>
          </div>
        </Card>

        <Card padding="lg">
          <h2 className="text-xl font-bold text-[#4ECDC4] mb-4">{fixture.away_team} Form</h2>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between">
              <span className="text-gray-600">Win Rate</span>
              <span className="font-semibold">{(context.away_form.win_rate * 100).toFixed(1)}%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">Goals For (avg)</span>
              <span className="font-semibold">{context.away_form.goals_for_avg}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">Goals Against (avg)</span>
              <span className="font-semibold">{context.away_form.goals_against_avg}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">xG For (avg)</span>
              <span className="font-semibold">{context.away_form.xg_for_avg}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">xG Against (avg)</span>
              <span className="font-semibold">{context.away_form.xg_against_avg}</span>
            </div>
          </div>
        </Card>
      </div>

      {/* Advanced Predictions Section */}
      {analysis.top_20_predictions && analysis.top_20_predictions.length > 0 && (
        <>
          {/* Divider */}
          <div className="relative py-8">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t-2 border-gradient-to-r from-[#FF6B6B] via-[#4ECDC4] to-[#45B7D1]" />
            </div>
            <div className="relative flex justify-center">
              <span className="bg-[#F8F9FA] px-6 text-2xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-[#FF6B6B] via-[#4ECDC4] to-[#45B7D1]">
                Advanced Statistical Predictions
              </span>
            </div>
          </div>

          {/* Top 20 Predictions - Featured */}
          <Top20Predictions predictions={analysis.top_20_predictions} />

          {/* Advanced Handicaps */}
          {analysis.advanced_handicaps && (
            <HandicapSection handicaps={analysis.advanced_handicaps} />
          )}

          {/* Team Goal Achievements */}
          {analysis.team_goal_achievements && (
            <TeamGoalAchievements
              achievements={analysis.team_goal_achievements}
              homeTeam={fixture.home_team}
              awayTeam={fixture.away_team}
            />
          )}

          {/* Exact Goal Totals */}
          {analysis.exact_goal_totals && (
            <ExactGoalTotals totals={analysis.exact_goal_totals} />
          )}

          {/* BTTS Detailed */}
          {analysis.btts_detailed && (
            <BTTSDetailed btts={analysis.btts_detailed} />
          )}

          {/* Match Result Combinations */}
          {analysis.match_result_combinations && (
            <MatchCombinations combinations={analysis.match_result_combinations} />
          )}

          {/* BTTS Combinations */}
          {analysis.btts_combinations && (
            <MatchCombinations combinations={analysis.btts_combinations} />
          )}

          {/* Exact Winning Margins */}
          {analysis.exact_winning_margins && (
            <div className="grid md:grid-cols-2 gap-6">
              <Card padding="lg">
                <h3 className="text-xl font-bold text-[#FF6B6B] mb-4">
                  {fixture.home_team} Winning Margins
                </h3>
                <div className="space-y-3">
                  {analysis.exact_winning_margins.home.map((m: any, idx: number) => (
                    <div key={idx} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                      <span className="text-sm font-medium text-gray-700">{m.margin}</span>
                      <div className="flex items-center gap-3">
                        <span className="text-lg font-bold text-[#FF6B6B]">
                          {(m.probability * 100).toFixed(1)}%
                        </span>
                        <Badge variant={m.confidence.includes("High") || m.confidence.includes("Elite") ? "success" : "neutral"}>
                          {m.confidence}
                        </Badge>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>

              <Card padding="lg">
                <h3 className="text-xl font-bold text-[#4ECDC4] mb-4">
                  {fixture.away_team} Winning Margins
                </h3>
                <div className="space-y-3">
                  {analysis.exact_winning_margins.away.map((m: any, idx: number) => (
                    <div key={idx} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                      <span className="text-sm font-medium text-gray-700">{m.margin}</span>
                      <div className="flex items-center gap-3">
                        <span className="text-lg font-bold text-[#4ECDC4]">
                          {(m.probability * 100).toFixed(1)}%
                        </span>
                        <Badge variant={m.confidence.includes("High") || m.confidence.includes("Elite") ? "success" : "neutral"}>
                          {m.confidence}
                        </Badge>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          )}

          {/* Team Totals Advanced */}
          {analysis.team_totals_advanced && (
            <div className="grid md:grid-cols-2 gap-6">
              <Card padding="lg">
                <h3 className="text-xl font-bold text-[#FF6B6B] mb-4">
                  {fixture.home_team} Goal Lines
                </h3>
                <div className="space-y-4">
                  {analysis.team_totals_advanced.home.map((line: any, idx: number) => (
                    <div key={idx} className="space-y-2">
                      <p className="text-sm font-semibold text-gray-700">Over/Under {line.line}</p>
                      <div className="grid grid-cols-2 gap-2">
                        <div className="p-3 bg-emerald-50 rounded-lg text-center">
                          <p className="text-xs text-gray-600 mb-1">Over</p>
                          <p className="text-lg font-bold text-emerald-700">{(line.over * 100).toFixed(1)}%</p>
                        </div>
                        <div className="p-3 bg-red-50 rounded-lg text-center">
                          <p className="text-xs text-gray-600 mb-1">Under</p>
                          <p className="text-lg font-bold text-red-700">{(line.under * 100).toFixed(1)}%</p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>

              <Card padding="lg">
                <h3 className="text-xl font-bold text-[#4ECDC4] mb-4">
                  {fixture.away_team} Goal Lines
                </h3>
                <div className="space-y-4">
                  {analysis.team_totals_advanced.away.map((line: any, idx: number) => (
                    <div key={idx} className="space-y-2">
                      <p className="text-sm font-semibold text-gray-700">Over/Under {line.line}</p>
                      <div className="grid grid-cols-2 gap-2">
                        <div className="p-3 bg-emerald-50 rounded-lg text-center">
                          <p className="text-xs text-gray-600 mb-1">Over</p>
                          <p className="text-lg font-bold text-emerald-700">{(line.over * 100).toFixed(1)}%</p>
                        </div>
                        <div className="p-3 bg-red-50 rounded-lg text-center">
                          <p className="text-xs text-gray-600 mb-1">Under</p>
                          <p className="text-lg font-bold text-red-700">{(line.under * 100).toFixed(1)}%</p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          )}
        </>
      )}

      {/* Data Gaps Warning */}
      {data_gaps && data_gaps.length > 0 && (
        <Card padding="lg" className="bg-amber-50 border-2 border-amber-200">
          <h3 className="text-lg font-bold text-amber-900 mb-3">⚠️ Data Limitations</h3>
          <ul className="space-y-2">
            {data_gaps.map((gap: string, idx: number) => (
              <li key={idx} className="text-sm text-amber-800">• {gap}</li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
