import React, { useState } from "react";
import { ArrowLeft, Award, ChevronDown, ChevronUp, FileText, Gavel, Sparkles } from "lucide-react";
import { api } from "../api/client";
import type { CaseClue } from "../types";

interface FinalTwist {
  headline: string;
  paragraphs: string[];
  mastermind: string;
  victory_phrase: string;
}

interface Props {
  bonusPoints: number;
  hasSolved: boolean;
  finalTwist: FinalTwist | null;
  allFragments?: Array<{ route: string; fragment: string }>;
  finalClue?: string | null;
  suspectProfiles?: Array<{ name: string; details: string }>;
  eventSubtitle?: string;
  routeClues?: CaseClue[];
  onBack: () => void;
  onRefresh: () => Promise<void>;
}

export const FinalAccusationPage: React.FC<Props> = ({
  bonusPoints,
  hasSolved,
  finalTwist,
  allFragments = [],
  finalClue = null,
  suspectProfiles = [],
  eventSubtitle = "",
  routeClues = [],
  onBack,
  onRefresh,
}) => {
  const [suspect, setSuspect] = useState("");
  const [weapon, setWeapon] = useState("");
  const [location, setLocation] = useState("");
  const [secretCode, setSecretCode] = useState("");
  const [showDossier, setShowDossier] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<{ ok: boolean; message: string } | null>(null);
  const [fieldResults, setFieldResults] = useState<{
    suspect?: boolean;
    weapon?: boolean;
    location?: boolean;
    secret_code?: boolean;
  } | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setResult(null);
    try {
      const res = await api.submitFinalAccusation({
        suspect,
        weapon,
        location,
        secret_code: secretCode,
      });
      setFieldResults(res.field_results || null);
      setResult({ ok: res.is_correct, message: res.message });
      await onRefresh();
    } catch (err: any) {
      setResult({ ok: false, message: err.message || "Accusation submission failed." });
    } finally {
      setSubmitting(false);
    }
  };

  const inputCls = (field: "suspect" | "weapon" | "location" | "secret_code", extra = "") => {
    const status = fieldResults?.[field];
    const borderBg =
      status === true
        ? "border-emerald-500 bg-emerald-500/10 focus:border-emerald-400"
        : status === false
          ? "border-[#C81D25] bg-[#C81D25]/15 focus:border-[#E5383B]"
          : "border-white/15 bg-black/50 focus:border-[#D4A359]";
    return `w-full rounded-xl border px-4 py-2.5 text-sm text-white focus:outline-none ${borderBg} ${extra}`;
  };

  const statusBadge = (field: "suspect" | "weapon" | "location" | "secret_code") => {
    const status = fieldResults?.[field];
    if (status === true) {
      return <span className="font-mono-case text-[10px] font-bold text-emerald-400">✓ CORRECT</span>;
    }
    if (status === false) {
      return <span className="font-mono-case text-[10px] font-bold text-[#FF6B70]">✕ INCORRECT</span>;
    }
    return null;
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

      <div className="dossier-card-crimson mx-auto max-w-2xl rounded-2xl p-6 sm:p-8">
        <div className="text-center">
          <div className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-2xl border border-[#D4A359]/60 bg-[#D4A359]/15 text-[#E8C688]">
            <Gavel className="h-7 w-7" />
          </div>
          <span className="stamp-badge text-xs font-bold text-[#D4A359]">
            THE GRAND FINALE • +{bonusPoints} BONUS PTS
          </span>
          <h2 className="font-display mt-1 text-3xl font-extrabold text-white">Final Accusation</h2>
          <p className="mt-2 text-xs text-[#DFD4CE] sm:text-sm">
            Connect every clue you uncovered across the campus. Name the killer, murder weapon, crime
            scene, and master seal code to close the case.
          </p>
        </div>

        {hasSolved ? (
          <div className="mt-6 space-y-4 rounded-xl border border-[#C81D25]/60 bg-black/55 p-6 text-left">
            <div className="text-center">
              <Award className="mx-auto mb-2 h-10 w-10 text-[#D4A359]" />
              <div className="stamp-badge inline-block rounded border border-[#C81D25] bg-[#C81D25]/20 px-3 py-1 text-[10px] font-bold text-[#FF8A8E]">
                FINAL REVEAL UNLOCKED
              </div>
              <h3 className="font-display mt-2 text-2xl font-extrabold text-white">
                {finalTwist?.headline || "CASE SOLVED!"}
              </h3>
            </div>

            {finalTwist && (
              <>
                <div className="space-y-2.5 border-y border-white/10 py-4 text-xs leading-relaxed text-[#E8DFCA] sm:text-sm">
                  {finalTwist.paragraphs.map((p, idx) => (
                    <p key={idx}>{p}</p>
                  ))}
                  <p className="font-semibold text-[#FF8A8E]">{finalTwist.mastermind}</p>
                </div>

                <div className="rounded-xl border border-emerald-500/50 bg-emerald-500/15 p-4 text-center">
                  <div className="font-mono-case text-[10px] uppercase tracking-widest text-emerald-300">
                    Read aloud at the final checkpoint to claim victory
                  </div>
                  <div className="font-display mt-1 text-lg font-extrabold tracking-wide text-white sm:text-xl">
                    "{finalTwist.victory_phrase}"
                  </div>
                </div>
              </>
            )}
          </div>
        ) : (
          <>
            {eventSubtitle && (
              <div className="mt-6 rounded-xl border border-[#D4A359]/35 bg-black/45 p-4 text-xs leading-relaxed text-[#E8DFCA]">
                <div className="mb-1.5 font-mono-case text-[11px] font-bold uppercase tracking-wider text-[#D4A359]">
                  Opening Case Briefing
                </div>
                <p>{eventSubtitle}</p>
              </div>
            )}

            {finalClue && (
              <div className="mt-6 rounded-xl border border-[#C81D25]/60 bg-[#C81D25]/10 p-4 text-xs leading-relaxed text-[#F7F1E8]">
                <div className="mb-1.5 font-mono-case text-[11px] font-bold uppercase tracking-wider text-[#FF8A8E]">
                  Final Clue — CPED Backside Convergence
                </div>
                <p>{finalClue}</p>
              </div>
            )}

            {suspectProfiles.length > 0 && (
              <div className="mt-4 rounded-xl border border-[#D4A359]/35 bg-black/45 p-4">
                <div className="mb-2.5 font-mono-case text-[11px] font-bold uppercase tracking-wider text-[#D4A359]">
                  Persons of Interest (Suspect Profiles)
                </div>
                <div className="grid gap-2 sm:grid-cols-2">
                  {suspectProfiles.map((sp, idx) => (
                    <div
                      key={idx}
                      className="rounded-lg border border-white/10 bg-white/[0.03] p-3 text-xs leading-relaxed"
                    >
                      <div className="font-display font-bold text-white">{sp.name}</div>
                      <p className="mt-1 text-[#C8C0B0]">{sp.details}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {allFragments.length > 0 && (
              <div className="mt-6 rounded-xl border border-[#D4A359]/40 bg-black/50 p-4">
                <div className="mb-2.5 font-mono-case text-[11px] font-bold uppercase tracking-wider text-[#E8C688]">
                  Combined Evidence Fragments (From All 5 Campus Routes)
                </div>
                <div className="space-y-2">
                  {allFragments.map((item, idx) => (
                    <div
                      key={idx}
                      className="rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2 text-xs leading-relaxed text-[#E8DFCA]"
                    >
                      <span className="mr-2 font-mono-case text-[10px] font-bold uppercase text-[#D4A359]">
                        [{item.route}]
                      </span>
                      {item.fragment}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {routeClues.length > 0 && (
              <div className="mt-4 rounded-xl border border-white/15 bg-black/40">
                <button
                  type="button"
                  onClick={() => setShowDossier((s) => !s)}
                  className="flex w-full items-center justify-between px-4 py-3 text-left font-mono-case text-xs font-bold uppercase tracking-wider text-[#D4A359] hover:bg-white/[0.02]"
                >
                  <span className="inline-flex items-center gap-2">
                    <FileText className="h-4 w-4" />
                    Your Squad&apos;s Unlocked Clues ({routeClues.length})
                  </span>
                  {showDossier ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                </button>
                {showDossier && (
                  <div className="space-y-2 border-t border-white/10 p-4">
                    {routeClues.map((c) => (
                      <div
                        key={c.id}
                        className="rounded-lg border border-white/10 bg-black/40 p-3 text-xs space-y-1.5"
                      >
                        <div className="font-mono-case text-[10px] font-bold text-[#D4A359]">
                          {c.code_name} — {c.title}
                        </div>
                        {c.briefing_text && (
                          <p className="text-[#C8C0B0]">{c.briefing_text}</p>
                        )}
                        {c.revealed_clue_text && (
                          <p className="text-[#E8DFCA] border-t border-white/10 pt-1.5">
                            <strong className="text-emerald-300">Decoded:</strong> {c.revealed_clue_text}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            {result && (
              <div
                className={`rounded-xl border px-4 py-3 text-xs font-medium ${
                  result.ok
                    ? "border-emerald-500/50 bg-emerald-500/15 text-emerald-200"
                    : "border-[#C81D25] bg-[#C81D25]/20 text-[#FFD4D6]"
                }`}
              >
                {result.message}
              </div>
            )}

            <div>
              <div className="mb-1 flex items-center justify-between gap-2">
                <label className="font-mono-case text-xs uppercase text-[#D4A359]">
                  Who is the Killer? (Suspect Name)
                </label>
                {statusBadge("suspect")}
              </div>
              <input
                required
                value={suspect}
                onChange={(e) => {
                  setSuspect(e.target.value);
                  setFieldResults((prev) => (prev ? { ...prev, suspect: undefined } : prev));
                }}
                className={inputCls("suspect")}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <div className="mb-1 flex items-center justify-between gap-2">
                  <label className="font-mono-case text-xs uppercase text-[#D4A359]">
                    Murder Weapon
                  </label>
                  {statusBadge("weapon")}
                </div>
                <input
                  required
                  value={weapon}
                  onChange={(e) => {
                    setWeapon(e.target.value);
                    setFieldResults((prev) => (prev ? { ...prev, weapon: undefined } : prev));
                  }}
                  className={inputCls("weapon")}
                />
              </div>

              <div>
                <div className="mb-1 flex items-center justify-between gap-2">
                  <label className="font-mono-case text-xs uppercase text-[#D4A359]">
                    Crime Scene Location
                  </label>
                  {statusBadge("location")}
                </div>
                <input
                  required
                  value={location}
                  onChange={(e) => {
                    setLocation(e.target.value);
                    setFieldResults((prev) => (prev ? { ...prev, location: undefined } : prev));
                  }}
                  className={inputCls("location")}
                />
              </div>
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between gap-2">
                <label className="font-mono-case text-xs uppercase text-[#D4A359]">
                  Master Seal Code (Combined from Clues)
                </label>
                {statusBadge("secret_code")}
              </div>
              <input
                value={secretCode}
                onChange={(e) => {
                  setSecretCode(e.target.value);
                  setFieldResults((prev) => (prev ? { ...prev, secret_code: undefined } : prev));
                }}
                className={inputCls("secret_code", "font-mono-case uppercase tracking-wider")}
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#D4A359] py-3.5 font-mono-case text-sm font-bold uppercase tracking-wider text-[#090A0F] transition hover:bg-[#E4B870] disabled:opacity-50"
            >
              <Sparkles className="h-4 w-4" />
              {submitting ? "Delivering Verdict..." : "Submit Final Accusation"}
            </button>
          </form>
          </>
        )}
      </div>
    </div>
  );
};
