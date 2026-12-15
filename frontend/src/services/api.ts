import type { ChatResponse, DocFilter, DocumentInfo, HealthResponse } from "@/types/chat"

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/+$/, "")

export class ApiError extends Error {
  statusCode: number
  errorCode: string

  constructor(message: string, statusCode = 500, errorCode = "API_ERROR") {
    super(message)
    this.statusCode = statusCode
    this.errorCode = errorCode
  }
}

async function fetchWithTimeout(url: string, init: RequestInit = {}, timeoutMs = 65000): Promise<Response> {
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), timeoutMs)
  try {
    return await fetch(url, { ...init, signal: controller.signal })
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiError("The server took too long to respond. Please try again.", 504, "TIMEOUT")
    }
    throw new ApiError("Unable to reach the backend server. It may still be waking up.", 503, "NETWORK_ERROR")
  } finally {
    window.clearTimeout(timer)
  }
}

async function parseJsonOrThrow<T>(resp: Response): Promise<T> {
  let data: unknown = null
  try {
    data = await resp.json()
  } catch {
    data = null
  }
  if (!resp.ok) {
    const errObj = (data && typeof data === "object" ? data : {}) as Record<string, unknown>
    const msg = typeof errObj.message === "string" ? errObj.message : `Request failed (${resp.status})`
    const code = typeof errObj.error_code === "string" ? errObj.error_code : "HTTP_ERROR"
    throw new ApiError(msg, resp.status, code)
  }
  return data as T
}

export async function checkHealth(): Promise<HealthResponse> {
  const resp = await fetchWithTimeout(`${API_BASE}/api/health`, {}, 65000)
  return parseJsonOrThrow<HealthResponse>(resp)
}

export async function fetchDocuments(): Promise<DocumentInfo[]> {
  const resp = await fetchWithTimeout(`${API_BASE}/api/documents`, {}, 20000)
  return parseJsonOrThrow<DocumentInfo[]>(resp)
}

export async function sendChatMessage(
  sessionId: string,
  message: string,
  docFilter: DocFilter,
): Promise<ChatResponse> {
  const resp = await fetchWithTimeout(
    `${API_BASE}/api/chat`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: sessionId,
        message,
        doc_filter: docFilter,
      }),
    },
    65000,
  )
  return parseJsonOrThrow<ChatResponse>(resp)
}

export async function clearSession(sessionId: string): Promise<void> {
  await fetchWithTimeout(`${API_BASE}/api/session/${encodeURIComponent(sessionId)}`, {
    method: "DELETE",
  }, 10000)
}
