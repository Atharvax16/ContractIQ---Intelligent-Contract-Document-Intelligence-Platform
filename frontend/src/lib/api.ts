// Typed API client for the ContractIQ backend.
import { clearAuth, getToken } from "@/lib/auth";
import type {
  DocumentDetail,
  DocumentList,
  DocumentStats,
  DocumentStatus,
  DocumentStatusInfo,
  TokenResponse,
  UploadResponse,
} from "@/types";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function extractDetail(body: unknown, fallback: string): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((e) =>
          e && typeof e === "object" && "msg" in e
            ? String((e as { msg: unknown }).msg)
            : "Invalid input",
        )
        .join("; ");
    }
  }
  return fallback;
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...options, headers });
  } catch {
    throw new ApiError("Could not reach the server. Is the backend running?", 0);
  }

  if (response.status === 401) {
    clearAuth();
    if (typeof window !== "undefined" && window.location.pathname !== "/login") {
      window.location.href = "/login";
    }
    throw new ApiError("Your session has expired. Please log in again.", 401);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  let body: unknown = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }

  if (!response.ok) {
    throw new ApiError(
      extractDetail(body, `Request failed (${response.status})`),
      response.status,
    );
  }

  return body as T;
}

function jsonPost<T>(path: string, payload: unknown): Promise<T> {
  return request<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

// ── Auth ───────────────────────────────────────────────────────

export function register(email: string, password: string): Promise<TokenResponse> {
  return jsonPost<TokenResponse>("/api/auth/register", { email, password });
}

export function login(email: string, password: string): Promise<TokenResponse> {
  return jsonPost<TokenResponse>("/api/auth/login", { email, password });
}

// ── Documents ──────────────────────────────────────────────────

export interface ListParams {
  status?: DocumentStatus | "";
  page?: number;
  pageSize?: number;
  sortBy?: string;
  sortDir?: "asc" | "desc";
}

export function listDocuments(params: ListParams = {}): Promise<DocumentList> {
  const query = new URLSearchParams();
  if (params.status) query.set("status", params.status);
  query.set("page", String(params.page ?? 1));
  query.set("page_size", String(params.pageSize ?? 50));
  query.set("sort_by", params.sortBy ?? "uploaded_at");
  query.set("sort_dir", params.sortDir ?? "desc");
  return request<DocumentList>(`/api/documents?${query.toString()}`);
}

export function getDocument(id: number | string): Promise<DocumentDetail> {
  return request<DocumentDetail>(`/api/documents/${id}`);
}

export function getDocumentStatus(
  id: number | string,
): Promise<DocumentStatusInfo> {
  return request<DocumentStatusInfo>(`/api/documents/${id}/status`);
}

export function getStats(): Promise<DocumentStats> {
  return request<DocumentStats>("/api/documents/stats");
}

// Upload uses XHR so we can report upload progress.
export function uploadDocument(
  file: File,
  onProgress?: (percent: number) => void,
): Promise<UploadResponse> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_URL}/api/documents/upload`);

    const token = getToken();
    if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && onProgress) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    };

    xhr.onload = () => {
      let body: unknown = null;
      try {
        body = JSON.parse(xhr.responseText);
      } catch {
        body = null;
      }
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(body as UploadResponse);
      } else if (xhr.status === 401) {
        clearAuth();
        reject(new ApiError("Your session has expired. Please log in again.", 401));
      } else {
        reject(
          new ApiError(extractDetail(body, "Upload failed."), xhr.status),
        );
      }
    };

    xhr.onerror = () =>
      reject(new ApiError("Network error during upload.", 0));

    const form = new FormData();
    form.append("file", file);
    xhr.send(form);
  });
}
