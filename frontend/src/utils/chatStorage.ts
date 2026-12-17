import type { ChatMessage, Conversation, DocFilter } from "@/types/chat"

const STORAGE_KEY = "budget_rag_conversations_v1"
const ACTIVE_KEY = "budget_rag_active_session_v1"
const MAX_STORED_CONVERSATIONS = 30

export function generateTitleFromMessage(text: string): string {
  const cleaned = text.replace(/\s+/g, " ").trim()
  if (!cleaned) return "New Chat"
  return cleaned.length > 42 ? `${cleaned.slice(0, 42).trim()}...` : cleaned
}

export function createEmptyConversation(docFilter: DocFilter = "all"): Conversation {
  return {
    id: crypto.randomUUID(),
    title: "New Chat",
    messages: [],
    docFilter,
    updatedAt: Date.now(),
  }
}

export function loadConversations(): Conversation[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    if (!Array.isArray(parsed)) return []
    return parsed as Conversation[]
  } catch {
    return []
  }
}

export function saveConversations(conversations: Conversation[]): void {
  try {
    const trimmed = [...conversations]
      .sort((a, b) => b.updatedAt - a.updatedAt)
      .slice(0, MAX_STORED_CONVERSATIONS)
    localStorage.setItem(STORAGE_KEY, JSON.stringify(trimmed))
  } catch {
    // Ignore storage quota errors cleanly
  }
}

export function loadActiveSessionId(): string | null {
  try {
    return localStorage.getItem(ACTIVE_KEY)
  } catch {
    return null
  }
}

export function saveActiveSessionId(id: string): void {
  try {
    localStorage.setItem(ACTIVE_KEY, id)
  } catch {
    // Ignore storage errors
  }
}

export function upsertConversationMessages(
  conversations: Conversation[],
  sessionId: string,
  messages: ChatMessage[],
  docFilter: DocFilter,
): Conversation[] {
  const firstUser = messages.find((m) => m.role === "user")
  const existing = conversations.find((c) => c.id === sessionId)
  const title =
    existing && existing.title !== "New Chat"
      ? existing.title
      : firstUser
        ? generateTitleFromMessage(firstUser.content)
        : "New Chat"

  const updatedConv: Conversation = {
    id: sessionId,
    title,
    messages,
    docFilter,
    updatedAt: Date.now(),
  }

  const others = conversations.filter((c) => c.id !== sessionId)
  return [updatedConv, ...others]
}
