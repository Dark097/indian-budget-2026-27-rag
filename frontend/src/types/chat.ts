export type DocFilter =
  | "all"
  | "budget_speech"
  | "tax_memo"
  | "budget_at_a_glance"
  | "fiscal_policy"

export interface CitationItem {
  doc_id: string
  doc_title: string
  source_file: string
  page: number
  section: string
  content_type: string
  snippet: string
}

export interface ChatResponse {
  session_id: string
  answer: string
  citations: CitationItem[]
  provider: string
  model: string
  total_tokens: number
  fallback_used: boolean
  status: "ok" | "extractive_fallback" | "no_relevant_data"
  cached: boolean
}

export interface DocumentInfo {
  doc_id: string
  doc_title: string
  source_file: string
  chunk_count: number
}

export interface HealthResponse {
  status: string
  embedding_model: string
  index_version: string | null
  chunk_count: number
  startup_seconds: number | null
  rss_mb: number
}

export interface ChatMessage {
  id: string
  role: "user" | "assistant"
  content: string
  citations?: CitationItem[]
  provider?: string
  model?: string
  cached?: boolean
  fallbackUsed?: boolean
  status?: ChatResponse["status"]
}

export interface Conversation {
  id: string
  title: string
  messages: ChatMessage[]
  docFilter: DocFilter
  updatedAt: number
}
