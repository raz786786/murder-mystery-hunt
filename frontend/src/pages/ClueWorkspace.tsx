import React, { useState } from "react";
import { ArrowLeft, CheckCircle2, MapPin, Sparkles, UserCheck } from "lucide-react";
import { api } from "../api/client";
import type { CaseClue } from "../types";
import { MinigameTrivia } from "../components/MinigameTrivia";
import { MinigamePhotoMatch } from "../components/MinigamePhotoMatch";
import { MinigamePinCode } from "../components/MinigamePinCode";
import { PhotoProofUploader } from "../components/PhotoProofUploader";

interface Props {
  clue: CaseClue;
  onBack: () => void;
  onRefresh: () => Promise<void>;
}

export const ClueWorkspace: React.FC<Props> = ({ clue, onBack, onRefresh }) => {
  const [submitting, setSubmitting] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const isSolved = Boolean(clue.minigame_solved_at);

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

  return (
    <div className="space-y-6">
      <button
        onClick={onBack}
        className="inline-flex items-center gap-2 text-xs font-medium text-[#D4A359] transition hover:text-[#F4EFE4]"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to Evidence Caseboard
      </button>

      <div className="dossier-card rounded-2xl p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 pb-4">
          <div>
            <span className="stamp-badge text-xs font-bold text-[#E5383B]">{clue.code_name}</span>
            <h2 className="font-display mt-1 text-2xl font-bold text-[#F4EFE4] sm:text-3xl">
              {clue.title}
            </h2>
          </div>
          <div className="rounded-xl border border-[#D4A359]/30 bg-[#D4A359]/10 px-3.5 py-2 text-right font-mono-case">
            <div className="text-[10px] uppercase text-[#D4A359]">Max Speed Reward</div>
            <div className="text-sm font-bold text-[#F4EFE4]">{clue.base_points} PTS</div>
          </div>
        </div>

        <p className="mt-5 text-sm leading-relaxed text-[#DDD5C7]">{clue.briefing_text}</p>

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

            {clue.status === "completed" ? (
              <div className="flex items-center justify-between rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-4">
                <div className="flex items-center gap-3">
                  <CheckCircle2 className="h-6 w-6 text-emerald-400" />
                  <div>
                    <div className="font-display text-sm font-bold text-emerald-200">
                      Case File Verified & Completed
                    </div>
                    <div className="text-xs text-emerald-100/75">
                      Next clue is unlocked on your caseboard.
                    </div>
                  </div>
                </div>
                <div className="font-mono-case text-base font-bold text-emerald-300">
                  +{clue.points_awarded} PTS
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
      </div>
    </div>
  );
};
