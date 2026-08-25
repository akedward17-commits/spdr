"use client";
import { useEffect, useState } from "react";
import { api, TopPick } from "@/lib/api";
import Card from "@/components/ui/Card";
import Badge from "@/components/ui/Badge";
import { marketLabel, leagueEmoji } from "@/lib/utils";

export default function TopPicksPage() {
  const [picks, setPicks] = useState<TopPick[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [minEv, setMinEv] = useState(0.05);

  useEffect(() => {
    api
      .topPicks(minEv)
      .then(setPicks)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [minEv]);

  return (
    <div className="flex flex-col gap-8">
      {/* Hero Header */}
      <div className="flex flex-col gap-3">
        <h1 className="text-5xl font-bold bg-gradient-to-r from-[#FF6B6B] via-[#4ECDC4] to-[#45B7D1] bg-clip-text text-transparent">
          Top Picks
        </h1>
        <p className="text-lg text-gray-600">
          Highest Expected Value bets ranked by model confidence
        </p>
      </div>

      {/* Controls */}
      <Card padding="md">
        <div className="flex items-center gap-4">
          <span className="text-sm font-medium text-gray-600">Minimum EV:</span>
          <div className="flex gap-2">
            {[0, 0.03, 0.05, 0.10].map((ev) => (
              <button
                key={ev}
                onClick={() => { setLoading(true); setMinEv(ev); }}
                className={`
                  px-4 py-2 rounded-full text-sm font-medium
                  transition-all duration-200
                  ${
                    minEv === ev
                      ? "bg-gradient-to-r from-[#FF6B6B] to-[#4ECDC4] text-white shadow-md"
                      : "bg-gray-100 text-gray-700 hover:bg-gray-200"
                  }
                `}
              >
                {ev === 0 ? "All" : `${(ev * 100).toFixed(0)}%+`}
              </button>
            ))}
          </div>
          <div className="ml-auto">
            <Badge variant="neutral">
              {picks.length} {picks.length === 1 ? "pick" : "picks"}
            </Badge>
          </div>
        </div>
      </Card>

      {/* Loading State */}
      {loading && (
        <div className="flex flex-col items-center justify-center py-20 gap-4">
          <div className="w-12 h-12 rounded-full border-4 border-gray-200 border-t-[#FF6B6B] animate-spin" />
          <p className="text-gray-600 font-medium">Loading top picks...</p>
        </div>
      )}

      {/* Error State */}
      {error && (
        <div className="rounded-[15px] bg-red-50 border-2 border-red-200 p-6 text-red-700">
          <p className="font-semibold mb-2">Error loading picks</p>
          <p className="text-sm">
            {error === "Failed to fetch" || error.includes("fetch")
              ? "Cannot reach API — make sure the backend is running on :8000"
              : error}
          </p>
        </div>
      )}

      {/* Empty State */}
      {!loading && !error && picks.length === 0 && (
        <Card padding="lg">
          <div className="flex flex-col items-center justify-center py-12 gap-4">
            <span className="text-6xl">📊</span>
            <p className="text-lg font-medium text-gray-700">No picks found</p>
            <p className="text-sm text-gray-500 max-w-md text-center">
              Try lowering the minimum EV threshold or check back when there are upcoming fixtures.
            </p>
          </div>
        </Card>
      )}

      {/* Picks List */}
      {!loading && !error && picks.length > 0 && (
        <div className="space-y-4">
          {picks.map((pick, idx) => (
            <a key={idx} href={`/fixtures/${pick.fixture_id}`} className="block">
              <Card hover padding="lg" className="relative overflow-hidden group">
                {/* EV Rank Badge */}
                <div className="absolute top-4 right-4">
                  <div className="w-12 h-12 rounded-full bg-gradient-to-br from-[#FF6B6B] to-[#4ECDC4] flex items-center justify-center shadow-lg">
                    <span className="text-white font-bold text-sm">#{idx + 1}</span>
                  </div>
                </div>

                <div className="flex flex-col gap-4">
                  {/* Match Info */}
                  <div className="flex items-start gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <span className="text-xl">{leagueEmoji(pick.league)}</span>
                        <span className="text-sm font-medium text-gray-600">{pick.league}</span>
                        <span className="text-gray-400">•</span>
                        <span className="text-sm text-gray-500">
                          {new Date(pick.match_date).toLocaleDateString("en-GB", {
                            weekday: "short",
                            day: "numeric",
                            month: "short",
                            hour: "2-digit",
                            minute: "2-digit",
                          })}
                        </span>
                      </div>
                      <h3 className="text-xl font-bold text-[#2C3E50] group-hover:text-[#FF6B6B] transition-colors">
                        {pick.fixture}
                      </h3>
                    </div>
                  </div>

                  {/* Prediction Details */}
                  <div className="flex items-center gap-6 pt-4 border-t border-gray-100">
                    <div className="flex-1">
                      <p className="text-xs text-gray-500 mb-1">Market</p>
                      <p className="text-lg font-bold text-gray-800">
                        {pick.market.toUpperCase()}
                      </p>
                    </div>
                    <div className="flex-1">
                      <p className="text-xs text-gray-500 mb-1">Pick</p>
                      <p className="text-lg font-bold text-[#4ECDC4]">
                        {marketLabel(pick.market, pick.predicted_outcome)}
                      </p>
                    </div>
                    <div className="flex-1">
                      <p className="text-xs text-gray-500 mb-1">Probability</p>
                      <p className="text-lg font-bold text-gray-800">
                        {(pick.probability * 100).toFixed(1)}%
                      </p>
                    </div>
                    <div className="flex-1">
                      <p className="text-xs text-gray-500 mb-1">Expected Value</p>
                      <Badge variant="success" gradient className="text-base px-4 py-2">
                        +{(pick.ev * 100).toFixed(1)}%
                      </Badge>
                    </div>
                    <div className="flex-1">
                      <p className="text-xs text-gray-500 mb-1">Kelly Fraction</p>
                      <p className="text-lg font-bold text-[#45B7D1]">
                        {(pick.kelly_fraction * 100).toFixed(1)}%
                      </p>
                    </div>
                  </div>

                  {/* AI Explanation */}
                  {pick.explanation && (
                    <div className="pt-4 border-t border-gray-100">
                      <p className="text-sm text-gray-600 leading-relaxed italic">
                        {pick.explanation}
                      </p>
                    </div>
                  )}
                </div>
              </Card>
            </a>
          ))}
        </div>
      )}

      {/* Info Box */}
      <Card padding="lg" className="bg-blue-50 border-2 border-blue-200">
        <h3 className="text-lg font-bold text-blue-900 mb-2">💡 About Top Picks</h3>
        <p className="text-sm text-blue-800 leading-relaxed">
          These picks are ranked by Expected Value (EV), which represents the estimated profit per unit
          staked over the long run. A higher EV indicates a better theoretical bet, assuming the model&apos;s
          probability assessment is accurate. Kelly Fraction suggests optimal stake sizing as a percentage
          of your bankroll.
        </p>
      </Card>
    </div>
  );
}
