import React, { useEffect, useState } from "react";
import { Award, Ban, CheckCircle2, RefreshCw, Trophy } from "lucide-react";
import { api } from "../api/client";
import type { LeaderboardEntry } from "../types";

export const LeaderboardPage: React.FC = () => {
  const [rows, setRows] = useState<LeaderboardEntry[]>([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.getLeaderboard();
      setRows(res.leaderboard);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const myRow = rows.find((r) => r.is_self);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="stamp-badge text-xs font-bold text-[#D4A359]">LIVE COMPETITION STANDINGS</span>
          <h2 className="font-display text-2xl font-bold text-[#F4EFE4] sm:text-3xl">
            Detective Squad Leaderboard
          </h2>
          <p className="mt-1 text-xs text-[#B8B0A0]">
            Ranked by speed-based points & first-finder bonuses. Faster squads earn more points per clue.
          </p>
        </div>
        <button
          onClick={load}
          className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-4 py-2 text-xs font-medium text-[#F4EFE4] transition hover:border-[#D4A359]/50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {myRow && (
        <div className="dossier-card-crimson rounded-2xl p-4 sm:p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="stamp-badge text-[10px] font-bold text-[#FF8A8E]">YOUR SQUAD STANDING</div>
              <div className="font-display mt-0.5 text-lg font-bold text-white">{myRow.team_name}</div>
            </div>
            <div className="flex items-center gap-4 font-mono-case">
              <div className="text-center">
                <div className="text-[10px] text-[#D4A359]">RANK</div>
                <div className="text-lg font-bold text-white">#{myRow.rank}</div>
              </div>
              <div className="text-center">
                <div className="text-[10px] text-[#D4A359]">CLUES</div>
                <div className="text-lg font-bold text-white">
                  {myRow.completed_clues}/{myRow.total_clues}
                </div>
              </div>
              <div className="rounded-xl border border-[#D4A359]/40 bg-black/40 px-3.5 py-1.5 text-center">
                <div className="text-[10px] text-[#D4A359]">POINTS</div>
                <div className="text-lg font-bold text-[#E8C688]">{myRow.total_points} PTS</div>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="dossier-card overflow-hidden rounded-2xl">
        {rows.length === 0 ? (
          <div className="p-10 text-center text-sm text-[#9E9688]">
            No detective squads have registered yet.
          </div>
        ) : (
          <>
            {/* Mobile Card Layout (< sm) */}
            <div className="divide-y divide-white/10 sm:hidden">
              {rows.map((r) => (
                <div
                  key={r.team_id || `mob-${r.rank}`}
                  className={`space-y-2 p-4 ${r.is_eliminated ? "bg-[#C81D25]/10 opacity-75" : ""}`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono-case text-sm font-bold text-[#D4A359]">
                        #{r.rank}
                      </span>
                      <span className="font-semibold text-[#F4EFE4]">{r.team_name}</span>
                    </div>
                    <span className="inline-flex items-center gap-1 font-mono-case text-sm font-bold text-white">
                      <Award className="h-3.5 w-3.5 text-[#D4A359]" />
                      {r.total_points}
                    </span>
                  </div>
                  {r.members && <div className="text-xs text-[#9E9688]">{r.members}</div>}
                  <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      {r.track_name && (
                        <span
                          className="rounded-full border px-2 py-0.5 font-mono-case text-[10px]"
                          style={{
                            borderColor: `${r.track_color || "#D4A359"}66`,
                            backgroundColor: `${r.track_color || "#D4A359"}1A`,
                            color: "#E8DFCA",
                          }}
                        >
                          {r.track_name}
                        </span>
                      )}
                      <span className="font-mono-case text-[11px] text-[#B8B0A0]">
                        {r.completed_clues}/{r.total_clues} clues
                      </span>
                    </div>
                    {r.is_eliminated ? (
                      <span className="stamp-badge rounded border border-[#C81D25]/60 bg-[#C81D25]/20 px-2 py-0.5 text-[10px] font-bold text-[#FF7A7F]">
                        Eliminated
                      </span>
                    ) : r.solved_final ? (
                      <span className="stamp-badge rounded border border-emerald-500/50 bg-emerald-500/15 px-2 py-0.5 text-[10px] font-bold text-emerald-300">
                        Case Solved
                      </span>
                    ) : (
                      <span className="stamp-badge rounded border border-[#D4A359]/40 bg-[#D4A359]/10 px-2 py-0.5 text-[10px] text-[#E8C688]">
                        Investigating
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>

            {/* Desktop / Tablet Table (sm+) */}
            <div className="hidden overflow-x-auto sm:block">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-white/10 bg-black/40 font-mono-case text-[11px] uppercase tracking-wider text-[#D4A359]">
                <tr>
                  <th className="px-4 py-3.5">Rank</th>
                  <th className="px-4 py-3.5">Squad</th>
                  <th className="px-4 py-3.5">Clues Cleared</th>
                  <th className="px-4 py-3.5">Status</th>
                  <th className="px-4 py-3.5 text-right">Points</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/10">
                {rows.map((r) => (
                  <tr
                    key={r.team_id || `row-${r.rank}`}
                    className={r.is_eliminated ? "bg-[#C81D25]/10 opacity-70" : "hover:bg-white/[0.02]"}
                  >
                    <td className="px-4 py-3.5 font-mono-case font-bold">
                      {r.rank === 1 && !r.is_eliminated ? (
                        <span className="inline-flex items-center gap-1 text-[#F4C430]">
                          <Trophy className="h-4 w-4" /> #1
                        </span>
                      ) : (
                        <span className="text-[#B8B0A0]">#{r.rank}</span>
                      )}
                    </td>
                    <td className="px-4 py-3.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-[#F4EFE4]">{r.team_name}</span>
                        {r.track_name && (
                          <span
                            className="rounded-full border px-2 py-0.5 font-mono-case text-[10px]"
                            style={{
                              borderColor: `${r.track_color || "#D4A359"}66`,
                              backgroundColor: `${r.track_color || "#D4A359"}1A`,
                              color: "#E8DFCA",
                            }}
                          >
                            {r.track_name}
                          </span>
                        )}
                      </div>
                      {r.members && <div className="text-xs text-[#9E9688]">{r.members}</div>}
                    </td>
                    <td className="px-4 py-3.5 font-mono-case text-xs text-[#D4C9B8]">
                      {r.completed_clues} / {r.total_clues}
                    </td>
                    <td className="px-4 py-3.5">
                      {r.is_eliminated ? (
                        <span className="stamp-badge inline-flex items-center gap-1 rounded border border-[#C81D25]/60 bg-[#C81D25]/20 px-2 py-0.5 text-[10px] font-bold text-[#FF7A7F]">
                          <Ban className="h-3 w-3" /> Eliminated
                        </span>
                      ) : r.solved_final ? (
                        <span className="stamp-badge inline-flex items-center gap-1 rounded border border-emerald-500/50 bg-emerald-500/15 px-2 py-0.5 text-[10px] font-bold text-emerald-300">
                          <CheckCircle2 className="h-3 w-3" /> Case Solved
                        </span>
                      ) : (
                        <span className="stamp-badge inline-flex items-center gap-1 rounded border border-[#D4A359]/40 bg-[#D4A359]/10 px-2 py-0.5 text-[10px] text-[#E8C688]">
                          Investigating
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3.5 text-right font-mono-case text-base font-bold text-[#F4EFE4]">
                      <span className="inline-flex items-center gap-1">
                        <Award className="h-4 w-4 text-[#D4A359]" />
                        {r.total_points}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          </>
        )}
      </div>
    </div>
  );
};
