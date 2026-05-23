"use client";

import { useRouter } from "next/navigation";
import { useRef, useState } from "react";

import { uploadDocument } from "@/lib/api";
import { formatBytes } from "@/lib/format";

const ACCEPTED_EXTENSIONS = [".pdf", ".docx"];
const MAX_SIZE = 50 * 1024 * 1024; // 50 MB

export default function UploadPage() {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);

  const [file, setFile] = useState<File | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const validateFile = (candidate: File): string | null => {
    const name = candidate.name.toLowerCase();
    if (!ACCEPTED_EXTENSIONS.some((ext) => name.endsWith(ext))) {
      return "Unsupported file type. Please upload a PDF or DOCX file.";
    }
    if (candidate.size === 0) return "This file appears to be empty.";
    if (candidate.size > MAX_SIZE) {
      return "File exceeds the 50 MB upload limit.";
    }
    return null;
  };

  const selectFile = (candidate: File) => {
    const validationError = validateFile(candidate);
    if (validationError) {
      setError(validationError);
      setFile(null);
      return;
    }
    setError(null);
    setFile(candidate);
  };

  const handleDrop = (event: React.DragEvent) => {
    event.preventDefault();
    setDragOver(false);
    if (uploading) return;
    const dropped = event.dataTransfer.files?.[0];
    if (dropped) selectFile(dropped);
  };

  const handleUpload = async () => {
    if (!file) return;
    setUploading(true);
    setProgress(0);
    setError(null);
    try {
      const result = await uploadDocument(file, setProgress);
      // Processing has started — jump to the detail page, which polls status.
      router.push(`/documents/${result.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
      setUploading(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl px-8 py-8">
      <h1 className="text-2xl font-semibold text-slate-900">Upload contract</h1>
      <p className="mt-1 text-sm text-slate-500">
        Drag and drop a PDF or DOCX file, or browse to select one (max 50 MB).
      </p>

      {/* Drop zone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          if (!uploading) setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => !uploading && inputRef.current?.click()}
        className={`mt-6 cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition-colors ${
          dragOver
            ? "border-brand-500 bg-brand-50"
            : "border-slate-300 bg-white hover:border-brand-400 hover:bg-slate-50"
        } ${uploading ? "pointer-events-none opacity-60" : ""}`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx"
          className="hidden"
          onChange={(e) => {
            const chosen = e.target.files?.[0];
            if (chosen) selectFile(chosen);
          }}
        />
        <svg
          viewBox="0 0 24 24"
          className="mx-auto mb-3 h-12 w-12 fill-slate-300"
          aria-hidden="true"
        >
          <path d="M12 3l5 5h-3v7h-4V8H7l5-5zM5 19h14v2H5v-2z" />
        </svg>
        <p className="text-sm font-medium text-slate-700">
          {dragOver ? "Drop your file here" : "Click to browse or drag a file"}
        </p>
        <p className="mt-1 text-xs text-slate-400">PDF or DOCX · up to 50 MB</p>
      </div>

      {error && (
        <div className="mt-4 rounded-lg bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* Selected file */}
      {file && (
        <div className="mt-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between gap-4">
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-slate-800">
                {file.name}
              </p>
              <p className="text-xs text-slate-400">{formatBytes(file.size)}</p>
            </div>
            {!uploading && (
              <button
                onClick={() => {
                  setFile(null);
                  setError(null);
                  if (inputRef.current) inputRef.current.value = "";
                }}
                className="text-sm font-medium text-slate-400 hover:text-slate-700"
              >
                Remove
              </button>
            )}
          </div>

          {uploading && (
            <div className="mt-3">
              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-brand-600 transition-all duration-200"
                  style={{ width: `${progress}%` }}
                />
              </div>
              <p className="mt-1.5 text-xs text-slate-500">
                {progress < 100
                  ? `Uploading… ${progress}%`
                  : "Upload complete — starting processing…"}
              </p>
            </div>
          )}
        </div>
      )}

      <button
        onClick={handleUpload}
        disabled={!file || uploading}
        className="mt-6 w-full rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {uploading ? "Uploading…" : "Upload and process"}
      </button>
    </div>
  );
}
