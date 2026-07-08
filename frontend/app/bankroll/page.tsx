"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import Card from "@/components/ui/Card";
import Button from "@/components/ui/Button";
import Input from "@/components/ui/Input";
import Badge from "@/components/ui/Badge";

interface Bet {
  id: number;
  prediction_id: number;
  stake: number;
  odds_taken: number;
  outcome: string;
  profit_loss: number | null;
  placed_at: string;
}

export default function BankrollPage() {
  const [bankroll, setBankroll] = useState<number | null>(null);
  const [bets, setBets] = useState<Bet[]>([]);
  const [newAmount, setNewAmount] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    const [b, betsData] = await Promise.all([api.bankroll(), api.bets() as Promise<Bet[]>]);
    setBankroll(b.amount);
    setBets(betsData);
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const handleSetBankroll = async () => {
    const amt = parseFloat(newAmount);
    if (isNaN(amt) || amt <= 0) return;
    await api.setBankroll(amt);
    setBankroll(amt);
    setNewAmount("");
  };

  const handleSettle = async (id: number, outcome: "win" | "loss" | "void") => {
    await api.settleBet(id, outcome);
    load();
  };

  const totalPnl = bets.filter(b => b.outcome !== "pending").reduce((s, b) => s + (b.profit_loss ?? 0), 0);
  const pending = bets.filter(b => b.outcome === "pending");
  const wins = bets.filter(b => b.outcome === "win").length;
  const losses = bets.filter(b => b.outcome === "loss").length;
  const winRate = wins + losses > 0 ? (wins / (wins + losses)) * 100 : 0;

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-20 gap-4">
        <div className="w-12 h-12 rounded-full border-4 border-gray-200 border-t-[#FF6B6B] animate-spin" />
        <p className="text-gray-600 font-medium">Loading bankroll...</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-8">
      {/* Hero Header */}
      <div className="flex flex-col gap-3">
        <h1 className="text-5xl font-bold bg-gradient-to-r from-[#FF6B6B] via-[#4ECDC4] to-[#45B7D1] bg-clip-text text-transparent">
          Bankroll
        </h1>
        <p className="text-lg text-gray-600">
          Track your bets, manage your stakes, and monitor performance
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <Card padding="md" className="text-center">
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
            Current Bankroll
          </p>
          <p className="text-3xl font-bold text-[#2C3E50]">
            {bankroll != null ? `£${bankroll.toFixed(2)}` : "—"}
          </p>
        </Card>

        <Card padding="md" className="text-center">
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
            Total P&L
          </p>
          <p className={`text-3xl font-bold ${totalPnl >= 0 ? "text-[#4ECDC4]" : "text-[#FF6B6B]"}`}>
            {totalPnl >= 0 ? "+" : ""}£{totalPnl.toFixed(2)}
          </p>
        </Card>

        <Card padding="md" className="text-center">
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
            Win Rate
          </p>
          <p className="text-3xl font-bold text-[#45B7D1]">
            {winRate.toFixed(1)}%
          </p>
        </Card>

        <Card padding="md" className="text-center">
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
            Bets Placed
          </p>
          <p className="text-3xl font-bold text-gray-700">
            {bets.length}
          </p>
        </Card>

        <Card padding="md" className="text-center">
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
            Pending
          </p>
          <p className="text-3xl font-bold text-amber-600">
            {pending.length}
          </p>
        </Card>
      </div>

      {/* Set Bankroll */}
      <Card padding="lg">
        <h2 className="text-xl font-bold text-[#2C3E50] mb-4">Update Bankroll</h2>
        <div className="flex gap-4 items-end">
          <div className="flex-1 max-w-xs">
            <Input
              type="number"
              label="Amount (£)"
              value={newAmount}
              onChange={(e) => setNewAmount(e.target.value)}
              placeholder="e.g. 500"
              fullWidth
            />
          </div>
          <Button onClick={handleSetBankroll} size="md">
            Update
          </Button>
        </div>
      </Card>

      {/* Bets Table */}
      <Card padding="none">
        <div className="px-6 py-4 border-b border-gray-200">
          <h2 className="text-xl font-bold text-[#2C3E50]">Bet History</h2>
        </div>

        {bets.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-12 gap-4">
            <span className="text-6xl">💰</span>
            <p className="text-lg font-medium text-gray-700">No bets yet</p>
            <p className="text-sm text-gray-500 max-w-md text-center">
              Start tracking your bets by placing them through the Top Picks page.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider">
                    Bet ID
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider">
                    Stake
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider">
                    Odds
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider">
                    Potential Win
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider">
                    Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider">
                    P&L
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {bets.map((b) => (
                  <tr key={b.id} className="hover:bg-gray-50 transition-colors">
                    <td className="px-6 py-4 text-sm font-medium text-gray-800">
                      #{b.id}
                    </td>
                    <td className="px-6 py-4 text-sm font-semibold text-gray-800">
                      £{b.stake.toFixed(2)}
                    </td>
                    <td className="px-6 py-4 text-sm font-mono text-gray-700">
                      {b.odds_taken.toFixed(2)}
                    </td>
                    <td className="px-6 py-4 text-sm font-semibold text-[#45B7D1]">
                      £{(b.stake * b.odds_taken).toFixed(2)}
                    </td>
                    <td className="px-6 py-4">
                      <Badge
                        variant={
                          b.outcome === "win" ? "success" :
                          b.outcome === "loss" ? "danger" :
                          b.outcome === "void" ? "neutral" :
                          "warning"
                        }
                      >
                        {b.outcome}
                      </Badge>
                    </td>
                    <td className="px-6 py-4">
                      {b.profit_loss != null ? (
                        <span className={`text-sm font-bold ${b.profit_loss >= 0 ? "text-[#4ECDC4]" : "text-[#FF6B6B]"}`}>
                          {b.profit_loss >= 0 ? "+" : ""}£{b.profit_loss.toFixed(2)}
                        </span>
                      ) : (
                        <span className="text-sm text-gray-400">—</span>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      {b.outcome === "pending" && (
                        <div className="flex gap-2">
                          {(["win", "loss", "void"] as const).map((o) => (
                            <button
                              key={o}
                              onClick={() => handleSettle(b.id, o)}
                              className={`
                                px-3 py-1 rounded-lg text-xs font-medium transition-all
                                ${o === "win" ? "bg-emerald-100 text-emerald-700 hover:bg-emerald-200" :
                                  o === "loss" ? "bg-red-100 text-red-700 hover:bg-red-200" :
                                  "bg-gray-100 text-gray-700 hover:bg-gray-200"}
                              `}
                            >
                              {o}
                            </button>
                          ))}
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Info Box */}
      <Card padding="lg" className="bg-amber-50 border-2 border-amber-200">
        <h3 className="text-lg font-bold text-amber-900 mb-2">⚠️ Responsible Betting</h3>
        <p className="text-sm text-amber-800 leading-relaxed">
          Always bet responsibly. Never stake more than you can afford to lose. SPDR provides decision
          support based on statistical models, but no prediction system guarantees profits. Use Kelly
          fraction sizing and set hard stop-loss limits to manage risk effectively.
        </p>
      </Card>
    </div>
  );
}
