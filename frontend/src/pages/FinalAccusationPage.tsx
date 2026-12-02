import React, { useState } from "react";
import { ArrowLeft, Award, Gavel, Sparkles } from "lucide-react";
import { api } from "../api/client";

interface Props {
  bonusPoints: number;
  hasSolved: boolean;
  onBack: () => void;
  onRefresh: () => Promise<void>;
}

export const FinalAccusationPage: React.FC<Props> = ({ bonusPoints, hasSolved, onBack, onRefresh }) => {
  const [suspect, setSuspect] = useState("");
  const [weapon, setWeapon] = useState("");
  const [location, setLocation] = useState("");
  const [secretCode, setSecretCode] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<{ ok: boolean; message: string } | null>(null);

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
      setResult({ ok: res.is_correct, message: res.message });
      await onRefresh();
    } catch (err: any) {
      setResult({ ok: false, message: err.message || "Accusation submission failed." });
    } finally {
      setSubmitting(false);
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
                FINAL TWIST UNLOCKED — READ ALOUD AT CPED BACKSIDE
              </div>
              <h3 className="font-display mt-2 text-2xl font-extrabold text-white">
                "Correct. You solved the case exactly as the murderer wanted."
              </h3>
            </div>

            <div className="space-y-2.5 border-y border-white/10 py-4 text-xs leading-relaxed text-[#E8DFCA] sm:text-sm">
              <p>
                You accused <strong>Chairman</strong>. You identified the <strong>Poisoned Cup</strong>.
                You found the <strong>Main Lobby</strong>. You cracked <strong>CRIMSON-7</strong>. Every
                answer is correct — <em>but you did not solve the murder. You completed it.</em>
              </p>
              <p>
                Chairman was never poisoned — the cup held colored water. He staged his own collapse to
                expose <strong>CRIMSON-7</strong>. The real mastermind knew about the hunt, gave you PIN{" "}
                <strong className="font-mono-case text-[#D4A359]">4829</strong>, controlled the routes, and
                manipulated you from 11:30 AM.
              </p>
              <p className="font-semibold text-[#FF8A8E]">
                The real mastermind is the Faculty Witness.
              </p>
            </div>

            <div className="rounded-xl border border-emerald-500/50 bg-emerald-500/15 p-4 text-center">
              <div className="font-mono-case text-[10px] uppercase tracking-widest text-emerald-300">
                Shout this line at CPED Backside to claim victory!
              </div>
              <div className="font-display mt-1 text-lg font-extrabold tracking-wide text-white sm:text-xl">
                "THE WITNESS WROTE THE CRIME."
              </div>
            </div>
          </div>
        ) : (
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
              <label className="mb-1 block font-mono-case text-xs uppercase text-[#D4A359]">
                Who is the Killer? (Suspect Name)
              </label>
              <input
                required
                value={suspect}
                onChange={(e) => setSuspect(e.target.value)}
                placeholder="e.g. Chairman"
                className="w-full rounded-xl border border-white/15 bg-black/50 px-4 py-2.5 text-sm text-white focus:border-[#D4A359] focus:outline-none"
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block font-mono-case text-xs uppercase text-[#D4A359]">
                  Murder Weapon
                </label>
                <input
                  required
                  value={weapon}
                  onChange={(e) => setWeapon(e.target.value)}
                  placeholder="e.g. Poisoned Cup"
                  className="w-full rounded-xl border border-white/15 bg-black/50 px-4 py-2.5 text-sm text-white focus:border-[#D4A359] focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block font-mono-case text-xs uppercase text-[#D4A359]">
                  Crime Scene Location
                </label>
                <input
                  required
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  placeholder="e.g. Main Lobby"
                  className="w-full rounded-xl border border-white/15 bg-black/50 px-4 py-2.5 text-sm text-white focus:border-[#D4A359] focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="mb-1 block font-mono-case text-xs uppercase text-[#D4A359]">
                Master Seal Code (Combined from Clues)
              </label>
              <input
                value={secretCode}
                onChange={(e) => setSecretCode(e.target.value)}
                placeholder="e.g. CRIMSON-7"
                className="w-full rounded-xl border border-white/15 bg-black/50 px-4 py-2.5 font-mono-case text-sm uppercase tracking-wider text-white focus:border-[#D4A359] focus:outline-none"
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
        )}
      </div>
    </div>
  );
};
