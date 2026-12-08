import React, { useEffect, useState } from "react";
import { Award, CheckCircle2, Ban, RefreshCw, Users, Route } from "lucide-react";
import { api } from "../api/client";
import type { SquadDirectoryEntry } from "../types";

export const SquadsPage: React.FC = () => {
  const [squads, setSquads] = useState<SquadDirectoryEntry[]>([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.getSquads();
      setSquads(res.squads);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const mySquad = squads.find((s) => s.is_self);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="stamp-badge text-xs font-bold text-[#D4A359]">REGISTERED DETECTIVE TEAMS</span>
          <h2 className="font-display text-2xl font-bold text-[#F4EFE4] sm:text-3xl">
            All Participating Squads ({squads.length})
          </h2>
          <p className="mt-1 text-xs text-[#B8B0A0]">
            Every squad competing across the 5 campus investigation routes.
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

      {mySquad && (
        <div className="dossier-card-crimson rounded-2xl p-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="stamp-badge text-[10px] font-bold text-[#FF8A8E]">YOUR SQUAD DOSSIER</div>
              <h3 className="font-display mt-1 text-xl font-bold text-white">{mySquad.team_name}</h3>
              {mySquad.members && (
                <p className="mt-1 text-xs text-[#E8DFCA]">Agents: {mySquad.members}</p>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-4 font-mono-case">
              <div className="rounded-xl border border-[#D4A359]/40 bg-black/40 px-4 py-2 text-center">
                <div className="text-[10px] text-[#D4A359]">RANK</div>
                <div className="text-lg font-bold text-white">#{mySquad.rank}</div>
              </div>
              <div className="rounded-xl border border-[#D4A359]/40 bg-black/40 px-4 py-2 text-center">
                <div className="text-[10px] text-[#D4A359]">POINTS</div>
                <div className="text-lg font-bold text-white">{mySquad.total_points}</div>
              </div>
              <div className="rounded-xl border border-[#D4A359]/40 bg-black/40 px-4 py-2 text-center">
                <div className="text-[10px] text-[#D4A359]">CLUES</div>
                <div className="text-lg font-bold text-white">
                  {mySquad.completed_clues}/{mySquad.total_clues}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {squads.length === 0 ? (
        <div className="dossier-card rounded-2xl p-10 text-center text-sm text-[#9E9688]">
          No squads registered yet.
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {squads.map((sq, idx) => (
            <div
              key={`${sq.team_name}-${idx}`}
              className={`rounded-2xl p-5 transition ${
                sq.is_self
                  ? "dossier-card border-[#D4A359]/60 bg-[#1B1714]/90"
                  : sq.is_eliminated
                    ? "border border-[#C81D25]/35 bg-[#C81D25]/5 opacity-75"
                    : "dossier-card hover:border-[#D4A359]/40"
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="font-mono-case text-xs font-bold text-[#D4A359]">#{sq.rank}</span>
                  {sq.is_self && (
                    <span className="rounded bg-[#D4A359]/20 px-2 py-0.5 font-mono-case text-[10px] font-bold text-[#F4D08C]">
                      YOU
                    </span>
                  )}
                </div>
                {sq.is_eliminated ? (
                  <span className="inline-flex items-center gap-1 rounded border border-[#C81D25]/50 bg-[#C81D25]/15 px-2 py-0.5 font-mono-case text-[10px] text-[#FF8A8E]">
                    <Ban className="h-3 w-3" /> Eliminated
                  </span>
                ) : sq.solved_final ? (
                  <span className="inline-flex items-center gap-1 rounded border border-emerald-500/40 bg-emerald-500/15 px-2 py-0.5 font-mono-case text-[10px] text-emerald-300">
                    <CheckCircle2 className="h-3 w-3" /> Solved
                  </span>
                ) : (
                  <span className="rounded border border-white/15 bg-white/5 px-2 py-0.5 font-mono-case text-[10px] text-[#D4C9B8]">
                    Active
                  </span>
                )}
              </div>

              <h3 className="font-display mt-2 text-lg font-bold text-[#F4EFE4]">{sq.team_name}</h3>

              <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-[#B8B0A0]">
                <span className="inline-flex items-center gap-1">
                  <Users className="h-3.5 w-3.5 text-[#D4A359]" />
                  {sq.member_count} {sq.member_count === 1 ? "member" : "members"}
                </span>
                {sq.track_name && (
                  <span
                    className="inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono-case text-[10px]"
                    style={{
                      borderColor: `${sq.track_color || "#D4A359"}66`,
                      backgroundColor: `${sq.track_color || "#D4A359"}1A`,
                      color: "#E8DFCA",
                    }}
                  >
                    <Route className="h-3 w-3" />
                    {sq.track_name}
                  </span>
                )}
              </div>

              <div className="mt-4 flex items-center justify-between border-t border-white/10 pt-3 font-mono-case text-xs">
                <span className="text-[#9E9688]">
                  Clues: <strong className="text-[#F4EFE4]">{sq.completed_clues}/{sq.total_clues}</strong>
                </span>
                <span className="inline-flex items-center gap-1 font-bold text-[#E8C688]">
                  <Award className="h-3.5 w-3.5 text-[#D4A359]" />
                  {sq.total_points} PTS
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
