import React, { useEffect, useState } from "react";
import {
  Award,
  Camera,
  CheckCircle2,
  Clock,
  Gavel,
  Lock,
  Play,
  RefreshCw,
  XCircle,
} from "lucide-react";
import { api } from "../api/client";
import type { CaseboardResponse, ClueStatus } from "../types";
import { useAuth } from "../context/AuthContext";
import { ClueWorkspace } from "./ClueWorkspace";
import { FinalAccusationPage } from "./FinalAccusationPage";
import { EliminatedOverlay } from "../components/EliminatedOverlay";

interface Props {
  onOpenLeaderboard: () => void;
}

const STATUS_BADGE: Record<ClueStatus, { label: string; cls: string }> = {
  locked: { label: "CLASSIFIED", cls: "border-white/15 bg-white/5 text-white/40" },
  active: { label: "ACTIVE LEAD", cls: "border-[#C81D25]/60 bg-[#C81D25]/20 text-[#FF8A8E]" },
  awaiting_photo: { label: "PHOTO NEEDED", cls: "border-[#D4A359]/60 bg-[#D4A359]/20 text-[#F4D08C]" },
  pending_review: { label: "PENDING REVIEW", cls: "border-amber-500/60 bg-amber-500/20 text-amber-300" },
  rejected: { label: "PHOTO REJECTED", cls: "border-[#C81D25] bg-[#C81D25]/30 text-[#FFD4D6]" },
  completed: { label: "VERIFIED", cls: "border-emerald-500/50 bg-emerald-500/15 text-emerald-300" },
};

export const TeamDashboard: React.FC<Props> = ({ onOpenLeaderboard }) => {
  const { refreshUser } = useAuth();
  const [board, setBoard] = useState<CaseboardResponse | null>(null);
  const [selectedClueId, setSelectedClueId] = useState<string | null>(null);
  const [showFinal, setShowFinal] = useState(false);
  const [loading, setLoading] = useState(true);

  const loadBoard = async () => {
    try {
      const data = await api.getCaseboard();
      setBoard(data);
      await refreshUser();
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadBoard();
    // Auto-poll every 10s so teams immediately see when an Admin approves their photo proof
    const timer = setInterval(() => {
      api.getCaseboard().then(setBoard).catch(() => {});
    }, 10000);
    return () => clearInterval(timer);
  }, []);

  if (loading || !board) {
    return (
      <div className="py-20 text-center font-mono-case text-sm text-[#D4A359]">
        Unsealing Case Files...
      </div>
    );
  }

  if (board.team.is_eliminated) {
    return (
      <EliminatedOverlay
        teamName={board.team.team_name || board.team.username}
        points={board.team.total_points}
        onViewLeaderboard={onOpenLeaderboard}
      />
    );
  }

  if (board.cases_locked) {
    return (
      <div className="mx-auto mt-8 max-w-xl rounded-2xl border border-[#D4A359]/35 bg-[#12141C]/95 p-7 text-center shadow-2xl sm:p-10">
        <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl border border-[#D4A359]/50 bg-[#D4A359]/10 text-[#D4A359]">
          <Lock className="h-8 w-8" />
        </div>
        <div className="stamp-badge mb-2 inline-block rounded border border-[#D4A359]/50 bg-[#D4A359]/10 px-3 py-1 text-[11px] font-bold text-[#E8C688]">
          CASES SEALED — STANDBY MODE
        </div>
        <h2 className="font-display text-2xl font-extrabold text-white sm:text-3xl">
          {board.event.event_title}
        </h2>
        <p className="mt-3 text-sm leading-relaxed text-[#C8C0B0]">
          Welcome, <strong className="text-white">{board.team.team_name || board.team.username}</strong>! Your
          squad is registered and ready. All case files remain closed until the organizers unlock the main game
          when the event begins.
        </p>

        {board.track && (
          <div className="mt-5 inline-flex items-center gap-2 rounded-xl border border-white/10 bg-black/40 px-4 py-2 text-xs text-[#E8DFCA]">
            <span
              className="h-2.5 w-2.5 rounded-full"
              style={{ backgroundColor: board.track.color || "#C81D25" }}
            />
            <span>Assigned Trail: <strong>{board.track.name}</strong> ({board.total_clues} case files)</span>
          </div>
        )}

        <div className="mt-6 flex flex-col items-center gap-3">
          <button
            onClick={loadBoard}
            className="inline-flex items-center gap-2 rounded-xl bg-[#D4A359] px-5 py-2.5 font-mono-case text-xs font-bold uppercase tracking-wider text-[#090A0F] transition hover:bg-[#E4B870]"
          >
            <RefreshCw className="h-4 w-4" />
            Check If Cases Are Unlocked
          </button>
          <span className="font-mono-case text-[10px] text-[#9E9688]">
            Auto-checking every 10 seconds — your cases will open automatically!
          </span>
        </div>
      </div>
    );
  }

  if (showFinal) {
    return (
      <FinalAccusationPage
        bonusPoints={board.event.final_bonus_points}
        hasSolved={board.has_solved_final}
        finalTwist={board.final_twist || null}
        onBack={() => setShowFinal(false)}
        onRefresh={loadBoard}
      />
    );
  }

  const activeClue = selectedClueId ? board.clues.find((c) => c.id === selectedClueId) : null;
  if (activeClue) {
    return (
      <ClueWorkspace
        clue={activeClue}
        onBack={() => setSelectedClueId(null)}
        onRefresh={loadBoard}
      />
    );
  }

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="dossier-card rounded-2xl p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="stamp-badge text-[11px] font-bold text-[#E5383B]">
                {board.event.is_active ? "INVESTIGATION LIVE" : "INVESTIGATION PAUSED"}
              </span>
              {board.track && (
                <span
                  className="stamp-badge rounded-full border px-2.5 py-0.5 text-[10px] font-bold"
                  style={{
                    borderColor: `${board.track.color}80`,
                    backgroundColor: `${board.track.color}20`,
                    color: "#F4EFE4",
                  }}
                >
                  {board.track.name}
                </span>
              )}
            </div>
            <h1 className="font-display mt-1 text-2xl font-extrabold text-[#F4EFE4] sm:text-3xl">
              {board.event.event_title}
            </h1>
            <p className="mt-1.5 max-w-2xl text-xs text-[#C8C0B0] sm:text-sm">
              {board.event.event_subtitle}
            </p>
          </div>
          <div className="flex items-center gap-3">
            <div className="rounded-xl border border-[#D4A359]/35 bg-[#D4A359]/10 px-4 py-2.5 text-center font-mono-case">
              <div className="text-[10px] uppercase text-[#D4A359]">Squad Score</div>
              <div className="flex items-center justify-center gap-1 text-xl font-bold text-white">
                <Award className="h-5 w-5 text-[#D4A359]" />
                {board.team.total_points}
              </div>
            </div>
            <button
              onClick={loadBoard}
              title="Refresh Caseboard"
              className="rounded-xl border border-white/15 bg-white/5 p-3 text-[#D4A359] transition hover:bg-white/10"
            >
              <RefreshCw className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Progress Bar */}
        <div className="mt-5">
          <div className="mb-1.5 flex justify-between font-mono-case text-[11px] text-[#B8B0A0]">
            <span>INTERCONNECTED EVIDENCE TRAIL</span>
            <span>
              {board.completed_count} / {board.total_clues} CASE FILES VERIFIED
            </span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-white/10">
            <div
              className="h-full bg-gradient-to-r from-[#C81D25] to-[#D4A359] transition-all duration-500"
              style={{
                width: `${board.total_clues ? (board.completed_count / board.total_clues) * 100 : 0}%`,
              }}
            />
          </div>
        </div>
      </div>

      {/* Interconnected Clues Grid */}
      <div className="grid gap-4 md:grid-cols-2">
        {board.clues.map((clue) => {
          const badge = STATUS_BADGE[clue.status];
          const isLocked = clue.status === "locked";

          return (
            <div
              key={clue.id}
              onClick={() => !isLocked && setSelectedClueId(clue.id)}
              className={`rounded-2xl p-5 transition ${
                isLocked
                  ? "cursor-not-allowed border border-white/10 bg-white/[0.02] opacity-60"
                  : "dossier-card cursor-pointer hover:border-[#C81D25]/60 hover:translate-y-[-2px]"
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <span className="font-mono-case text-xs font-bold text-[#D4A359]">
                  {clue.code_name}
                </span>
                <span className={`stamp-badge rounded border px-2 py-0.5 text-[10px] font-bold ${badge.cls}`}>
                  {badge.label}
                </span>
              </div>

              <h3 className="font-display mt-2 text-lg font-bold text-[#F4EFE4]">{clue.title}</h3>
              <p className="mt-1.5 line-clamp-2 text-xs leading-relaxed text-[#B8B0A0]">
                {clue.briefing_text}
              </p>

              <div className="mt-4 flex items-center justify-between border-t border-white/10 pt-3 text-xs">
                <span className="font-mono-case text-[#9E9688]">
                  {clue.status === "completed"
                    ? `Earned +${clue.points_awarded} PTS`
                    : `Up to ${clue.base_points} PTS`}
                </span>
                <span className="inline-flex items-center gap-1.5 font-semibold text-[#E8C688]">
                  {isLocked ? (
                    <>
                      <Lock className="h-3.5 w-3.5" /> Locked
                    </>
                  ) : clue.status === "completed" ? (
                    <>
                      <CheckCircle2 className="h-4 w-4 text-emerald-400" /> View Intel
                    </>
                  ) : clue.status === "pending_review" ? (
                    <>
                      <Clock className="h-4 w-4 text-amber-400" /> Awaiting Admin
                    </>
                  ) : clue.status === "rejected" ? (
                    <>
                      <XCircle className="h-4 w-4 text-[#FF5A5F]" /> Retake Photo
                    </>
                  ) : clue.status === "awaiting_photo" ? (
                    <>
                      <Camera className="h-4 w-4 text-[#D4A359]" /> Upload Proof
                    </>
                  ) : (
                    <>
                      <Play className="h-3.5 w-3.5 text-[#E5383B]" /> Open Case
                    </>
                  )}
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Final Accusation Card */}
      <div
        className={`rounded-2xl p-6 text-center transition ${
          board.final_unlocked
            ? "dossier-card-crimson cursor-pointer hover:border-[#D4A359]"
            : "border border-white/10 bg-white/[0.02] opacity-60"
        }`}
        onClick={() => board.final_unlocked && setShowFinal(true)}
      >
        <Gavel className="mx-auto mb-2 h-8 w-8 text-[#D4A359]" />
        <h3 className="font-display text-xl font-bold text-white">
          {board.has_solved_final
            ? "Final Accusation Solved!"
            : board.final_unlocked
              ? "All Clues Connected — Make Your Final Accusation!"
              : "Final Accusation Locked"}
        </h3>
        <p className="mt-1 text-xs text-[#C8C0B0]">
          {board.final_unlocked
            ? `Click to unmask the killer and claim +${board.event.final_bonus_points} bonus points.`
            : "Complete and verify every interconnected case file above to unlock the Final Accusation."}
        </p>
      </div>
    </div>
  );
};
