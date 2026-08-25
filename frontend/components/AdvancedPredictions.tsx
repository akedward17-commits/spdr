"use client";
import Card from "@/components/ui/Card";
import Badge from "@/components/ui/Badge";
import {
  HandicapSides,
  TeamGoalAchievementSides,
  BttsOutcome,
  ExactGoalTotal,
  TopPrediction,
  MatchCombination,
} from "@/lib/api";

interface ConfidenceBadgeProps {
  confidence: string;
}

function ConfidenceBadge({ confidence }: ConfidenceBadgeProps) {
  const variant = confidence.includes("Elite") || confidence.includes("Very High")
    ? "success"
    : confidence.includes("High") || confidence.includes("Strong")
    ? "info"
    : confidence.includes("Medium")
    ? "warning"
    : "neutral";

  return <Badge variant={variant}>{confidence}</Badge>;
}

interface ProbabilityBarProps {
  probability: number;
  label?: string;
}

function ProbabilityBar({ probability, label }: ProbabilityBarProps) {
  const percentage = (probability * 100).toFixed(1);
  return (
    <div className="flex items-center gap-3">
      {label && <span className="text-sm text-gray-600 w-24">{label}</span>}
      <div className="flex-1 h-8 bg-gray-100 rounded-full overflow-hidden relative">
        <div
          className="h-full bg-gradient-to-r from-[#FF6B6B] to-[#4ECDC4] transition-all duration-300"
          style={{ width: `${probability * 100}%` }}
        />
        <span className="absolute inset-0 flex items-center justify-center text-sm font-semibold text-gray-800">
          {percentage}%
        </span>
      </div>
    </div>
  );
}

export function HandicapSection({ handicaps }: { handicaps: HandicapSides }) {
  return (
    <Card padding="lg">
      <h2 className="text-2xl font-bold text-[#2C3E50] mb-6">🎯 Advanced Handicap Analysis</h2>
      <div className="grid md:grid-cols-2 gap-8">
        {/* Home Handicaps */}
        <div>
          <h3 className="text-lg font-semibold text-[#FF6B6B] mb-4">Home Team Handicaps</h3>
          <div className="space-y-4">
            {handicaps.home.map((h, idx) => (
              <div key={idx} className="p-4 bg-gray-50 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <span className="font-semibold text-gray-800">{h.line}</span>
                  <ConfidenceBadge confidence={h.confidence} />
                </div>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-600">Success:</span>
                    <span className="font-bold text-emerald-700">{(h.success_probability * 100).toFixed(1)}%</span>
                  </div>
                  {h.push_probability > 0 && (
                    <div className="flex justify-between">
                      <span className="text-gray-600">Push:</span>
                      <span className="font-bold text-amber-700">{(h.push_probability * 100).toFixed(1)}%</span>
                    </div>
                  )}
                  <div className="flex justify-between">
                    <span className="text-gray-600">Failure:</span>
                    <span className="font-bold text-red-700">{(h.failure_probability * 100).toFixed(1)}%</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Away Handicaps */}
        <div>
          <h3 className="text-lg font-semibold text-[#4ECDC4] mb-4">Away Team Handicaps</h3>
          <div className="space-y-4">
            {handicaps.away.map((h, idx) => (
              <div key={idx} className="p-4 bg-gray-50 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <span className="font-semibold text-gray-800">{h.line}</span>
                  <ConfidenceBadge confidence={h.confidence} />
                </div>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-600">Success:</span>
                    <span className="font-bold text-emerald-700">{(h.success_probability * 100).toFixed(1)}%</span>
                  </div>
                  {h.push_probability > 0 && (
                    <div className="flex justify-between">
                      <span className="text-gray-600">Push:</span>
                      <span className="font-bold text-amber-700">{(h.push_probability * 100).toFixed(1)}%</span>
                    </div>
                  )}
                  <div className="flex justify-between">
                    <span className="text-gray-600">Failure:</span>
                    <span className="font-bold text-red-700">{(h.failure_probability * 100).toFixed(1)}%</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </Card>
  );
}

export function TeamGoalAchievements({ achievements, homeTeam, awayTeam }: { achievements: TeamGoalAchievementSides; homeTeam: string; awayTeam: string }) {
  return (
    <Card padding="lg">
      <h2 className="text-2xl font-bold text-[#2C3E50] mb-6">⚽ Team Goal Achievement Probabilities</h2>
      <div className="grid md:grid-cols-2 gap-8">
        <div>
          <h3 className="text-lg font-semibold text-[#FF6B6B] mb-4">{homeTeam}</h3>
          <div className="space-y-3">
            {achievements.home.map((a, idx) => (
              <div key={idx}>
                <div className="flex items-center justify-between mb-1">
                  <span className="text-sm font-medium text-gray-700">{a.threshold}</span>
                  <ConfidenceBadge confidence={a.confidence} />
                </div>
                <ProbabilityBar probability={a.probability} />
              </div>
            ))}
          </div>
        </div>
        <div>
          <h3 className="text-lg font-semibold text-[#4ECDC4] mb-4">{awayTeam}</h3>
          <div className="space-y-3">
            {achievements.away.map((a, idx) => (
              <div key={idx}>
                <div className="flex items-center justify-between mb-1">
                  <span className="text-sm font-medium text-gray-700">{a.threshold}</span>
                  <ConfidenceBadge confidence={a.confidence} />
                </div>
                <ProbabilityBar probability={a.probability} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </Card>
  );
}

export function BTTSDetailed({ btts }: { btts: BttsOutcome[] }) {
  return (
    <Card padding="lg">
      <h2 className="text-2xl font-bold text-[#2C3E50] mb-6">🔥 Detailed BTTS Analysis</h2>
      <div className="grid md:grid-cols-2 gap-4">
        {btts.map((b, idx) => (
          <div key={idx} className="p-4 bg-gradient-to-br from-gray-50 to-gray-100 rounded-lg">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-semibold text-gray-800">{b.outcome}</span>
              <ConfidenceBadge confidence={b.confidence} />
            </div>
            <div className="text-2xl font-bold text-[#45B7D1]">
              {(b.probability * 100).toFixed(1)}%
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}

export function ExactGoalTotals({ totals }: { totals: ExactGoalTotal[] }) {
  return (
    <Card padding="lg">
      <h2 className="text-2xl font-bold text-[#2C3E50] mb-6">📊 Exact Goal Totals (Ranked)</h2>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {totals.map((t, idx) => (
          <div
            key={idx}
            className={`p-4 rounded-lg text-center ${
              idx === 0
                ? "bg-gradient-to-br from-[#FF6B6B] to-[#4ECDC4] text-white"
                : "bg-gray-50 border border-gray-200"
            }`}
          >
            <div className="text-sm font-medium mb-1">
              {t.goals} {t.goals === "7+" ? "" : t.goals === 1 ? "goal" : "goals"}
            </div>
            <div className={`text-2xl font-bold ${idx === 0 ? "text-white" : "text-gray-800"}`}>
              {(t.probability * 100).toFixed(1)}%
            </div>
            {idx === 0 && (
              <div className="text-xs mt-1 text-white/90">Most Likely</div>
            )}
          </div>
        ))}
      </div>
    </Card>
  );
}

export function Top20Predictions({ predictions }: { predictions: TopPrediction[] }) {
  return (
    <Card padding="lg" className="bg-gradient-to-br from-blue-50 to-purple-50 border-2 border-blue-200">
      <h2 className="text-3xl font-bold text-[#2C3E50] mb-2">🏆 Top 20 Highest Probability Outcomes</h2>
      <p className="text-sm text-gray-600 mb-6">Ranked by mathematical confidence across all markets</p>
      <div className="space-y-3">
        {predictions.map((pred, idx) => (
          <div
            key={idx}
            className={`p-4 rounded-lg flex items-center gap-4 ${
              idx < 3
                ? "bg-gradient-to-r from-amber-100 to-amber-50 border-2 border-amber-300"
                : "bg-white border border-gray-200"
            }`}
          >
            <div
              className={`w-10 h-10 rounded-full flex items-center justify-center font-bold ${
                idx < 3
                  ? "bg-gradient-to-br from-[#FF6B6B] to-[#4ECDC4] text-white"
                  : "bg-gray-200 text-gray-700"
              }`}
            >
              #{idx + 1}
            </div>
            <div className="flex-1">
              <div className="flex items-center gap-2 mb-1">
                <Badge variant="neutral" className="text-xs">{pred.category}</Badge>
                <ConfidenceBadge confidence={pred.confidence} />
              </div>
              <p className="font-semibold text-gray-800">{pred.prediction}</p>
            </div>
            <div className="text-right">
              <div className="text-2xl font-bold text-[#45B7D1]">
                {(pred.probability * 100).toFixed(1)}%
              </div>
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}

export function MatchCombinations({ combinations }: { combinations: MatchCombination[] }) {
  return (
    <Card padding="lg">
      <h2 className="text-2xl font-bold text-[#2C3E50] mb-6">🎲 Match Result Combinations</h2>
      <div className="grid md:grid-cols-2 gap-3">
        {combinations.map((c, idx) => (
          <div key={idx} className="p-4 bg-gray-50 rounded-lg flex items-center justify-between">
            <div>
              <p className="font-semibold text-gray-800">{c.outcome}</p>
              <ConfidenceBadge confidence={c.confidence} />
            </div>
            <div className="text-xl font-bold text-[#45B7D1]">
              {(c.probability * 100).toFixed(1)}%
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}

export { ConfidenceBadge, ProbabilityBar };
