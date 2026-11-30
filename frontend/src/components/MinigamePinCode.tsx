import React, { useState } from "react";
import { KeyRound, UserCheck } from "lucide-react";
import type { MinigameData } from "../types";

interface Props {
  minigame: MinigameData;
  facultyHint?: string;
  submitting: boolean;
  onSubmit: (pin: string) => void;
}

export const MinigamePinCode: React.FC<Props> = ({ minigame, facultyHint, submitting, onSubmit }) => {
  const [pin, setPin] = useState("");

  const handleForm = (e: React.FormEvent) => {
    e.preventDefault();
    if (pin.trim()) onSubmit(pin.trim());
  };

  return (
    <form onSubmit={handleForm} className="space-y-4">
      <div className="flex items-start gap-3 rounded-lg border border-[#D4A359]/25 bg-[#D4A359]/5 p-3.5">
        <KeyRound className="mt-0.5 h-5 w-5 shrink-0 text-[#D4A359]" />
        <div>
          <h4 className="font-display text-sm font-bold text-[#F4EFE4]">{minigame.title}</h4>
          <p className="mt-0.5 text-xs text-[#C8C0B0]">{minigame.instructions}</p>
        </div>
      </div>

      {(facultyHint || minigame.config.hint) && (
        <div className="flex items-start gap-2.5 rounded-lg border border-[#C81D25]/35 bg-[#C81D25]/10 p-3 text-xs text-[#F4D9D9]">
          <UserCheck className="mt-0.5 h-4 w-4 shrink-0 text-[#E5383B]" />
          <div>
            <span className="font-mono-case font-semibold uppercase text-[#FF8A8E]">Field Intel: </span>
            {facultyHint || minigame.config.hint}
          </div>
        </div>
      )}

      <div>
        <label className="mb-1.5 block font-mono-case text-xs uppercase tracking-wider text-[#D4A359]">
          {minigame.config.prompt || "Enter Secret PIN / Code"}
        </label>
        <input
          type="text"
          value={pin}
          onChange={(e) => setPin(e.target.value)}
          placeholder="e.g. 4829"
          className="w-full rounded-xl border border-white/15 bg-black/50 px-4 py-3 font-mono-case text-lg tracking-[0.25em] text-white placeholder:tracking-normal placeholder:text-white/25 focus:border-[#C81D25] focus:outline-none"
        />
      </div>

      <button
        type="submit"
        disabled={!pin.trim() || submitting}
        className="w-full rounded-xl bg-[#C81D25] px-5 py-3 font-mono-case text-sm font-bold uppercase tracking-wider text-white transition hover:bg-[#A4161A] disabled:cursor-not-allowed disabled:opacity-50"
      >
        {submitting ? "Unlocking..." : "Verify Code & Unseal Clue"}
      </button>
    </form>
  );
};
