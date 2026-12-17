import { useEffect, useState } from "react"

import { ChatWindow } from "@/components/ChatWindow"
import { DocumentFilter } from "@/components/DocumentFilter"
import { Footer } from "@/components/Footer/Footer"
import { Header } from "@/components/Header"
import { ChatSidebar } from "@/components/Sidebar/ChatSidebar"
import { StatusBanner } from "@/components/StatusBanner"
import { ApiError, checkHealth, clearSession, fetchDocuments, sendChatMessage } from "@/services/api"
import type { ChatMessage, Conversation, DocFilter, DocumentInfo } from "@/types/chat"
import {
  createEmptyConversation,
  loadActiveSessionId,
  loadConversations,
  saveActiveSessionId,
  saveConversations,
  upsertConversationMessages,
} from "@/utils/chatStorage"

export default function App() {
  const [isDark, setIsDark] = useState(false)
  const [isSidebarOpen, setIsSidebarOpen] = useState(() =>
    typeof window !== "undefined" ? window.innerWidth >= 1024 : true,
  )
  const [conversations, setConversations] = useState<Conversation[]>(() => loadConversations())
  const [sessionId, setSessionId] = useState<string>(() => {
    const savedActive = loadActiveSessionId()
    const loaded = loadConversations()
    if (savedActive && loaded.some((c) => c.id === savedActive)) return savedActive
    if (loaded.length > 0) return loaded[0].id
    return createEmptyConversation().id
  })

  const activeConv = conversations.find((c) => c.id === sessionId)
  const [docFilter, setDocFilter] = useState<DocFilter>(() => activeConv?.docFilter ?? "all")
  const [messages, setMessages] = useState<ChatMessage[]>(() => activeConv?.messages ?? [])
  const [documents, setDocuments] = useState<DocumentInfo[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [backendState, setBackendState] = useState<"waking" | "ready" | "error">("waking")
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  useEffect(() => {
    document.documentElement.classList.toggle("dark", isDark)
  }, [isDark])

  useEffect(() => {
    saveActiveSessionId(sessionId)
  }, [sessionId])

  useEffect(() => {
    saveConversations(conversations)
  }, [conversations])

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
    const nextWithUser = [...messages, userMsg]
    setMessages(nextWithUser)
    setConversations((prev) => upsertConversationMessages(prev, sessionId, nextWithUser, docFilter))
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
      const nextWithAssistant = [...nextWithUser, assistantMsg]
      setMessages(nextWithAssistant)
      setConversations((prev) =>
        upsertConversationMessages(prev, sessionId, nextWithAssistant, docFilter),
      )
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
    const fresh = createEmptyConversation(docFilter)
    setSessionId(fresh.id)
    setMessages([])
    setErrorMessage(null)
    if (window.innerWidth < 1024) setIsSidebarOpen(false)
    try {
      await clearSession(oldId)
    } catch {
      // Ignore cleanup errors on already-expired sessions
    }
  }

  const handleSelectConversation = (id: string) => {
    const target = conversations.find((c) => c.id === id)
    if (!target) return
    setSessionId(target.id)
    setMessages(target.messages)
    setDocFilter(target.docFilter)
    setErrorMessage(null)
    if (window.innerWidth < 1024) setIsSidebarOpen(false)
  }

  const handleRenameConversation = (id: string, newTitle: string) => {
    setConversations((prev) =>
      prev.map((c) => (c.id === id ? { ...c, title: newTitle, updatedAt: Date.now() } : c)),
    )
  }

  const handleDeleteConversation = async (id: string) => {
    const remaining = conversations.filter((c) => c.id !== id)
    setConversations(remaining)
    if (id === sessionId) {
      if (remaining.length > 0) {
        setSessionId(remaining[0].id)
        setMessages(remaining[0].messages)
        setDocFilter(remaining[0].docFilter)
      } else {
        const fresh = createEmptyConversation(docFilter)
        setSessionId(fresh.id)
        setMessages([])
      }
    }
    try {
      await clearSession(id)
    } catch {
      // Ignore cleanup errors
    }
  }

  return (
    <div className="flex min-h-screen bg-[var(--color-background)] text-[var(--color-foreground)]">
      <ChatSidebar
        conversations={conversations}
        activeId={sessionId}
        isOpen={isSidebarOpen}
        onToggleOpen={() => setIsSidebarOpen((o) => !o)}
        onSelect={handleSelectConversation}
        onNewChat={handleNewChat}
        onRename={handleRenameConversation}
        onDelete={handleDeleteConversation}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <Header
          isDark={isDark}
          onToggleTheme={() => setIsDark((d) => !d)}
          onNewChat={handleNewChat}
          hasMessages={messages.length > 0}
          isSidebarOpen={isSidebarOpen}
          onToggleSidebar={() => setIsSidebarOpen((o) => !o)}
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

        <Footer />
      </div>
    </div>
  )
}
