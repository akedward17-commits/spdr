"use client";
import { useEffect, useState } from "react";
import { api, Fixture } from "@/lib/api";
import MatchCard from "@/components/MatchCard";
import LeagueFilter from "@/components/LeagueFilter";

export default function MatchWeekPage() {
  const [fixtures, setFixtures] = useState<Fixture[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [league, setLeague] = useState("ALL");
  const [daysAhead, setDaysAhead] = useState(7);

  useEffect(() => {
    api.matchweek(daysAhead)
      .then(setFixtures)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [daysAhead]);

  const filtered = league === "ALL"
    ? fixtures
    : fixtures.filter((f) => f.league_code === league);

  // Group by date
  const grouped = filtered.reduce<Record<string, Fixture[]>>((acc, f) => {
    const day = new Date(f.match_date).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" });
    (acc[day] ??= []).push(f);
    return acc;
  }, {});

  return (
    <div className="flex flex-col gap-8">
      {/* Hero Header */}
      <div className="flex flex-col gap-3">
        <h1 className="text-5xl font-bold bg-gradient-to-r from-[#FF6B6B] via-[#4ECDC4] to-[#45B7D1] bg-clip-text text-transparent">
          Match Week
        </h1>
        <p className="text-lg text-gray-600">
          AI-powered predictions across 9 leagues, ranked by Expected Value
        </p>
      </div>

      {/* Controls */}
      <div className="flex flex-col lg:flex-row lg:items-center gap-4 bg-white rounded-[15px] shadow-[0_4px_12px_rgba(0,0,0,0.08)] p-6">
        <div className="flex-1">
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">Filter by League</p>
          <LeagueFilter active={league} onChange={setLeague} />
        </div>
        <div className="flex items-center gap-3 lg:border-l lg:border-gray-200 lg:pl-6">
          <span className="text-sm font-medium text-gray-600">Timeframe:</span>
          {[3, 7, 14].map((d) => (
            <button
              key={d}
              onClick={() => { setLoading(true); setDaysAhead(d); }}
              className={`
                px-4 py-2 rounded-full text-sm font-medium
                transition-all duration-200
                ${
                  daysAhead === d
                    ? "bg-gradient-to-r from-[#FF6B6B] to-[#4ECDC4] text-white shadow-md"
                    : "bg-gray-100 text-gray-700 hover:bg-gray-200"
                }
              `}
            >
              {d} days
            </button>
          ))}
        </div>
      </div>

      {/* States */}
      {loading && (
        <div className="flex flex-col items-center justify-center py-20 gap-4">
          <div className="w-12 h-12 rounded-full border-4 border-gray-200 border-t-[#FF6B6B] animate-spin" />
          <p className="text-gray-600 font-medium">Loading fixtures...</p>
        </div>
      )}

      {error && (
        <div className="rounded-[15px] bg-red-50 border-2 border-red-200 p-6 text-red-700">
          <p className="font-semibold mb-2">Error loading fixtures</p>
          <p className="text-sm">
            {error === "Failed to fetch" || error.includes("fetch")
              ? "Cannot reach API — make sure the backend is running on :8000"
              : error}
          </p>
        </div>
      )}

      {!loading && !error && filtered.length === 0 && (
        <div className="flex flex-col items-center justify-center py-20 gap-4 bg-white rounded-[15px] shadow-[0_4px_12px_rgba(0,0,0,0.08)]">
          <span className="text-6xl">⚽</span>
          <p className="text-lg font-medium text-gray-700">No fixtures found</p>
          <p className="text-sm text-gray-500 max-w-md text-center">
            Try expanding the date range or selecting a different league. If you just started, run the seed script to populate data.
          </p>
        </div>
      )}

      {/* Fixture grid grouped by day */}
      {Object.entries(grouped).map(([day, dayFixtures]) => (
        <section key={day} className="space-y-4">
          <div className="flex items-center gap-3">
            <h2 className="text-sm font-bold uppercase tracking-wider text-gray-500">
              {day}
            </h2>
            <div className="flex-1 h-px bg-gradient-to-r from-gray-300 to-transparent" />
            <span className="text-xs font-medium text-gray-400 bg-gray-100 px-3 py-1 rounded-full">
              {dayFixtures.length} {dayFixtures.length === 1 ? 'match' : 'matches'}
            </span>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {dayFixtures.map((f) => (
              <MatchCard key={f.id} fixture={f} />
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}
