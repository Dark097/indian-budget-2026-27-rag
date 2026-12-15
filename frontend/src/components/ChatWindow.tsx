import { useEffect, useRef, useState } from "react"
import type { FormEvent } from "react"

import { MessageBubble } from "@/components/MessageBubble"
import { SuggestedQuestions } from "@/components/SuggestedQuestions"
import type { ChatMessage } from "@/types/chat"

interface ChatWindowProps {
  messages: ChatMessage[]
  isLoading: boolean
  onSend: (text: string) => void
}

const MAX_CHARS = 500

export function ChatWindow({ messages, isLoading, onSend }: ChatWindowProps) {
  const [input, setInput] = useState("")
  const bottomRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages, isLoading])

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault()
    const trimmed = input.trim()
    if (!trimmed || isLoading || trimmed.length > MAX_CHARS) return
    setInput("")
    onSend(trimmed)
  }

  return (
    <div className="flex flex-1 flex-col justify-between gap-4">
      <div className="flex-1 space-y-4">
        {messages.length === 0 ? (
          <SuggestedQuestions onSelect={onSend} disabled={isLoading} />
        ) : (
          messages.map((msg) => <MessageBubble key={msg.id} message={msg} />)
        )}

        {isLoading && (
          <div className="flex justify-start">
            <div className="rounded-2xl border border-[var(--color-border)] px-4 py-3 text-xs text-[var(--color-muted-foreground)]">
              Searching Budget 2026–27 documents...
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form
        onSubmit={handleSubmit}
        className="sticky bottom-0 border-t border-[var(--color-border)] bg-[var(--color-background)]/95 py-3 backdrop-blur-md"
      >
        <div className="flex items-end gap-2">
          <div className="relative flex-1">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              maxLength={MAX_CHARS}
              placeholder="Ask about tax slabs, fiscal deficit, schemes, or allocations..."
              disabled={isLoading}
              className="w-full rounded-xl border border-[var(--color-border)] bg-transparent px-4 py-3 pr-16 text-sm outline-none transition-colors focus:border-[var(--color-primary)] disabled:opacity-50"
            />
            <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-[11px] text-[var(--color-muted-foreground)]">
              {input.length}/{MAX_CHARS}
            </span>
          </div>
          <button
            type="submit"
            disabled={isLoading || !input.trim()}
            className="shrink-0 rounded-xl bg-[var(--color-primary)] px-5 py-3 text-sm font-medium text-[var(--color-background)] transition-opacity hover:opacity-85 disabled:opacity-40"
          >
            Ask
          </button>
        </div>
      </form>
    </div>
  )
}
