import { useEffect, useState } from "react"

import { ChatWindow } from "@/components/ChatWindow"
import { DocumentFilter } from "@/components/DocumentFilter"
import { Header } from "@/components/Header"
import { StatusBanner } from "@/components/StatusBanner"
import { ApiError, checkHealth, clearSession, fetchDocuments, sendChatMessage } from "@/services/api"
import type { ChatMessage, DocFilter, DocumentInfo } from "@/types/chat"

function getOrCreateSessionId(): string {
  const existing = sessionStorage.getItem("budget_rag_session_id")
  if (existing) return existing
  const created = crypto.randomUUID()
  sessionStorage.setItem("budget_rag_session_id", created)
  return created
}

export default function App() {
  const [isDark, setIsDark] = useState(false)
  const [sessionId, setSessionId] = useState<string>(() => getOrCreateSessionId())
  const [docFilter, setDocFilter] = useState<DocFilter>("all")
  const [documents, setDocuments] = useState<DocumentInfo[]>([])
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [backendState, setBackendState] = useState<"waking" | "ready" | "error">("waking")
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  useEffect(() => {
    document.documentElement.classList.toggle("dark", isDark)
  }, [isDark])

  // Pre-warm Render Free backend immediately on page load
  useEffect(() => {
    let active = true
    const warmUp = async () => {
      try {
        await checkHealth()
        if (!active) return
        setBackendState("ready")
        const docs = await fetchDocuments()
        if (active) setDocuments(docs)
      } catch (err) {
        if (!active) return
        setBackendState("error")
        setErrorMessage(
          err instanceof ApiError
            ? err.message
            : "Backend is currently unreachable. Please try again shortly.",
        )
      }
    }
    warmUp()
    return () => {
      active = false
    }
  }, [])

  const handleSend = async (text: string) => {
    setErrorMessage(null)
    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: text,
    }
    setMessages((prev) => [...prev, userMsg])
    setIsLoading(true)

    try {
      const resp = await sendChatMessage(sessionId, text, docFilter)
      setBackendState("ready")
      const assistantMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: resp.answer,
        citations: resp.citations,
        provider: resp.provider,
        model: resp.model,
        cached: resp.cached,
        fallbackUsed: resp.fallback_used,
        status: resp.status,
      }
      setMessages((prev) => [...prev, assistantMsg])
    } catch (err) {
      setErrorMessage(
        err instanceof ApiError ? err.message : "Failed to get a response. Please try again.",
      )
    } finally {
      setIsLoading(false)
    }
  }

  const handleNewChat = async () => {
    const oldId = sessionId
    const nextId = crypto.randomUUID()
    sessionStorage.setItem("budget_rag_session_id", nextId)
    setSessionId(nextId)
    setMessages([])
    setErrorMessage(null)
    try {
      await clearSession(oldId)
    } catch {
      // Ignore cleanup errors on already-expired sessions
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-[var(--color-background)] text-[var(--color-foreground)]">
      <Header
        isDark={isDark}
        onToggleTheme={() => setIsDark((d) => !d)}
        onNewChat={handleNewChat}
        hasMessages={messages.length > 0}
      />

      <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-4 px-4 pt-4 sm:px-6">
        <StatusBanner
          backendState={backendState}
          errorMessage={errorMessage}
          onDismissError={() => setErrorMessage(null)}
        />

        <DocumentFilter selected={docFilter} onSelect={setDocFilter} documents={documents} />

        <ChatWindow messages={messages} isLoading={isLoading} onSend={handleSend} />
      </main>
    </div>
  )
}
