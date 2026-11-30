import React, { useState } from "react";
import { Check, Users } from "lucide-react";
import type { MinigameData } from "../types";

interface Props {
  minigame: MinigameData;
  submitting: boolean;
  onSubmit: (selectedIds: string[]) => void;
}

export const MinigamePhotoMatch: React.FC<Props> = ({ minigame, submitting, onSubmit }) => {
  const items = minigame.config.items || [];
  const [selected, setSelected] = useState<string[]>([]);

  const toggle = (id: string) => {
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  return (
    <div className="space-y-5">
      <div className="flex items-start gap-3 rounded-lg border border-[#D4A359]/25 bg-[#D4A359]/5 p-3.5">
        <Users className="mt-0.5 h-5 w-5 shrink-0 text-[#D4A359]" />
        <div>
          <h4 className="font-display text-sm font-bold text-[#F4EFE4]">{minigame.title}</h4>
          <p className="mt-0.5 text-xs text-[#C8C0B0]">
            {minigame.config.prompt || minigame.instructions}
          </p>
          {minigame.config.required_count ? (
            <p className="mt-1 font-mono-case text-[11px] text-[#E8C688]">
              Select {minigame.config.required_count} portrait(s) • Currently selected: {selected.length}
            </p>
          ) : null}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {items.map((item) => {
          const isPicked = selected.includes(item.id);
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => toggle(item.id)}
              className={`group relative overflow-hidden rounded-xl border text-left transition ${
                isPicked
                  ? "border-[#C81D25] ring-2 ring-[#C81D25]/60"
                  : "border-white/15 hover:border-[#D4A359]/60"
              }`}
            >
              <div className="aspect-[3/4] w-full overflow-hidden bg-black/60">
                <img
                  src={item.image_url}
                  alt={item.name}
                  loading="lazy"
                  decoding="async"
                  className="h-full w-full object-cover transition duration-300 group-hover:scale-105"
                />
              </div>
              <div className="bg-[#12141C] px-2.5 py-2">
                <p className="truncate text-xs font-semibold text-[#F4EFE4]">{item.name}</p>
              </div>
              {isPicked && (
                <div className="absolute right-2 top-2 flex h-7 w-7 items-center justify-center rounded-full bg-[#C81D25] text-white shadow-lg">
                  <Check className="h-4 w-4" />
                </div>
              )}
            </button>
          );
        })}
      </div>

      <button
        type="button"
        disabled={selected.length === 0 || submitting}
        onClick={() => onSubmit(selected)}
        className="w-full rounded-xl bg-[#C81D25] px-5 py-3 font-mono-case text-sm font-bold uppercase tracking-wider text-white transition hover:bg-[#A4161A] disabled:cursor-not-allowed disabled:opacity-50"
      >
        {submitting ? "Checking Lineup..." : "Confirm Suspect Selection"}
      </button>
    </div>
  );
};
