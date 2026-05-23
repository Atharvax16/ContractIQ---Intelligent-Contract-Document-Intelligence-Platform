"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import Spinner from "@/components/Spinner";
import StatusBadge from "@/components/StatusBadge";
import { getStats } from "@/lib/api";
import { formatRelative } from "@/lib/format";
import type { DocumentStats, DocumentStatus } from "@/types";

const STAT_CARDS: { key: DocumentStatus; label: string; accent: string }[] = [
  { key: "uploaded", label: "Queued", accent: "text-slate-600" },
  { key: "processing", label: "Processing", accent: "text-amber-600" },
  { key: "processed", label: "Processed", accent: "text-emerald-600" },
  { key: "failed", label: "Failed", accent: "text-rose-600" },
];

export default function DashboardPage() {
  const router = useRouter();
  const [stats, setStats] = useState<DocumentStats | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    getStats()
      .then((data) => {
        if (!cancelled) setStats(data);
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
  }, []);

  return (
    <div className="mx-auto max-w-5xl px-8 py-8">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Dashboard</h1>
          <p className="mt-1 text-sm text-slate-500">
            Overview of your contract portfolio
          </p>
        </div>
        <Link
          href="/upload"
          className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-brand-700"
        >
          Upload contract
        </Link>
      </div>

      {loading && <Spinner label="Loading dashboard…" />}

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {stats && !loading && (
        <div className="space-y-6">
          {/* Total documents hero */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <p className="text-sm font-medium text-slate-500">
              Total documents
            </p>
            <p className="mt-1 text-4xl font-bold text-slate-900">
              {stats.total}
            </p>
          </div>

          {/* Processing status summary */}
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            {STAT_CARDS.map((card) => (
              <div
                key={card.key}
                className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <p className={`text-3xl font-bold ${card.accent}`}>
                  {stats.by_status[card.key] ?? 0}
                </p>
                <p className="mt-1 text-sm text-slate-500">{card.label}</p>
              </div>
            ))}
          </div>

          {/* Recent uploads */}
          <div className="rounded-2xl border border-slate-200 bg-white shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
              <h2 className="text-sm font-semibold text-slate-900">
                Recent uploads
              </h2>
              <Link
                href="/documents"
                className="text-sm font-medium text-brand-600 hover:text-brand-700"
              >
                View all
              </Link>
            </div>

            {stats.recent.length === 0 ? (
              <div className="px-6 py-12 text-center">
                <p className="text-sm text-slate-500">
                  No contracts yet. Upload your first one to get started.
                </p>
                <Link
                  href="/upload"
                  className="mt-3 inline-block rounded-lg border border-brand-200 bg-brand-50 px-4 py-2 text-sm font-medium text-brand-700 hover:bg-brand-100"
                >
                  Upload a contract
                </Link>
              </div>
            ) : (
              <ul className="divide-y divide-slate-100">
                {stats.recent.map((doc) => (
                  <li key={doc.id}>
                    <button
                      onClick={() => router.push(`/documents/${doc.id}`)}
                      className="flex w-full items-center justify-between px-6 py-3.5 text-left transition-colors hover:bg-slate-50"
                    >
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-slate-800">
                          {doc.original_filename}
                        </p>
                        <p className="text-xs text-slate-400">
                          {formatRelative(doc.uploaded_at)}
                        </p>
                      </div>
                      <StatusBadge status={doc.status} />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
