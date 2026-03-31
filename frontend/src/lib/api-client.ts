import type {
  CaseSnapshotResponse,
  DemoCaseMeta,
  ExecutionSnapshotResponse,
  GenerateReportPayload,
  GenerateReportResponse,
  InputDocument,
  ListDemoCasesResponse,
  RunDemoCasePayload,
  RunDemoCaseResponse,
  RunFullGraphPayload,
  RunFullGraphResponse,
  UploadDocumentsPayload,
  UploadDocumentsResponse,
} from "@/types/report";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(`API ${status}: ${detail}`);
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!res.ok) {
    let detail = `请求失败(${res.status})`;
    try {
      const body = (await res.json()) as { detail?: string };
      if (body.detail) {
        detail = body.detail;
      }
    } catch {
      // ignore JSON parsing errors and keep default message
    }
    throw new ApiError(res.status, detail);
  }

  return (await res.json()) as T;
}

export async function runFullGraph(
  payload: RunFullGraphPayload,
  options?: { mode?: "mock" | "real" }
): Promise<RunFullGraphResponse> {
  const mode = options?.mode ?? "mock";
  return request<RunFullGraphResponse>(`/run-full-graph?mode=${mode}`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function generateReport(payload: GenerateReportPayload): Promise<GenerateReportResponse> {
  return request<GenerateReportResponse>("/generate-report", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function listDemoCases(): Promise<DemoCaseMeta[]> {
  const data = await request<ListDemoCasesResponse>("/demo-cases");
  return data.items;
}

export async function runDemoCase(payload: RunDemoCasePayload): Promise<RunDemoCaseResponse> {
  return request<RunDemoCaseResponse>("/run-demo-case", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Convert browser File objects into backend-compatible InputDocument payloads.
 *
 * For MVP stage we only read text-like files into `content_text`.
 */
export async function buildInputDocumentsFromFiles(files: File[]): Promise<InputDocument[]> {
  const docs: InputDocument[] = [];
  for (const file of files) {
    let contentText = "";
    const isTextFile =
      file.type.startsWith("text/") || file.name.endsWith(".txt") || file.name.endsWith(".md");

    if (isTextFile) {
      try {
        contentText = await file.text();
      } catch {
        contentText = "";
      }
    }

    docs.push({
      document_id: crypto.randomUUID(),
      filename: file.name,
      mime_type: file.type || "application/octet-stream",
      content_text: contentText,
      source_kind: "upload",
    });
  }
  return docs;
}

async function uploadDocumentsByPayload(payload: UploadDocumentsPayload): Promise<UploadDocumentsResponse> {
  return request<UploadDocumentsResponse>("/upload", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function uploadRealFiles(
  files: File[],
  options: { caseId: string; userId?: string }
): Promise<UploadDocumentsResponse> {
  const formData = new FormData();
  formData.append("case_id", options.caseId);
  if (options.userId) {
    formData.append("user_id", options.userId);
  }
  for (const file of files) {
    formData.append("files", file);
  }

  const res = await fetch(`${API_BASE}/upload-real-files`, {
    method: "POST",
    body: formData,
    cache: "no-store",
  });

  if (!res.ok) {
    let detail = `请求失败(${res.status})`;
    try {
      const body = (await res.json()) as { detail?: string };
      if (body.detail) {
        detail = body.detail;
      }
    } catch {
      // ignore JSON parsing errors and keep default message
    }
    throw new ApiError(res.status, detail);
  }

  return (await res.json()) as UploadDocumentsResponse;
}

export async function getCaseSnapshot(caseId: string): Promise<CaseSnapshotResponse> {
  return request<CaseSnapshotResponse>(`/case/${encodeURIComponent(caseId)}`);
}

export async function submitReviewApproval(payload: {
  executionId: string;
  reviewer?: string;
  notes?: string;
  fieldOverrides?: Record<string, unknown>;
}): Promise<ExecutionSnapshotResponse> {
  return request<ExecutionSnapshotResponse>("/review/submit", {
    method: "POST",
    body: JSON.stringify({
      execution_id: payload.executionId,
      reviewer: payload.reviewer ?? "frontend_user",
      decision: "approved",
      notes: payload.notes ?? "approved_from_report_page",
      field_overrides: payload.fieldOverrides ?? {},
    }),
  });
}

export async function resumeReviewExecution(executionId: string): Promise<ExecutionSnapshotResponse> {
  return request<ExecutionSnapshotResponse>("/review/resume", {
    method: "POST",
    body: JSON.stringify({ execution_id: executionId }),
  });
}

export function uploadDocuments(payload: UploadDocumentsPayload): Promise<UploadDocumentsResponse>;
export function uploadDocuments(
  files: File[],
  options: { caseId: string; userId?: string }
): Promise<UploadDocumentsResponse>;

/**
 * Upload documents API adapter.
 *
 * Supported signatures:
 * 1) uploadDocuments({ case_id, documents, user_id? })
 * 2) uploadDocuments(files, { caseId, userId? })
 */
export async function uploadDocuments(
  payloadOrFiles: UploadDocumentsPayload | File[],
  options?: { caseId: string; userId?: string }
): Promise<UploadDocumentsResponse> {
  if (Array.isArray(payloadOrFiles)) {
    if (!options) {
      throw new Error("uploadDocuments(files) 需要提供 caseId 参数");
    }
    const documents = await buildInputDocumentsFromFiles(payloadOrFiles);
    return uploadDocumentsByPayload({
      case_id: options.caseId,
      user_id: options.userId,
      documents,
    });
  }

  return uploadDocumentsByPayload(payloadOrFiles);
}
