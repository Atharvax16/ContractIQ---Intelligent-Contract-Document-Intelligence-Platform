"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import Spinner from "@/components/Spinner";
import StatusBadge from "@/components/StatusBadge";
import { listDocuments } from "@/lib/api";
import { formatBytes, formatDate } from "@/lib/format";
import type { DocumentStatus, DocumentSummary } from "@/types";

type SortDir = "asc" | "desc";

const COLUMNS: { key: string; label: string; sortable: boolean }[] = [
  { key: "original_filename", label: "Name", sortable: true },
  { key: "status", label: "Status", sortable: true },
  { key: "page_count", label: "Pages", sortable: true },
  { key: "file_size", label: "Size", sortable: true },
  { key: "uploaded_at", label: "Uploaded", sortable: true },
];

const STATUS_FILTERS: { value: DocumentStatus | ""; label: string }[] = [
  { value: "", label: "All statuses" },
  { value: "uploaded", label: "Queued" },
  { value: "processing", label: "Processing" },
  { value: "processed", label: "Processed" },
  { value: "failed", label: "Failed" },
];

export default function DocumentsPage() {
  const router = useRouter();
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState<DocumentStatus | "">("");
  const [sortBy, setSortBy] = useState("uploaded_at");
  const [sortDir, setSortDir] = useState<SortDir>("desc");

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    listDocuments({ status: statusFilter, sortBy, sortDir, pageSize: 100 })
      .then((data) => {
        setDocuments(data.items);
        setTotal(data.total);
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load."),
      )
      .finally(() => setLoading(false));
  }, [statusFilter, sortBy, sortDir]);

  useEffect(() => {
    load();
  }, [load]);

  const toggleSort = (key: string) => {
    if (sortBy === key) {
      setSortDir((dir) => (dir === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(key);
      setSortDir("desc");
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-8 py-8">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Documents</h1>
          <p className="mt-1 text-sm text-slate-500">
            {total} contract{total === 1 ? "" : "s"} in your portfolio
          </p>
        </div>
        <Link
          href="/upload"
          className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-brand-700"
        >
          Upload contract
        </Link>
      </div>

      <div className="mb-4">
        <select
          value={statusFilter}
          onChange={(e) =>
            setStatusFilter(e.target.value as DocumentStatus | "")
          }
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
        >
          {STATUS_FILTERS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        {loading ? (
          <Spinner label="Loading documents…" />
        ) : error ? (
          <div className="px-6 py-12 text-center text-sm text-rose-600">
            {error}
          </div>
        ) : documents.length === 0 ? (
          <div className="px-6 py-16 text-center">
            <p className="text-sm text-slate-500">
              No documents match this view.
            </p>
            <Link
              href="/upload"
              className="mt-3 inline-block rounded-lg border border-brand-200 bg-brand-50 px-4 py-2 text-sm font-medium text-brand-700 hover:bg-brand-100"
            >
              Upload a contract
            </Link>
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
                {COLUMNS.map((col) => (
                  <th key={col.key} className="px-5 py-3">
                    {col.sortable ? (
                      <button
                        onClick={() => toggleSort(col.key)}
                        className="flex items-center gap-1 hover:text-slate-800"
                      >
                        {col.label}
                        <span className="text-slate-400">
                          {sortBy === col.key
                            ? sortDir === "asc"
                              ? "▲"
                              : "▼"
                            : "↕"}
                        </span>
                      </button>
                    ) : (
                      col.label
                    )}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {documents.map((doc) => (
                <tr
                  key={doc.id}
                  onClick={() => router.push(`/documents/${doc.id}`)}
                  className="cursor-pointer transition-colors hover:bg-slate-50"
                >
                  <td className="max-w-xs px-5 py-3.5">
                    <p className="truncate font-medium text-slate-800">
                      {doc.original_filename}
                    </p>
                    <p className="text-xs uppercase text-slate-400">
                      {doc.file_type}
                    </p>
                  </td>
                  <td className="px-5 py-3.5">
                    <StatusBadge status={doc.status} />
                  </td>
                  <td className="px-5 py-3.5 text-slate-600">
                    {doc.page_count ?? "—"}
                  </td>
                  <td className="px-5 py-3.5 text-slate-600">
                    {formatBytes(doc.file_size)}
                  </td>
                  <td className="px-5 py-3.5 text-slate-600">
                    {formatDate(doc.uploaded_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
