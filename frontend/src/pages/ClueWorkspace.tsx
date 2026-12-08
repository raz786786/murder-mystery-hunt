import React, { useEffect, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Clock,
  Gavel,
  KeyRound,
  Lightbulb,
  Lock,
  MapPin,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { api } from "../api/client";
import type { CaseClue } from "../types";
import { MinigameTrivia } from "../components/MinigameTrivia";
import { MinigamePhotoMatch } from "../components/MinigamePhotoMatch";
import { MinigamePinCode } from "../components/MinigamePinCode";
import { PhotoProofUploader } from "../components/PhotoProofUploader";

interface Props {
  clue: CaseClue;
  nextClueId?: string | null;
  isLastClue?: boolean;
  onBack: () => void;
  onNextClue?: (nextId: string) => void;
  onOpenFinal?: () => void;
  onRefresh: () => Promise<void>;
}

function formatDuration(totalSec: number): string {
  const mins = Math.floor(totalSec / 60);
  const secs = Math.max(0, totalSec % 60);
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

export const ClueWorkspace: React.FC<Props> = ({
  clue,
  nextClueId,
  isLastClue,
  onBack,
  onNextClue,
  onOpenFinal,
  onRefresh,
}) => {
  const [submitting, setSubmitting] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [gateAnswers, setGateAnswers] = useState<Record<string, number>>({});
  const [gateSubmitting, setGateSubmitting] = useState(false);
  const [gateLockUntilMs, setGateLockUntilMs] = useState<number>(0);
  const [penaltyLeft, setPenaltyLeft] = useState(0);
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [elapsedSec, setElapsedSec] = useState(0);

  const isGatePassed = clue.gate_passed !== false;
  const isSolved = Boolean(clue.minigame_solved_at);
  const isCompleted = clue.status === "completed";

  useEffect(() => {
    setGateAnswers({});
    setFeedback(null);
    if (clue.gate_locked_until) {
      setGateLockUntilMs(new Date(clue.gate_locked_until).getTime());
    } else {
      setGateLockUntilMs(0);
    }
  }, [clue.id, clue.gate_locked_until]);

  useEffect(() => {
    const updatePenalty = () => {
      if (!gateLockUntilMs) {
        setPenaltyLeft(0);
        return;
      }
      const rem = Math.max(0, Math.ceil((gateLockUntilMs - Date.now()) / 1000));
      setPenaltyLeft(rem);
    };
    updatePenalty();
    if (!gateLockUntilMs) return;
    const id = setInterval(updatePenalty, 250);
    return () => clearInterval(id);
  }, [gateLockUntilMs]);

  const handleGateSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (penaltyLeft > 0) return;
    setGateSubmitting(true);
    setFeedback(null);
    try {
      const res = await api.submitGate(clue.id, gateAnswers);
      if (res.passed) {
        setFeedback({ type: "success", text: res.message });
        await onRefresh();
      } else {
        if (res.gate_locked_until) {
          setGateLockUntilMs(new Date(res.gate_locked_until).getTime());
        } else if (res.penalty_seconds) {
          setGateLockUntilMs(Date.now() + Number(res.penalty_seconds) * 1000);
        }
        setFeedback({ type: "error", text: res.message });
      }
    } catch (err: any) {
      setFeedback({ type: "error", text: err.message || "Clearance check failed." });
    } finally {
      setGateSubmitting(false);
    }
  };

  useEffect(() => {
    if (!clue.unlocked_at) {
      setElapsedSec(0);
      return;
    }
    const startMs = new Date(clue.unlocked_at).getTime();
    const endMs = clue.completed_at ? new Date(clue.completed_at).getTime() : null;
    const tick = () => {
      const refMs = endMs ?? Date.now();
      setElapsedSec(Math.max(0, Math.floor((refMs - startMs) / 1000)));
    };
    tick();
    if (endMs) return;
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [clue.id, clue.unlocked_at, clue.completed_at]);

  const handleMinigameSubmit = async (payload: {
    answers?: Record<string, number>;
    selected_ids?: string[];
    pin?: string;
  }) => {
    setSubmitting(true);
    setFeedback(null);
    try {
      const res = await api.submitMinigame(clue.id, payload);
      if (res.passed) {
        setFeedback({ type: "success", text: res.message });
        await onRefresh();
      } else {
        setFeedback({ type: "error", text: res.message });
      }
    } catch (err: any) {
      setFeedback({ type: "error", text: err.message || "Submission failed." });
    } finally {
      setSubmitting(false);
    }
  };

  const handlePhotoUpload = async (file: File, caption: string) => {
    setUploading(true);
    setFeedback(null);
    try {
      const res = await api.uploadPhotoProof(clue.id, file, caption);
      setFeedback({ type: "success", text: res.message });
      await onRefresh();
    } catch (err: any) {
      setFeedback({ type: "error", text: err.message || "Photo upload failed." });
    } finally {
      setUploading(false);
    }
  };

  const hint1Remaining = clue.has_hint_1 && !clue.hint_1 ? Math.max(0, 180 - elapsedSec) : 0;
  const hint2Remaining = clue.has_hint_2 && !clue.hint_2 ? Math.max(0, 360 - elapsedSec) : 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          onClick={onBack}
          className="inline-flex items-center gap-2 text-xs font-medium text-[#D4A359] transition hover:text-[#F4EFE4]"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Evidence Caseboard
        </button>

        <div className="inline-flex items-center gap-2 rounded-lg border border-[#D4A359]/30 bg-black/40 px-3 py-1.5 font-mono-case text-xs text-[#E8C688]">
          <Clock className="h-3.5 w-3.5 text-[#E5383B]" />
          <span>{isCompleted ? "Cleared in" : "Speed Timer"}:</span>
          <strong className="text-white">{formatDuration(elapsedSec)}</strong>
        </div>
      </div>

      <div className="dossier-card rounded-2xl p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 pb-4">
          <div>
            <span className="stamp-badge text-xs font-bold text-[#E5383B]">{clue.code_name}</span>
            <h2 className="font-display mt-1 text-2xl font-bold text-[#F4EFE4] sm:text-3xl">
              {clue.title}
            </h2>
          </div>
          <div className="rounded-xl border border-[#D4A359]/30 bg-[#D4A359]/10 px-3.5 py-2 text-right font-mono-case">
            <div className="text-[10px] uppercase text-[#D4A359]">Max Speed + 1st Finder</div>
            <div className="text-sm font-bold text-[#F4EFE4]">Up to {clue.base_points + 100} PTS</div>
          </div>
        </div>

        <p className="mt-5 text-sm leading-relaxed text-[#DDD5C7]">{clue.briefing_text}</p>

        {/* Pre-Clue General Knowledge / Famous Personality Gate */}
        {!isGatePassed && clue.gate_questions && clue.gate_questions.length > 0 ? (
          <form onSubmit={handleGateSubmit} className="mt-6 space-y-5">
            <div className="rounded-xl border border-[#D4A359]/40 bg-[#D4A359]/10 px-4 py-3 text-xs text-[#E8C688]">
              <strong>PRE-CLUE CLEARANCE CHECK:</strong> Answer both quick General Knowledge questions
              correctly to open this case file. Wrong answers trigger a{" "}
              <strong>{clue.gate_penalty_seconds ?? 5}-second</strong> cooldown penalty.
            </div>

            {feedback && (
              <div
                className={`rounded-xl border px-4 py-3 text-xs font-medium ${
                  feedback.type === "success"
                    ? "border-emerald-500/50 bg-emerald-500/15 text-emerald-200"
                    : "border-[#C81D25]/60 bg-[#C81D25]/15 text-[#FFD4D6]"
                }`}
              >
                {feedback.text}
              </div>
            )}

            {penaltyLeft > 0 && (
              <div className="flex items-center justify-between rounded-xl border border-[#C81D25] bg-[#C81D25]/20 px-4 py-3 font-mono-case text-xs font-bold text-[#FFD4D6]">
                <span>PENALTY COOLDOWN ACTIVE — PLEASE WAIT</span>
                <span className="rounded bg-black/50 px-2.5 py-1 text-sm text-white">{penaltyLeft}s</span>
              </div>
            )}

            <div className="space-y-4">
              {clue.gate_questions.map((gq, qIdx) => (
                <div
                  key={gq.id}
                  className="rounded-xl border border-white/10 bg-black/40 p-4 space-y-3"
                >
                  <div className="font-mono-case text-[10px] font-bold uppercase tracking-wider text-[#D4A359]">
                    Question {qIdx + 1} • {gq.kind === "photo" ? "Famous Personality" : "Engineering & GK"}
                  </div>
                  <div className="text-sm font-semibold text-white">{gq.question}</div>
                  {gq.image_url && (
                    <div className="overflow-hidden rounded-xl border border-[#D4A359]/30 bg-black/60 max-w-xs">
                      <img
                        src={gq.image_url}
                        alt="Famous personality"
                        className="h-48 w-full object-cover object-top"
                      />
                    </div>
                  )}
                  <div className="grid gap-2 sm:grid-cols-2">
                    {gq.options.map((opt, optIdx) => {
                      const selected = gateAnswers[gq.id] === optIdx;
                      return (
                        <button
                          key={optIdx}
                          type="button"
                          onClick={() => setGateAnswers((prev) => ({ ...prev, [gq.id]: optIdx }))}
                          className={`rounded-lg border px-3 py-2.5 text-left text-xs font-medium transition ${
                            selected
                              ? "border-[#D4A359] bg-[#D4A359]/20 text-white"
                              : "border-white/10 bg-white/[0.03] text-[#C8C0B0] hover:border-white/30 hover:text-white"
                          }`}
                        >
                          {opt}
                        </button>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>

            <button
              type="submit"
              disabled={
                gateSubmitting ||
                penaltyLeft > 0 ||
                Object.keys(gateAnswers).length < clue.gate_questions.length
              }
              className="w-full rounded-xl bg-gradient-to-r from-[#C81D25] to-[#E5383B] py-3 font-mono-case text-xs font-bold uppercase tracking-wider text-white shadow-lg transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {penaltyLeft > 0
                ? `Retry Locked (${penaltyLeft}s)...`
                : gateSubmitting
                  ? "Verifying..."
                  : "Unlock Case File"}
            </button>
          </form>
        ) : (
          <>
        {/* Timed Hints Section */}
        {(clue.has_hint_1 || clue.has_hint_2) && (
          <div className="mt-5 grid gap-3 sm:grid-cols-2">
            {clue.has_hint_1 && (
              <div className="rounded-xl border border-[#D4A359]/25 bg-black/35 p-3.5 text-xs">
                <div className="mb-1 flex items-center justify-between font-mono-case text-[10px] font-bold uppercase text-[#D4A359]">
                  <span className="inline-flex items-center gap-1.5">
                    <Lightbulb className="h-3.5 w-3.5" /> Field Hint 1 (3 min)
                  </span>
                  {!clue.hint_1 && (
                    <span className="inline-flex items-center gap-1 text-[#9E9688]">
                      <Lock className="h-3 w-3" /> {formatDuration(hint1Remaining)}
                    </span>
                  )}
                </div>
                <p className={clue.hint_1 ? "text-[#F4EFE4]" : "italic text-[#8E867A]"}>
                  {clue.hint_1 || "Unlocks automatically after 3 minutes if your squad needs a push."}
                </p>
              </div>
            )}

            {clue.has_hint_2 && (
              <div className="rounded-xl border border-[#D4A359]/25 bg-black/35 p-3.5 text-xs">
                <div className="mb-1 flex items-center justify-between font-mono-case text-[10px] font-bold uppercase text-[#D4A359]">
                  <span className="inline-flex items-center gap-1.5">
                    <Lightbulb className="h-3.5 w-3.5" /> Field Hint 2 (6 min)
                  </span>
                  {!clue.hint_2 && (
                    <span className="inline-flex items-center gap-1 text-[#9E9688]">
                      <Lock className="h-3 w-3" /> {formatDuration(hint2Remaining)}
                    </span>
                  )}
                </div>
                <p className={clue.hint_2 ? "text-[#F4EFE4]" : "italic text-[#8E867A]"}>
                  {clue.hint_2 || "Unlocks automatically after 6 minutes."}
                </p>
              </div>
            )}
          </div>
        )}

        {feedback && (
          <div
            className={`mt-5 rounded-xl border px-4 py-3 text-xs font-medium ${
              feedback.type === "success"
                ? "border-emerald-500/50 bg-emerald-500/15 text-emerald-200"
                : "border-[#C81D25]/60 bg-[#C81D25]/15 text-[#FFD4D6]"
            }`}
          >
            {feedback.text}
          </div>
        )}

        {/* Phase 1: Minigame */}
        {!isSolved && clue.minigame && (
          <div className="mt-6">
            {clue.minigame.type === "trivia" && (
              <MinigameTrivia
                minigame={clue.minigame}
                submitting={submitting}
                onSubmit={(answers) => handleMinigameSubmit({ answers })}
              />
            )}
            {clue.minigame.type === "photo_match" && (
              <MinigamePhotoMatch
                minigame={clue.minigame}
                submitting={submitting}
                onSubmit={(selected_ids) => handleMinigameSubmit({ selected_ids })}
              />
            )}
            {clue.minigame.type === "pin_code" && (
              <MinigamePinCode
                minigame={clue.minigame}
                facultyHint={clue.faculty_contact_hint}
                submitting={submitting}
                onSubmit={(pin) => handleMinigameSubmit({ pin })}
              />
            )}
          </div>
        )}

        {/* Phase 2: Revealed Clue & Photo Proof */}
        {isSolved && (
          <div className="mt-6 space-y-6">
            <div className="dossier-card-crimson rounded-xl p-5">
              <div className="mb-2 flex items-center gap-2 font-mono-case text-xs font-bold uppercase tracking-wider text-[#FF8A8E]">
                <Sparkles className="h-4 w-4" />
                Unsealed Evidence & Next Lead
              </div>
              <p className="text-sm leading-relaxed text-[#F7F1E8]">{clue.revealed_clue_text}</p>

              {clue.location_hint && (
                <div className="mt-4 flex items-center gap-2 rounded-lg bg-black/40 px-3.5 py-2.5 text-xs text-[#E8C688]">
                  <MapPin className="h-4 w-4 shrink-0 text-[#D4A359]" />
                  <span>
                    <strong className="uppercase">Location Lead:</strong> {clue.location_hint}
                  </span>
                </div>
              )}

              {clue.faculty_contact_hint && (
                <div className="mt-2 flex items-center gap-2 rounded-lg bg-black/40 px-3.5 py-2.5 text-xs text-[#F4D9D9]">
                  <UserCheck className="h-4 w-4 shrink-0 text-[#E5383B]" />
                  <span>
                    <strong className="uppercase">Witness Contact:</strong> {clue.faculty_contact_hint}
                  </span>
                </div>
              )}
            </div>

            {isCompleted ? (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-4">
                  <div className="flex items-center gap-3">
                    <CheckCircle2 className="h-6 w-6 text-emerald-400" />
                    <div>
                      <div className="font-display text-sm font-bold text-emerald-200">
                        Case File Verified & Approved
                      </div>
                      <div className="text-xs text-emerald-100/75">
                        {isLastClue
                          ? "All route clues cleared! Proceed to Final Accusation."
                          : "Your next clue is unlocked and ready."}
                      </div>
                    </div>
                  </div>
                  <div className="font-mono-case text-base font-bold text-emerald-300">
                    +{clue.points_awarded} PTS
                  </div>
                </div>

                {clue.evidence_fragment && (
                  <div className="flex items-center justify-between rounded-xl border border-[#D4A359]/50 bg-[#D4A359]/10 px-4 py-3">
                    <span className="inline-flex items-center gap-2 font-mono-case text-xs font-bold uppercase text-[#E8C688]">
                      <KeyRound className="h-4 w-4 text-[#D4A359]" />
                      Evidence Fragment Unlocked
                    </span>
                    <span className="rounded-lg border border-[#D4A359] bg-black/50 px-3 py-1 font-mono-case text-sm font-extrabold tracking-widest text-white">
                      {clue.evidence_fragment}
                    </span>
                  </div>
                )}

                <div className="flex flex-wrap items-center justify-end gap-3 pt-1">
                  {nextClueId && onNextClue ? (
                    <button
                      onClick={() => onNextClue(nextClueId)}
                      className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#C81D25] to-[#E5383B] px-5 py-3 font-mono-case text-xs font-bold uppercase tracking-wider text-white shadow-lg shadow-[#C81D25]/30 transition hover:brightness-110"
                    >
                      Proceed to Next Clue
                      <ArrowRight className="h-4 w-4" />
                    </button>
                  ) : isLastClue && onOpenFinal ? (
                    <button
                      onClick={onOpenFinal}
                      className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#D4A359] to-[#E8C688] px-5 py-3 font-mono-case text-xs font-bold uppercase tracking-wider text-[#090A0F] shadow-lg transition hover:brightness-110"
                    >
                      <Gavel className="h-4 w-4" />
                      Proceed to Final Accusation
                    </button>
                  ) : null}
                </div>
              </div>
            ) : (
              clue.requires_photo_proof && (
                <PhotoProofUploader
                  prompt={clue.photo_prompt}
                  latestPhoto={clue.latest_photo}
                  uploading={uploading}
                  onUpload={handlePhotoUpload}
                />
              )
            )}
          </div>
        )}
          </>
        )}
      </div>
    </div>
  );
};
