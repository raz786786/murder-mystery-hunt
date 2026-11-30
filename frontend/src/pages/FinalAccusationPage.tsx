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
          <div className="mt-6 rounded-xl border border-emerald-500/50 bg-emerald-500/15 p-6 text-center">
            <Award className="mx-auto mb-2 h-10 w-10 text-emerald-400" />
            <h3 className="font-display text-xl font-bold text-emerald-200">CASE CRACKED!</h3>
            <p className="mt-1 text-xs text-emerald-100/80">
              Your squad has solved the murder mystery and locked in the finale bonus points!
            </p>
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
                placeholder="e.g. Dr. Julian Vance"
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
                  placeholder="e.g. Poisoned Chalice"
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
                  placeholder="e.g. Grand Library"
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
