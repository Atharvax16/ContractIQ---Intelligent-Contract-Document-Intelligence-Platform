// Shared TypeScript types — mirror the backend Pydantic schemas.

export type DocumentStatus = "uploaded" | "processing" | "processed" | "failed";
export type FileType = "pdf" | "docx";
export type UserRole = "admin" | "legal" | "viewer";

export interface User {
  id: number;
  email: string;
  role: UserRole;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface DocumentSummary {
  id: number;
  filename: string;
  original_filename: string;
  file_type: FileType;
  file_size: number;
  file_path: string;
  status: DocumentStatus;
  page_count: number | null;
  error_message: string | null;
  uploaded_at: string;
  processed_at: string | null;
}

export interface DocumentChunk {
  id: number;
  chunk_index: number;
  content: string;
  page_number: number;
  start_char: number;
  end_char: number;
  embedding_id: string | null;
  chunk_metadata: Record<string, unknown>;
}

export interface DocumentDetail extends DocumentSummary {
  chunk_count: number;
  chunks: DocumentChunk[];
}

export interface DocumentList {
  items: DocumentSummary[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface DocumentStatusInfo {
  id: number;
  status: DocumentStatus;
  page_count: number | null;
  error_message: string | null;
}

export interface UploadResponse {
  id: number;
  status: DocumentStatus;
  filename: string;
  original_filename: string;
  message: string;
}

export interface DocumentStats {
  total: number;
  by_status: Record<DocumentStatus, number>;
  recent: DocumentSummary[];
}
