import type {
  Citation,
  Conversation,
  ConversationSummary,
  Document,
  Project,
  RevisionComparison,
} from "@/lib/types";

const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000").replace(
  /\/$/,
  "",
);

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      cache: "no-store",
    });
  } catch {
    throw new ApiError(
      "Não foi possível conectar à API. Verifique se o backend está em execução.",
      0,
    );
  }

  if (!response.ok) {
    let message = `A solicitação falhou (${response.status}).`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) message = body.detail;
    } catch {
      // Keep the HTTP status message when the API response is not JSON.
    }
    throw new ApiError(message, response.status);
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export function listProjects(): Promise<Project[]> {
  return request("/api/v1/projects?offset=0&limit=100");
}

export function getProject(projectId: string): Promise<Project> {
  return request(`/api/v1/projects/${projectId}`);
}

export function createProject(data: {
  name: string;
  code: string;
  area?: string;
  description?: string;
}): Promise<Project> {
  return request("/api/v1/projects", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

export function updateProject(
  projectId: string,
  data: {
    name: string;
    area?: string | null;
    description?: string | null;
  },
): Promise<Project> {
  return request(`/api/v1/projects/${projectId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

export function listDocuments(projectId: string): Promise<Document[]> {
  return request(`/api/v1/projects/${projectId}/documents?offset=0&limit=100`);
}

export function getDocument(documentId: string): Promise<Document> {
  return request(`/api/v1/documents/${documentId}`);
}

export function uploadDocument(
  projectId: string,
  file: File,
  name: string,
  revisionNumber: string,
): Promise<Document> {
  const form = new FormData();
  form.set("file", file);
  form.set("name", name);
  form.set("revision_number", revisionNumber);
  return request(`/api/v1/projects/${projectId}/documents`, {
    method: "POST",
    body: form,
  });
}

export function uploadRevision(
  documentId: string,
  file: File,
  revisionNumber: string,
): Promise<Document> {
  const form = new FormData();
  form.set("file", file);
  form.set("revision_number", revisionNumber);
  return request(`/api/v1/documents/${documentId}/revisions`, {
    method: "POST",
    body: form,
  });
}

export function askQuestion(
  projectId: string,
  payload: {
    question: string;
    conversation_id?: string;
  },
): Promise<{ conversation_id: string; message_id: string; answer: string; sources: Citation[] }> {
  return request(`/api/v1/projects/${projectId}/questions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function listConversations(projectId: string): Promise<ConversationSummary[]> {
  return request(`/api/v1/projects/${projectId}/conversations?offset=0&limit=50`);
}

export function getConversation(
  projectId: string,
  conversationId: string,
): Promise<Conversation> {
  return request(`/api/v1/projects/${projectId}/conversations/${conversationId}`);
}

export function compareRevisions(
  projectId: string,
  documentId: string,
  oldRevisionId: string,
  newRevisionId: string,
): Promise<RevisionComparison> {
  return request(`/api/v1/projects/${projectId}/documents/${documentId}/comparisons`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      old_revision_id: oldRevisionId,
      new_revision_id: newRevisionId,
    }),
  });
}

export function documentDownloadUrl(documentId: string, revisionId: string): string {
  return `${API_BASE}/api/v1/documents/${documentId}/revisions/${revisionId}/download`;
}

export function formatDate(value: string): string {
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "medium",
  }).format(new Date(value));
}
