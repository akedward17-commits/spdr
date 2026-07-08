"use client";
import { leagueEmoji } from "@/lib/utils";

const LEAGUES = [
  { code: "ALL", name: "All" },
  { code: "PL",  name: "Premier League" },
  { code: "PD",  name: "La Liga" },
  { code: "SA",  name: "Serie A" },
  { code: "BL1", name: "Bundesliga" },
  { code: "FL1", name: "Ligue 1" },
  { code: "CL",  name: "UCL" },
  { code: "EL",  name: "Europa" },
  { code: "SPL", name: "Saudi PL" },
  { code: "MLS", name: "MLS" },
];

interface Props {
  active: string;
  onChange: (code: string) => void;
}

export default function LeagueFilter({ active, onChange }: Props) {
  return (
    <div className="flex flex-wrap gap-2">
      {LEAGUES.map((l) => (
        <button
          key={l.code}
          onClick={() => onChange(l.code)}
          className={`
            px-4 py-2 rounded-full text-xs font-medium
            transition-all duration-200
            ${
              active === l.code
                ? "bg-gradient-to-r from-[#FF6B6B] to-[#4ECDC4] text-white shadow-md scale-105"
                : "bg-white text-gray-700 border border-gray-200 hover:border-[#FF6B6B] hover:text-[#FF6B6B] hover:shadow-sm"
            }
          `}
        >
          {l.code !== "ALL" && <span className="mr-1">{leagueEmoji(l.code)}</span>}
          {l.name}
        </button>
      ))}
    </div>
  );
}
