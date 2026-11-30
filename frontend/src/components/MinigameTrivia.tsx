import React, { useState } from "react";
import { CheckCircle2, HelpCircle } from "lucide-react";
import type { MinigameData } from "../types";

interface Props {
  minigame: MinigameData;
  submitting: boolean;
  onSubmit: (answers: Record<string, number>) => void;
}

export const MinigameTrivia: React.FC<Props> = ({ minigame, submitting, onSubmit }) => {
  const questions = minigame.config.questions || [];
  const [answers, setAnswers] = useState<Record<string, number>>({});

  const allAnswered = questions.length > 0 && questions.every((q) => answers[q.id] !== undefined);

  return (
    <div className="space-y-5">
      <div className="flex items-start gap-3 rounded-lg border border-[#D4A359]/25 bg-[#D4A359]/5 p-3.5">
        <HelpCircle className="mt-0.5 h-5 w-5 shrink-0 text-[#D4A359]" />
        <div>
          <h4 className="font-display text-sm font-bold text-[#F4EFE4]">{minigame.title}</h4>
          <p className="mt-0.5 text-xs text-[#C8C0B0]">{minigame.instructions}</p>
        </div>
      </div>

      <div className="space-y-4">
        {questions.map((q, idx) => (
          <div key={q.id} className="rounded-xl border border-white/10 bg-black/30 p-4">
            <p className="mb-3 text-sm font-medium text-[#F4EFE4]">
              <span className="font-mono-case mr-2 text-[#D4A359]">Q{idx + 1}.</span>
              {q.question}
            </p>
            <div className="grid gap-2 sm:grid-cols-2">
              {q.options.map((opt, optIdx) => {
                const selected = answers[q.id] === optIdx;
                return (
                  <button
                    key={optIdx}
                    type="button"
                    onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: optIdx }))}
                    className={`flex items-center justify-between rounded-lg border px-3.5 py-2.5 text-left text-xs transition sm:text-sm ${
                      selected
                        ? "border-[#C81D25] bg-[#C81D25]/20 text-white"
                        : "border-white/10 bg-white/[0.02] text-[#CFC7B8] hover:border-[#D4A359]/40 hover:bg-white/[0.05]"
                    }`}
                  >
                    <span>{opt}</span>
                    {selected && <CheckCircle2 className="h-4 w-4 shrink-0 text-[#E5383B]" />}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      <button
        type="button"
        disabled={!allAnswered || submitting}
        onClick={() => onSubmit(answers)}
        className="w-full rounded-xl bg-[#C81D25] px-5 py-3 font-mono-case text-sm font-bold uppercase tracking-wider text-white transition hover:bg-[#A4161A] disabled:cursor-not-allowed disabled:opacity-50"
      >
        {submitting ? "Verifying Answers..." : "Submit Forensic Answers"}
      </button>
    </div>
  );
};
