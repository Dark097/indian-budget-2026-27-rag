import { CitationCard } from "@/components/CitationCard"
import type { ChatMessage } from "@/types/chat"

interface MessageBubbleProps {
  message: ChatMessage
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === "user"

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] rounded-2xl bg-[var(--color-primary)] px-4 py-2.5 text-sm leading-relaxed text-[var(--color-background)] sm:max-w-[75%]">
          {message.content}
        </div>
      </div>
    )
  }

  return (
    <div className="flex justify-start">
      <div className="w-full max-w-[92%] space-y-2.5 rounded-2xl border border-[var(--color-border)] px-4 py-3.5 sm:max-w-[85%]">
        {message.status === "extractive_fallback" && (
          <div className="rounded-md border border-amber-500/40 bg-amber-500/10 px-2.5 py-1 text-[11px]">
            AI summary providers are temporarily busy — showing verified official PDF excerpts.
          </div>
        )}

        <div className="whitespace-pre-wrap text-sm leading-relaxed">{message.content}</div>

        {message.citations && message.citations.length > 0 && (
          <div className="space-y-1.5 pt-2">
            <div className="text-[11px] font-medium uppercase tracking-wider text-[var(--color-muted-foreground)]">
              Verified Sources ({message.citations.length})
            </div>
            <div className="grid gap-1.5 sm:grid-cols-2">
              {message.citations.map((cit, i) => (
                <CitationCard key={`${cit.doc_id}-${cit.page}`} citation={cit} index={i + 1} />
              ))}
            </div>
          </div>
        )}

        <div className="flex flex-wrap items-center gap-2 pt-1 text-[11px] text-[var(--color-muted-foreground)]">
          {message.provider && message.provider !== "none" && (
            <span>
              Model: {message.provider}:{message.model}
            </span>
          )}
          {message.cached && <span>&middot; Cached</span>}
          {message.fallbackUsed && <span>&middot; Fallback active</span>}
        </div>
      </div>
    </div>
  )
}
