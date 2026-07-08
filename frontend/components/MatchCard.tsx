"use client";
import { Fixture } from "@/lib/api";
import { formatDate, evBadgeBg, marketLabel, leagueEmoji } from "@/lib/utils";
import Card from "@/components/ui/Card";
import Badge from "@/components/ui/Badge";

interface Props {
  fixture: Fixture;
}

const MARKETS = ["1x2", "btts", "ou25"] as const;

export default function MatchCard({ fixture }: Props) {
  const preds = fixture.predictions ?? {};
  const topPred = Object.values(preds).sort((a, b) => b.ev - a.ev)[0];
  const hasHighEV = topPred && topPred.ev >= 0.05;

  return (
    <a href={`/fixtures/${fixture.id}`} className="block">
      <Card padding="md" hover className="relative overflow-hidden cursor-pointer group">
        {/* Gradient accent bar for high EV matches */}
        {hasHighEV && (
          <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-[#FF6B6B] via-[#4ECDC4] to-[#45B7D1]" />
        )}

        <div className="flex flex-col gap-3">
          {/* Header */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="text-xl">{leagueEmoji(fixture.league_code)}</span>
              <span className="text-xs font-medium text-gray-600">{fixture.league}</span>
            </div>
            <span className="text-xs text-gray-500">{formatDate(fixture.match_date)}</span>
          </div>

          {/* Teams */}
          <div className="flex items-center justify-between gap-3 py-2">
            <div className="flex-1">
              <p className="font-semibold text-[#2C3E50] text-base group-hover:text-[#FF6B6B] transition-colors">
                {fixture.home_team}
              </p>
            </div>
            <div className="px-3 py-1 bg-gray-100 rounded-full">
              <span className="text-xs font-medium text-gray-600">VS</span>
            </div>
            <div className="flex-1 text-right">
              <p className="font-semibold text-[#2C3E50] text-base group-hover:text-[#4ECDC4] transition-colors">
                {fixture.away_team}
              </p>
            </div>
          </div>

          {/* Predictions */}
          {MARKETS.some(m => preds[m]) && (
            <div className="space-y-2 border-t border-gray-100 pt-3">
              {MARKETS.map((market) => {
                const p = preds[market];
                if (!p) return null;
                return (
                  <div key={market} className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <span className="text-xs font-medium text-gray-500 uppercase w-12">
                        {market}
                      </span>
                      <span className="text-sm font-medium text-gray-800">
                        {marketLabel(market, p.predicted_outcome)}
                      </span>
                      <span className="text-xs font-semibold text-gray-600 bg-gray-100 px-2 py-1 rounded">
                        {(p.probability * 100).toFixed(0)}%
                      </span>
                    </div>
                    <span className={`px-3 py-1 rounded-full text-xs font-semibold ${evBadgeBg(p.ev)}`}>
                      {p.ev >= 0 ? "+" : ""}{(p.ev * 100).toFixed(1)}%
                    </span>
                  </div>
                );
              })}
            </div>
          )}

          {/* AI Explanation */}
          {topPred?.explanation && (
            <div className="border-t border-gray-100 pt-3">
              <p className="text-xs text-gray-600 leading-relaxed italic">
                {topPred.explanation}
              </p>
            </div>
          )}

          {/* Odds */}
          {fixture.odds?.["1x2"] && (
            <div className="flex items-center gap-4 border-t border-gray-100 pt-3">
              <span className="text-xs font-medium text-gray-500">Market Odds:</span>
              <div className="flex gap-3 text-xs font-medium">
                <span className="text-gray-700">H: {fixture.odds["1x2"].home?.toFixed(2)}</span>
                <span className="text-gray-400">|</span>
                <span className="text-gray-700">D: {fixture.odds["1x2"].draw?.toFixed(2)}</span>
                <span className="text-gray-400">|</span>
                <span className="text-gray-700">A: {fixture.odds["1x2"].away?.toFixed(2)}</span>
              </div>
            </div>
          )}
        </div>
      </Card>
    </a>
  );
}
