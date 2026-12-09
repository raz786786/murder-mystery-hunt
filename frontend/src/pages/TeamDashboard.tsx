import React, { useEffect, useState } from "react";
import {
  Camera,
  CheckCircle2,
  ChevronRight,
  Clock,
  FolderOpen,
  Gavel,
  Info,
  KeyRound,
  Lock,
  RefreshCw,
  Route,
  Search,
  Trophy,
  Users,
  XCircle,
} from "lucide-react";
import { api } from "../api/client";
import type { CaseboardResponse, ClueStatus } from "../types";
import { useAuth } from "../context/AuthContext";
import { ClueWorkspace } from "./ClueWorkspace";
import { FinalAccusationPage } from "./FinalAccusationPage";
import { EliminatedOverlay } from "../components/EliminatedOverlay";

interface Props {
  openActiveSignal?: number;
  openBoardSignal?: number;
  onOpenLeaderboard: () => void;
}

const STATUS_BADGE: Record<ClueStatus, { label: string; cls: string }> = {
  locked: { label: "CLASSIFIED", cls: "border-white/15 bg-black/50 text-white/50" },
  active: { label: "ACTIVE LEAD", cls: "border-[#E5383B]/80 bg-[#C81D25] text-white" },
  awaiting_photo: { label: "PHOTO NEEDED", cls: "border-[#D4A359]/80 bg-[#D4A359]/25 text-[#F4D08C]" },
  pending_review: { label: "PENDING REVIEW", cls: "border-amber-500/70 bg-amber-500/20 text-amber-300" },
  rejected: { label: "RETAKE PHOTO", cls: "border-[#C81D25] bg-[#C81D25]/35 text-[#FFD4D6]" },
  completed: { label: "VERIFIED", cls: "border-emerald-500/60 bg-emerald-500/20 text-emerald-300" },
};

export const TeamDashboard: React.FC<Props> = ({
  openActiveSignal = 0,
  openBoardSignal = 0,
  onOpenLeaderboard,
}) => {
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
    const timer = setInterval(() => {
      api.getCaseboard().then(setBoard).catch(() => {});
    }, 10000);
    return () => clearInterval(timer);
  }, []);

  // When user clicks "Caseboard" tab in Navbar, return from clue/final view to Caseboard
  useEffect(() => {
    if (!openBoardSignal) return;
    setSelectedClueId(null);
    setShowFinal(false);
  }, [openBoardSignal]);

  // When user clicks "Investigation" tab in Navbar, jump into current active lead
  useEffect(() => {
    if (!openActiveSignal || !board || board.cases_locked) return;
    setShowFinal(false);
    const currentLead =
      board.clues.find((c) => c.status !== "locked" && c.status !== "completed") ||
      board.clues[board.clues.length - 1];
    if (currentLead && currentLead.status !== "locked") {
      setSelectedClueId(currentLead.id);
    }
  }, [openActiveSignal]);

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
            <span>
              Assigned Route: <strong>{board.track.name}</strong> ({board.total_clues} case files)
            </span>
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
        allFragments={board.all_evidence_fragments || []}
        finalClue={board.final_convergence_clue || null}
        suspectProfiles={board.suspect_profiles || []}
        eventSubtitle={board.event.event_subtitle}
        routeClues={board.clues}
        onBack={() => setShowFinal(false)}
        onRefresh={loadBoard}
      />
    );
  }

  const activeIdx = selectedClueId ? board.clues.findIndex((c) => c.id === selectedClueId) : -1;
  const activeClue = activeIdx >= 0 ? board.clues[activeIdx] : null;
  if (activeClue) {
    const nextClue = activeIdx + 1 < board.clues.length ? board.clues[activeIdx + 1] : null;
    const isLast = activeIdx === board.clues.length - 1;
    return (
      <ClueWorkspace
        clue={activeClue}
        nextClueId={nextClue ? nextClue.id : null}
        isLastClue={isLast}
        onBack={() => setSelectedClueId(null)}
        onNextClue={(nextId) => setSelectedClueId(nextId)}
        onOpenFinal={() => {
          setSelectedClueId(null);
          setShowFinal(true);
        }}
        onRefresh={loadBoard}
      />
    );
  }

  const memberCount = (board.team.members || "")
    .split(",")
    .map((m) => m.trim())
    .filter(Boolean).length || 1;
  const progressPct = board.total_clues
    ? Math.round((board.completed_count / board.total_clues) * 100)
    : 0;
  const routeBadge = board.track?.name?.split("—")[0]?.trim() || "ROUTE";

  return (
    <div className="space-y-6">
      {/* Case Briefing Intro Banner */}
      <div className="dossier-card rounded-2xl p-5 sm:p-6">
        <div className="flex flex-wrap items-center gap-2">
          <span className="stamp-badge text-[10px] font-bold text-[#E5383B]">
            CASE BRIEFING • {board.event.is_active ? "LIVE INVESTIGATION" : "STANDBY"}
          </span>
          {board.track && (
            <span
              className="rounded-full border px-2.5 py-0.5 font-mono-case text-[10px] font-bold text-[#F4EFE4]"
              style={{
                borderColor: `${board.track.color || "#C81D25"}80`,
                backgroundColor: `${board.track.color || "#C81D25"}20`,
              }}
            >
              {board.track.name}
            </span>
          )}
        </div>
        <h1 className="font-display mt-1.5 text-2xl font-extrabold tracking-wide text-[#F4EFE4] sm:text-3xl">
          {board.event.event_title}
        </h1>
        <p className="mt-1.5 max-w-4xl text-xs leading-relaxed text-[#D4C9B8] sm:text-sm">
          {board.event.event_subtitle}
        </p>
      </div>

      {/* 4-Card HUD Summary Strip (Matches Caseboard Mockup) */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {/* Card 1: Your Squad */}
        <div className="rounded-xl border border-[#D4A359]/30 bg-gradient-to-br from-[#161822] to-[#0E1017] p-4 shadow-lg">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl border border-[#D4A359]/40 bg-[#C81D25]/15 text-[#D4A359]">
              <Users className="h-6 w-6" />
            </div>
            <div className="min-w-0">
              <div className="font-mono-case text-[10px] font-bold uppercase tracking-widest text-[#D4A359]">
                YOUR SQUAD
              </div>
              <div className="font-display truncate text-base font-extrabold text-white">
                {board.team.team_name || board.team.username}
              </div>
              <div className="font-mono-case text-[10px] text-[#9E9688]">
                {memberCount} {memberCount === 1 ? "MEMBER" : "MEMBERS"}
              </div>
            </div>
          </div>
        </div>

        {/* Card 2: Assigned Route */}
        <div className="rounded-xl border border-[#D4A359]/30 bg-gradient-to-br from-[#161822] to-[#0E1017] p-4 shadow-lg">
          <div className="flex items-center justify-between gap-2">
            <div>
              <div className="font-mono-case text-[10px] font-bold uppercase tracking-widest text-[#D4A359]">
                ASSIGNED ROUTE
              </div>
              <div
                className="mt-1.5 inline-flex items-center gap-1.5 rounded-lg border px-3 py-1 font-display text-sm font-bold text-white"
                style={{
                  borderColor: `${board.track?.color || "#C81D25"}90`,
                  backgroundColor: `${board.track?.color || "#C81D25"}25`,
                }}
              >
                <Route className="h-3.5 w-3.5" />
                {routeBadge}
              </div>
            </div>
            <div className="text-right font-mono-case text-[10px] text-[#9E9688]">
              {board.total_clues} STAGES
            </div>
          </div>
        </div>

        {/* Card 3: Squad Points */}
        <div className="rounded-xl border border-[#D4A359]/30 bg-gradient-to-br from-[#161822] to-[#0E1017] p-4 shadow-lg">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl border border-[#D4A359]/40 bg-[#D4A359]/10 text-[#F4C430]">
              <Trophy className="h-6 w-6" />
            </div>
            <div>
              <div className="font-mono-case text-[10px] font-bold uppercase tracking-widest text-[#D4A359]">
                SQUAD POINTS
              </div>
              <div className="font-display text-2xl font-extrabold text-white">
                {board.team.total_points}{" "}
                <span className="font-mono-case text-xs font-bold text-[#D4A359]">PTS</span>
              </div>
            </div>
          </div>
        </div>

        {/* Card 4: Investigation Progress */}
        <div className="rounded-xl border border-[#D4A359]/30 bg-gradient-to-br from-[#161822] to-[#0E1017] p-4 shadow-lg">
          <div className="flex items-center justify-between font-mono-case text-[10px] font-bold uppercase tracking-widest text-[#D4A359]">
            <span>INVESTIGATION PROGRESS</span>
            <span className="text-white">
              {board.completed_count} / {board.total_clues}
            </span>
          </div>
          <div className="mt-2.5 grid grid-cols-5 gap-1.5">
            {Array.from({ length: Math.max(board.total_clues, 1) }).map((_, i) => {
              const filled = i < board.completed_count;
              return (
                <div
                  key={i}
                  className={`h-3 rounded-sm border transition-all ${
                    filled
                      ? "border-[#FF6B70] bg-gradient-to-r from-[#C81D25] to-[#E5383B] shadow-[0_0_8px_rgba(229,56,59,0.6)]"
                      : "border-white/15 bg-black/50"
                  }`}
                />
              );
            })}
          </div>
          <div className="mt-2 text-center font-mono-case text-[10px] text-[#B8B0A0]">
            {progressPct}% COMPLETE
          </div>
        </div>
      </div>

      {/* Caseboard Section Header Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#D4A359]/30 bg-[#12141C]/90 px-4 py-3">
        <div className="flex items-center gap-2.5">
          <FolderOpen className="h-5 w-5 text-[#D4A359]" />
          <h2 className="font-display text-base font-extrabold tracking-wider text-[#F4EFE4] sm:text-lg">
            INVESTIGATION CASEBOARD
          </h2>
          <span className="hidden rounded-full border border-[#C81D25]/40 bg-[#C81D25]/15 px-2.5 py-0.5 font-mono-case text-[10px] text-[#FF8A8E] sm:inline">
            {board.event.event_title}
          </span>
        </div>
        <div className="flex items-center gap-3">
          <span className="hidden items-center gap-1.5 font-mono-case text-[11px] text-[#9E9688] md:inline-flex">
            <Info className="h-3.5 w-3.5 text-[#D4A359]" />
            CASE FILES OVERVIEW
          </span>
          <button
            onClick={loadBoard}
            title="Refresh Caseboard"
            className="inline-flex items-center gap-1.5 rounded-lg border border-white/15 bg-white/5 px-3 py-1.5 font-mono-case text-[11px] text-[#D4A359] transition hover:bg-white/10"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Sync
          </button>
        </div>
      </div>

      {/* Horizontal Red-String Connected Caseboard */}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
        {board.clues.map((clue, idx) => {
          const badge = STATUS_BADGE[clue.status];
          const isLocked = clue.status === "locked";
          const isActiveLead =
            clue.status === "active" ||
            clue.status === "awaiting_photo" ||
            clue.status === "pending_review" ||
            clue.status === "rejected";
          const isCompleted = clue.status === "completed";

          return (
            <div key={clue.id} className="relative flex flex-col">
              {/* Red-string connector dot on desktop */}
              {idx < board.clues.length - 1 && (
                <div className="pointer-events-none absolute -right-4 top-1/2 z-10 hidden h-0.5 w-4 -translate-y-1/2 bg-[#E5383B]/80 xl:flex items-center justify-center">
                  <span className="h-2 w-2 rounded-full bg-[#FF4D52] shadow-[0_0_8px_#E5383B]" />
                </div>
              )}

              <div
                onClick={() => !isLocked && setSelectedClueId(clue.id)}
                className={`flex h-full flex-col justify-between rounded-2xl p-4 transition ${
                  isLocked
                    ? "cursor-not-allowed border border-white/10 bg-[#0D0F16]/90 opacity-75"
                    : isActiveLead
                      ? "cursor-pointer border-2 border-[#D4A359] bg-gradient-to-b from-[#231217] to-[#12141C] shadow-[0_0_24px_rgba(200,29,37,0.35)] hover:-translate-y-1"
                      : "cursor-pointer border border-emerald-500/45 bg-gradient-to-b from-[#111D19] to-[#11131B] hover:-translate-y-0.5"
                }`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono-case text-xs font-extrabold tracking-wider text-[#F4EFE4]">
                      {clue.code_name}
                    </span>
                    <span
                      className={`stamp-badge rounded px-2 py-0.5 text-[9px] font-bold ${badge.cls}`}
                    >
                      {badge.label}
                    </span>
                  </div>

                  {/* Thumbnail / Lock Visual */}
                  <div
                    className={`mt-3 flex h-24 items-center justify-center rounded-xl border ${
                      isLocked
                        ? "border-white/10 bg-black/50"
                        : isCompleted
                          ? "border-emerald-500/30 bg-emerald-950/30"
                          : "border-[#D4A359]/35 bg-gradient-to-br from-[#2E1318] to-[#161822]"
                    }`}
                  >
                    {isLocked ? (
                      <Lock className="h-8 w-8 text-[#D4A359]/80" />
                    ) : isCompleted ? (
                      <CheckCircle2 className="h-9 w-9 text-emerald-400" />
                    ) : clue.status === "pending_review" ? (
                      <Clock className="h-9 w-9 text-amber-300" />
                    ) : clue.status === "rejected" ? (
                      <XCircle className="h-9 w-9 text-[#FF6B70]" />
                    ) : clue.status === "awaiting_photo" ? (
                      <Camera className="h-9 w-9 text-[#F4D08C]" />
                    ) : (
                      <Search className="h-9 w-9 text-[#E8C688]" />
                    )}
                  </div>

                  <h3 className="font-display mt-3 text-base font-extrabold leading-snug text-[#F4EFE4]">
                    {clue.title}
                  </h3>
                  <p className="mt-1.5 line-clamp-3 text-xs leading-relaxed text-[#B8B0A0]">
                    {clue.briefing_text}
                  </p>
                </div>

                <div className="mt-4 flex items-center justify-between gap-2 border-t border-white/10 pt-3">
                  <span className="inline-flex items-center gap-1 font-mono-case text-[11px] text-[#E8C688]">
                    <Trophy className="h-3.5 w-3.5 text-[#D4A359]" />
                    {isCompleted ? `+${clue.points_awarded} PTS` : `Up to ${clue.base_points + 100} PTS`}
                  </span>

                  {!isLocked && (
                    <span
                      className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 font-mono-case text-[11px] font-bold ${
                        isActiveLead
                          ? "bg-[#C81D25] text-white"
                          : "border border-emerald-500/40 bg-emerald-500/15 text-emerald-300"
                      }`}
                    >
                      {isCompleted ? "Review" : "Open Case"}
                      <ChevronRight className="h-3.5 w-3.5" />
                    </span>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Collected Evidence Fragments */}
      {board.collected_fragments && board.collected_fragments.length > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#D4A359]/40 bg-[#D4A359]/10 px-5 py-3">
          <div className="flex items-center gap-2 font-mono-case text-xs font-bold uppercase text-[#E8C688]">
            <KeyRound className="h-4 w-4 text-[#D4A359]" />
            Recovered Evidence Fragments:
          </div>
          <div className="flex flex-wrap gap-2">
            {board.collected_fragments.map((frag, idx) => (
              <span
                key={idx}
                className="rounded-lg border border-[#D4A359] bg-black/60 px-3 py-1 font-mono-case text-xs font-extrabold tracking-widest text-white"
              >
                {frag}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Bottom Parchment Investigation Note + Final Accusation */}
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="flex items-center gap-3 rounded-xl border border-[#D4A359]/50 bg-[#D7BC8D] px-5 py-3.5 text-[#221912] shadow-lg lg:col-span-2">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-[#221912]/25 bg-[#221912]/10">
            <Search className="h-4 w-4 text-[#221912]" />
          </div>
          <div className="text-xs leading-relaxed">
            <span className="font-display mr-2 font-extrabold uppercase tracking-wider">
              INVESTIGATION NOTE
            </span>
            Complete each case file in order to uncover the next lead, earn speed & first-finder bonuses,
            and move closer to the truth.
          </div>
        </div>

        <button
          disabled={!board.final_unlocked}
          onClick={() => board.final_unlocked && setShowFinal(true)}
          className={`flex items-center justify-between gap-3 rounded-xl px-5 py-3.5 text-left transition ${
            board.final_unlocked
              ? "dossier-card-crimson cursor-pointer border-[#D4A359] hover:brightness-110"
              : "cursor-not-allowed border border-white/10 bg-white/[0.02] opacity-60"
          }`}
        >
          <div className="flex items-center gap-3">
            <Gavel className="h-6 w-6 shrink-0 text-[#D4A359]" />
            <div>
              <div className="font-display text-sm font-bold text-white">
                {board.has_solved_final
                  ? "Final Accusation Solved!"
                  : board.final_unlocked
                    ? "Submit Final Accusation"
                    : "Final Accusation Locked"}
              </div>
              <div className="text-[11px] text-[#C8C0B0]">
                {board.final_unlocked
                  ? `Claim +${board.event.final_bonus_points} bonus PTS`
                  : "Verify all 5 clues to unlock"}
              </div>
            </div>
          </div>
          {board.final_unlocked && <ChevronRight className="h-5 w-5 text-[#D4A359]" />}
        </button>
      </div>
    </div>
  );
};
