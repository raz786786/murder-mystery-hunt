import React from "react";
import { Ban, Trophy } from "lucide-react";

interface Props {
  teamName: string;
  points: number;
  onViewLeaderboard: () => void;
}

export const EliminatedOverlay: React.FC<Props> = ({ teamName, points, onViewLeaderboard }) => {
  return (
    <div className="mx-auto mt-10 max-w-xl rounded-2xl border border-[#C81D25]/60 bg-[#1A0D10]/95 p-8 text-center shadow-2xl">
      <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full border-2 border-[#C81D25] bg-[#C81D25]/20 text-[#FF4D54]">
        <Ban className="h-8 w-8" />
      </div>
      <div className="stamp-badge mb-2 inline-block rounded border border-[#C81D25] px-3 py-1 text-xs font-bold text-[#FF6B70]">
        CASE CLOSED — ELIMINATED
      </div>
      <h2 className="font-display text-2xl font-bold text-white">{teamName}</h2>
      <p className="mt-3 text-sm text-[#D7CBCB]">
        Your detective squad has been eliminated from the investigation after the round cutoff. Thank you for competing!
      </p>
      <div className="mt-5 inline-block rounded-lg border border-white/10 bg-black/40 px-4 py-2 font-mono-case text-sm text-[#D4A359]">
        Final Score: {points} PTS
      </div>
      <div className="mt-6">
        <button
          onClick={onViewLeaderboard}
          className="inline-flex items-center gap-2 rounded-xl bg-white/10 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-white/20"
        >
          <Trophy className="h-4 w-4 text-[#D4A359]" />
          View Live Leaderboard
        </button>
      </div>
    </div>
  );
};
