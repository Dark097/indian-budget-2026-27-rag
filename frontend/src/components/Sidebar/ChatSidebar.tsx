import { useState } from "react"
import { Check, MessageSquare, PanelLeftClose, Pencil, Plus, Trash2, X } from "lucide-react"

import { BudgetLogo } from "@/components/Branding/BudgetLogo"
import type { Conversation } from "@/types/chat"

interface ChatSidebarProps {
  conversations: Conversation[]
  activeId: string
  isOpen: boolean
  onToggleOpen: () => void
  onSelect: (id: string) => void
  onNewChat: () => void
  onRename: (id: string, newTitle: string) => void
  onDelete: (id: string) => void
}

export function ChatSidebar({
  conversations,
  activeId,
  isOpen,
  onToggleOpen,
  onSelect,
  onNewChat,
  onRename,
  onDelete,
}: ChatSidebarProps) {
  const [editingId, setEditingId] = useState<string | null>(null)
  const [draftTitle, setDraftTitle] = useState("")
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null)

  const startRename = (conv: Conversation) => {
    setEditingId(conv.id)
    setDraftTitle(conv.title)
    setConfirmDeleteId(null)
  }

  const commitRename = (id: string) => {
    const trimmed = draftTitle.trim()
    if (trimmed) onRename(id, trimmed.slice(0, 60))
    setEditingId(null)
  }

  return (
    <>
      {/* Mobile backdrop */}
      {isOpen && (
        <div
          onClick={onToggleOpen}
          className="fixed inset-0 z-30 bg-black/40 backdrop-blur-[1px] lg:hidden"
        />
      )}

      <aside
        aria-label="Conversation history"
        className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col border-r border-[var(--color-border)] bg-[var(--color-background)] transition-all duration-200 lg:static lg:z-auto ${
          isOpen ? "translate-x-0" : "-translate-x-full lg:hidden"
        }`}
      >
        <div className="flex items-center justify-between border-b border-[var(--color-border)] px-3.5 py-3">
          <div className="flex items-center gap-2.5">
            <BudgetLogo size={26} />
            <span className="text-xs font-semibold tracking-tight">Budget Chats</span>
          </div>
          <button
            type="button"
            onClick={onToggleOpen}
            aria-label="Collapse sidebar"
            className="rounded-md p-1.5 text-[var(--color-muted-foreground)] transition-colors hover:text-[var(--color-foreground)]"
          >
            <PanelLeftClose className="h-4 w-4" />
          </button>
        </div>

        <div className="p-3">
          <button
            type="button"
            onClick={onNewChat}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-primary)] px-3 py-2 text-xs font-medium text-[var(--color-background)] transition-opacity hover:opacity-85"
          >
            <Plus className="h-3.5 w-3.5" />
            New Chat
          </button>
        </div>

        <div className="flex-1 space-y-1 overflow-y-auto px-2.5 pb-4">
          {conversations.length === 0 ? (
            <p className="px-2 py-6 text-center text-xs text-[var(--color-muted-foreground)]">
              No saved conversations yet.
            </p>
          ) : (
            conversations.map((conv) => {
              const isActive = conv.id === activeId
              const isEditing = editingId === conv.id
              const isDeleting = confirmDeleteId === conv.id

              return (
                <div
                  key={conv.id}
                  className={`group flex items-center justify-between gap-1.5 rounded-lg px-2.5 py-2 text-xs transition-colors ${
                    isActive
                      ? "bg-[var(--color-primary)]/10 font-medium text-[var(--color-foreground)]"
                      : "text-[var(--color-muted-foreground)] hover:bg-[var(--color-primary)]/5 hover:text-[var(--color-foreground)]"
                  }`}
                >
                  {isEditing ? (
                    <div className="flex flex-1 items-center gap-1">
                      <input
                        type="text"
                        value={draftTitle}
                        onChange={(e) => setDraftTitle(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === "Enter") commitRename(conv.id)
                          if (e.key === "Escape") setEditingId(null)
                        }}
                        autoFocus
                        className="w-full rounded border border-[var(--color-border)] bg-transparent px-1.5 py-0.5 text-xs outline-none focus:border-[var(--color-primary)]"
                      />
                      <button
                        type="button"
                        onClick={() => commitRename(conv.id)}
                        aria-label="Save title"
                        className="p-1 hover:opacity-75"
                      >
                        <Check className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ) : isDeleting ? (
                    <div className="flex flex-1 items-center justify-between gap-1">
                      <span className="truncate text-[11px] text-red-500">Delete chat?</span>
                      <div className="flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => {
                            onDelete(conv.id)
                            setConfirmDeleteId(null)
                          }}
                          className="rounded bg-red-500/15 px-1.5 py-0.5 text-[11px] font-medium text-red-500 hover:bg-red-500/25"
                        >
                          Yes
                        </button>
                        <button
                          type="button"
                          onClick={() => setConfirmDeleteId(null)}
                          className="p-0.5 text-[var(--color-muted-foreground)] hover:text-[var(--color-foreground)]"
                          aria-label="Cancel delete"
                        >
                          <X className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                  ) : (
                    <>
                      <button
                        type="button"
                        onClick={() => onSelect(conv.id)}
                        className="flex min-w-0 flex-1 items-center gap-2 text-left"
                      >
                        <MessageSquare className="h-3.5 w-3.5 shrink-0 opacity-70" />
                        <span className="truncate">{conv.title}</span>
                      </button>
                      <div className="flex shrink-0 items-center gap-0.5 opacity-100 transition-opacity sm:opacity-0 sm:group-hover:opacity-100">
                        <button
                          type="button"
                          onClick={() => startRename(conv)}
                          aria-label="Rename chat"
                          className="rounded p-1 hover:bg-[var(--color-border)]/50"
                        >
                          <Pencil className="h-3 w-3" />
                        </button>
                        <button
                          type="button"
                          onClick={() => setConfirmDeleteId(conv.id)}
                          aria-label="Delete chat"
                          className="rounded p-1 hover:bg-red-500/15 hover:text-red-500"
                        >
                          <Trash2 className="h-3 w-3" />
                        </button>
                      </div>
                    </>
                  )}
                </div>
              )
            })
          )}
        </div>
      </aside>
    </>
  )
}
