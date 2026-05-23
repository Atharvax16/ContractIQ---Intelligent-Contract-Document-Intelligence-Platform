"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import Spinner from "@/components/Spinner";
import StatusBadge from "@/components/StatusBadge";
import { getDocument, getDocumentStatus } from "@/lib/api";
import { formatBytes, formatDate } from "@/lib/format";
import type { DocumentDetail } from "@/types";

const TIMELINE_STEPS = ["uploaded", "processing", "processed"] as const;

function MetaRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div>
      <dt className="text-xs font-medium uppercase tracking-wide text-slate-400">
        {label}
      </dt>
      <dd className="mt-0.5 text-sm text-slate-800">{value}</dd>
    </div>
  );
}

export default function DocumentDetailPage({
  params,
}: {
  params: { id: string };
}) {
  const { id } = params;
  const [doc, setDoc] = useState<DocumentDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Initial load.
  useEffect(() => {
    let cancelled = false;
    getDocument(id)
      .then((data) => {
        if (!cancelled) setDoc(data);
      })
      .catch((err) => {
        if (!cancelled)
          setError(err instanceof Error ? err.message : "Failed to load.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [id]);

  // Poll for processing status every 2s until the document is done.
  const status = doc?.status;
  useEffect(() => {
    if (!status || status === "processed" || status === "failed") return;

    const interval = setInterval(async () => {
      try {
        const info = await getDocumentStatus(id);
        if (info.status === "processed" || info.status === "failed") {
          const full = await getDocument(id);
          setDoc(full);
        } else {
          setDoc((prev) =>
            prev ? { ...prev, status: info.status } : prev,
          );
        }
      } catch {
        // Ignore transient polling errors; the next tick retries.
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [status, id]);

  if (loading) {
    return (
      <div className="mx-auto max-w-4xl px-8 py-8">
        <Spinner label="Loading document…" />
      </div>
    );
  }

  if (error || !doc) {
    return (
      <div className="mx-auto max-w-4xl px-8 py-8">
        <Link
          href="/documents"
          className="text-sm font-medium text-brand-600 hover:text-brand-700"
        >
          ← Back to documents
        </Link>
        <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error || "Document not found."}
        </div>
      </div>
    );
  }

  const isPending = doc.status === "uploaded" || doc.status === "processing";
  const currentStepIndex =
    doc.status === "failed"
      ? 1
      : TIMELINE_STEPS.indexOf(doc.status as (typeof TIMELINE_STEPS)[number]);

  return (
    <div className="mx-auto max-w-4xl px-8 py-8">
      <Link
        href="/documents"
        className="text-sm font-medium text-brand-600 hover:text-brand-700"
      >
        ← Back to documents
      </Link>

      <div className="mt-4 flex items-start justify-between gap-4">
        <h1 className="break-words text-2xl font-semibold text-slate-900">
          {doc.original_filename}
        </h1>
        <StatusBadge status={doc.status} />
      </div>

      {isPending && (
        <p className="mt-2 text-sm text-amber-600">
          Processing in progress — this page refreshes automatically.
        </p>
      )}

      {/* Metadata */}
      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <dl className="grid grid-cols-2 gap-5 sm:grid-cols-3">
          <MetaRow label="File type" value={doc.file_type.toUpperCase()} />
          <MetaRow label="File size" value={formatBytes(doc.file_size)} />
          <MetaRow label="Pages" value={doc.page_count ?? "—"} />
          <MetaRow label="Chunks" value={doc.chunk_count} />
          <MetaRow label="Uploaded" value={formatDate(doc.uploaded_at)} />
          <MetaRow label="Processed" value={formatDate(doc.processed_at)} />
        </dl>
      </div>

      {/* Processing timeline */}
      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="mb-4 text-sm font-semibold text-slate-900">
          Processing timeline
        </h2>
        <div className="flex items-center">
          {TIMELINE_STEPS.map((step, index) => {
            const done = index <= currentStepIndex && doc.status !== "failed";
            const failedHere = doc.status === "failed" && index === 2;
            return (
              <div key={step} className="flex flex-1 items-center last:flex-none">
                <div className="flex flex-col items-center">
                  <div
                    className={`flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold ${
                      failedHere
                        ? "bg-rose-100 text-rose-600"
                        : done
                          ? "bg-emerald-100 text-emerald-600"
                          : "bg-slate-100 text-slate-400"
                    }`}
                  >
                    {failedHere ? "✕" : done ? "✓" : index + 1}
                  </div>
                  <span className="mt-1.5 text-xs capitalize text-slate-500">
                    {failedHere ? "failed" : step}
                  </span>
                </div>
                {index < TIMELINE_STEPS.length - 1 && (
                  <div
                    className={`mx-2 h-0.5 flex-1 ${
                      index < currentStepIndex && doc.status !== "failed"
                        ? "bg-emerald-200"
                        : "bg-slate-200"
                    }`}
                  />
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Failure detail */}
      {doc.status === "failed" && doc.error_message && (
        <div className="mt-6 rounded-2xl border border-rose-200 bg-rose-50 p-6">
          <h2 className="mb-1 text-sm font-semibold text-rose-800">
            Processing failed
          </h2>
          <p className="text-sm text-rose-700">{doc.error_message}</p>
        </div>
      )}

      {/* Extracted chunks */}
      <div className="mt-6 rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-100 px-6 py-4">
          <h2 className="text-sm font-semibold text-slate-900">
            Extracted chunks{" "}
            <span className="text-slate-400">({doc.chunk_count})</span>
          </h2>
        </div>

        {doc.chunks.length === 0 ? (
          <div className="px-6 py-12 text-center text-sm text-slate-500">
            {isPending
              ? "Chunks will appear here once processing completes."
              : "No chunks were extracted from this document."}
          </div>
        ) : (
          <ul className="divide-y divide-slate-100">
            {doc.chunks.map((chunk) => (
              <li key={chunk.id} className="px-6 py-4">
                <div className="mb-2 flex items-center gap-3 text-xs text-slate-400">
                  <span className="font-semibold text-slate-600">
                    Chunk #{chunk.chunk_index + 1}
                  </span>
                  <span>Page {chunk.page_number}</span>
                  <span>
                    Chars {chunk.start_char}–{chunk.end_char}
                  </span>
                </div>
                <p className="scroll-area max-h-44 overflow-y-auto whitespace-pre-wrap rounded-lg bg-slate-50 p-3 text-sm leading-relaxed text-slate-700">
                  {chunk.content}
                </p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
