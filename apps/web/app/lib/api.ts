const API_BASE = process.env.NEXT_PUBLIC_API_URL || "";

export interface QueryRequest {
  question: string;
  top_k?: number;
}

export interface EvidenceChunk {
  chunk_id: string;
  citation_label: string;
  text: string;
  parent_section_id: string;
  score: number;
}

export interface AnswerResponse {
  status: string;
  answer_markdown: string;
  citations: Array<{ chunk_id: string; citation_label: string }>;
  limitations: string[];
  reasoning_summary: string;
  query_id: string;
  evidence_chunks: EvidenceChunk[];
}

export interface FeedbackRequest {
  query_id: string;
  question: string;
  answer_status: string;
  is_useful: boolean;
  is_grounded: boolean;
  comment: string;
}

export interface UploadResponse {
  document_id: string;
  filename: string;
  title_number: number;
  status: string;
  message: string;
}

export async function submitQuery(
  request: QueryRequest,
): Promise<AnswerResponse> {
  const res = await fetch(`${API_BASE}/api/v1/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });

  if (!res.ok) {
    const errorBody = await res.text();
    throw new Error(
      `Query failed (${res.status}): ${errorBody || res.statusText}`,
    );
  }

  return res.json();
}

export async function submitFeedback(
  request: FeedbackRequest,
): Promise<{ success: boolean; message: string }> {
  const res = await fetch(`${API_BASE}/api/v1/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });

  if (!res.ok) {
    const errorBody = await res.text();
    throw new Error(
      `Feedback submission failed (${res.status}): ${errorBody || res.statusText}`,
    );
  }

  return res.json();
}

export async function uploadDocument(
  file: File,
  titleNumber: number,
): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("title_number", String(titleNumber));

  const res = await fetch(`${API_BASE}/api/v1/upload`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const errorBody = await res.text();
    let detail = errorBody;
    try {
      const parsed = JSON.parse(errorBody);
      detail = parsed.detail || errorBody;
    } catch {
      // use raw body
    }
    const err = new Error(detail);
    (err as UploadError).statusCode = res.status;
    throw err;
  }

  return res.json();
}

export interface UploadError extends Error {
  statusCode?: number;
}

export interface DocumentInfo {
  document_id: string;
  source_filename: string | null;
  title_year: number | null;
  title_number: number | null;
  status: string;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface DocumentsListResponse {
  documents: DocumentInfo[];
  total: number;
}

export async function listDocuments(): Promise<DocumentsListResponse> {
  const res = await fetch(`${API_BASE}/api/v1/documents`);

  if (!res.ok) {
    const errorBody = await res.text();
    throw new Error(
      `Failed to list documents (${res.status}): ${errorBody || res.statusText}`,
    );
  }

  return res.json();
}

export async function checkHealth(): Promise<{ status: string }> {
  const res = await fetch(`${API_BASE}/health`);

  if (!res.ok) {
    throw new Error(`Health check failed (${res.status})`);
  }

  return res.json();
}
