import ReactMarkdown from "react-markdown"
import remarkGfm from "remark-gfm"

import { BudgetLogo } from "@/components/Branding/BudgetLogo"
import { CitationCard } from "@/components/CitationCard"
import type { ChatMessage } from "@/types/chat"

interface MessageBubbleProps {
  message: ChatMessage
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === "user"

  if (isUser) {
    return (
      <div className="animate-fade-up flex justify-end">
        <div className="max-w-[85%] rounded-2xl bg-[var(--color-primary)] px-4 py-2.5 text-sm leading-relaxed text-[var(--color-background)] sm:max-w-[75%]">
          {message.content}
        </div>
      </div>
    )
  }

  return (
    <div className="animate-fade-up flex items-start justify-start gap-2.5">
      <div className="mt-1 hidden sm:block">
        <BudgetLogo size={26} />
      </div>

      <div className="w-full max-w-[96%] space-y-2.5 rounded-2xl border border-[var(--color-border)] px-4 py-3.5 sm:max-w-[85%]">
        {message.status === "extractive_fallback" && (
          <div className="rounded-md border border-amber-500/40 bg-amber-500/10 px-2.5 py-1 text-[11px]">
            AI summary providers are temporarily busy — showing verified official PDF excerpts.
          </div>
        )}

        <div className="space-y-2.5 text-sm leading-relaxed">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              h1: ({ children }) => <h1 className="mt-3 text-base font-semibold tracking-tight">{children}</h1>,
              h2: ({ children }) => <h2 className="mt-2.5 text-sm font-semibold tracking-tight">{children}</h2>,
              h3: ({ children }) => <h3 className="mt-2 text-sm font-medium">{children}</h3>,
              p: ({ children }) => <p className="leading-relaxed">{children}</p>,
              strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
              em: ({ children }) => <strong className="font-semibold">{children}</strong>,
              ul: ({ children }) => <ul className="list-disc space-y-1 pl-5">{children}</ul>,
              ol: ({ children }) => <ol className="list-decimal space-y-1 pl-5">{children}</ol>,
              li: ({ children }) => <li className="leading-relaxed">{children}</li>,
              table: ({ children }) => (
                <div className="my-2 overflow-x-auto rounded-lg border border-[var(--color-border)]">
                  <table className="w-full border-collapse text-left text-xs">{children}</table>
                </div>
              ),
              thead: ({ children }) => (
                <thead className="border-b border-[var(--color-border)] bg-[var(--color-primary)]/5 font-semibold">
                  {children}
                </thead>
              ),
              th: ({ children }) => <th className="px-3 py-2">{children}</th>,
              td: ({ children }) => (
                <td className="border-t border-[var(--color-border)] px-3 py-2">{children}</td>
              ),
              code: ({ className, children }) => {
                const isBlock = Boolean(className)
                if (isBlock) {
                  return (
                    <pre className="my-2 overflow-x-auto rounded-lg border border-[var(--color-border)] bg-[var(--color-primary)]/5 p-3 font-mono text-xs">
                      <code>{children}</code>
                    </pre>
                  )
                }
                return (
                  <code className="rounded bg-[var(--color-primary)]/10 px-1.5 py-0.5 font-mono text-xs">
                    {children}
                  </code>
                )
              },
              blockquote: ({ children }) => (
                <blockquote className="border-l-2 border-[var(--color-primary)]/40 pl-3 text-[var(--color-muted-foreground)]">
                  {children}
                </blockquote>
              ),
            }}
          >
            {message.content}
          </ReactMarkdown>
        </div>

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
      </div>
    </div>
  )
}
