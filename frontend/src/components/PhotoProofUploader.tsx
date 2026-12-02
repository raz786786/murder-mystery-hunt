import React, { useState } from "react";
import { Camera, Clock, Upload, XCircle } from "lucide-react";
import type { PhotoSubmission } from "../types";
import { compressImage } from "../utils/compressImage";

interface Props {
  prompt: string;
  latestPhoto: PhotoSubmission | null;
  uploading: boolean;
  onUpload: (file: File, caption: string) => void;
}

export const PhotoProofUploader: React.FC<Props> = ({ prompt, latestPhoto, uploading, onUpload }) => {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [caption, setCaption] = useState("");
  const [compressing, setCompressing] = useState(false);

  const handleFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const raw = e.target.files?.[0];
    if (!raw) return;
    setCompressing(true);
    try {
      const optimized = await compressImage(raw);
      setFile(optimized);
      setPreview(URL.createObjectURL(optimized));
    } finally {
      setCompressing(false);
    }
  };

  if (latestPhoto?.status === "pending") {
    return (
      <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-5 text-center">
        <Clock className="mx-auto mb-2 h-8 w-8 animate-pulse text-amber-400" />
        <h4 className="font-display text-base font-bold text-amber-200">
          Evidence Photo Under Manual Review
        </h4>
        <p className="mt-1 text-xs text-amber-100/80">
          An organizer is verifying your team photo. Once approved, your speed points will be awarded
          and the next case file will unlock automatically!
        </p>
        <img
          src={latestPhoto.image_url}
          alt="Submitted proof"
          className="mx-auto mt-4 max-h-56 rounded-lg border border-white/15 object-cover"
        />
      </div>
    );
  }

  return (
    <div className="space-y-4 rounded-xl border border-[#D4A359]/30 bg-black/35 p-5">
      <div className="flex items-start gap-3">
        <Camera className="mt-0.5 h-5 w-5 shrink-0 text-[#D4A359]" />
        <div>
          <h4 className="font-display text-sm font-bold text-[#F4EFE4]">
            Photo Proof Required to Unlock Next Clue
          </h4>
          <p className="mt-0.5 text-xs text-[#C8C0B0]">{prompt}</p>
        </div>
      </div>

      {latestPhoto?.status === "rejected" && (
        <div className="flex items-start gap-2.5 rounded-lg border border-[#C81D25]/60 bg-[#C81D25]/15 p-3 text-xs text-[#FFD6D8]">
          <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#FF5A5F]" />
          <div>
            <p className="font-bold uppercase">Previous Photo Rejected by Admin</p>
            <p className="mt-0.5">
              {latestPhoto.admin_note || "Clue or team was not clearly visible. Please retake and upload again."}
            </p>
          </div>
        </div>
      )}

      <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-white/20 bg-white/[0.02] p-6 text-center transition hover:border-[#D4A359]/60">
        {preview ? (
          <img src={preview} alt="Preview" className="max-h-56 rounded-lg object-cover" />
        ) : (
          <>
            <Upload className="mb-2 h-7 w-7 text-[#D4A359]" />
            <span className="text-sm font-medium text-[#F4EFE4]">Tap to Take Photo or Choose Image</span>
            <span className="mt-1 text-xs text-[#9E9688]">JPG, PNG, or WEBP (Max 8MB)</span>
          </>
        )}
        <input type="file" accept="image/*" capture="environment" onChange={handleFile} className="hidden" />
      </label>

      <div>
        <label className="mb-1 block font-mono-case text-[10px] uppercase tracking-wider text-[#9E9688]">
          Optional Note for Organizers
        </label>
        <input
          type="text"
          value={caption}
          onChange={(e) => setCaption(e.target.value)}
          className="w-full rounded-lg border border-white/15 bg-black/40 px-3.5 py-2.5 text-xs text-white focus:border-[#D4A359] focus:outline-none"
        />
      </div>

      <button
        type="button"
        disabled={!file || uploading || compressing}
        onClick={() => file && onUpload(file, caption)}
        className="w-full rounded-xl bg-[#D4A359] px-5 py-3 font-mono-case text-sm font-bold uppercase tracking-wider text-[#090A0F] transition hover:bg-[#E4B870] disabled:cursor-not-allowed disabled:opacity-50"
      >
        {compressing
          ? "Optimizing Photo..."
          : uploading
            ? "Transmitting Evidence..."
            : "Submit Photo for Admin Review"}
      </button>
    </div>
  );
};
