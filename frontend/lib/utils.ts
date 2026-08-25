export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", {
    weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit",
  });
}

export function evColor(ev: number): string {
  if (ev >= 0.10) return "text-[#4ECDC4]"; // secondary (success)
  if (ev >= 0.05) return "text-[#FFD93D]"; // warning
  if (ev >= 0) return "text-gray-600";
  return "text-[#FF6B6B]"; // primary (danger)
}

export function evBadgeBg(ev: number): string {
  if (ev >= 0.10) return "bg-emerald-50 text-emerald-700 border border-emerald-200";
  if (ev >= 0.05) return "bg-amber-50 text-amber-700 border border-amber-200";
  if (ev >= 0) return "bg-gray-50 text-gray-600 border border-gray-200";
  return "bg-red-50 text-red-700 border border-red-200";
}

export function marketLabel(market: string, outcome: string | undefined): string {
  if (!outcome) return market.toUpperCase();
  if (market === "1x2") {
    return outcome === "H" ? "Home Win" : outcome === "D" ? "Draw" : "Away Win";
  }
  if (market === "btts") return `BTTS ${outcome.toUpperCase()}`;
  if (market === "ou25") return `${outcome === "over" ? "Over" : "Under"} 2.5`;
  return `${market} ${outcome}`;
}

export function leagueEmoji(code: string): string {
  const map: Record<string, string> = {
    PL: "🏴󠁧󠁢󠁥󠁮󠁧󠁿", PD: "🇪🇸", SA: "🇮🇹", BL1: "🇩🇪", FL1: "🇫🇷",
    CL: "⭐", EL: "🟠", SPL: "🇸🇦", MLS: "🇺🇸", WC: "🏆",
  };
  return map[code] ?? "⚽";
}
