import { useState } from "react"
import { ChevronDown } from "lucide-react"
import type { CitationItem } from "@/types/chat"

interface CitationCardProps {
  citation: CitationItem
  index: number
}

export function CitationCard({ citation, index }: CitationCardProps) {
  const [expanded, setExpanded] = useState(false)

  return (
    <div className="rounded-lg border border-[var(--color-border)] text-xs transition-colors duration-200 hover:border-[var(--color-accent)]/60">
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left transition-opacity hover:opacity-85"
      >
        <span className="font-medium">
          [{index}] {citation.doc_title} &middot; Page {citation.page}
        </span>
        <span className="flex shrink-0 items-center gap-1 text-[11px] text-[var(--color-muted-foreground)]">
          <span>{citation.content_type === "table" ? "Table" : "Text"}</span>
          <ChevronDown
            className={`h-3.5 w-3.5 transition-transform duration-200 ${expanded ? "rotate-180" : ""}`}
          />
        </span>
      </button>

      {expanded && (
        <div className="animate-fade-up border-t border-[var(--color-border)] px-3 py-2 text-[11px] leading-relaxed text-[var(--color-muted-foreground)]">
          <div className="mb-1 font-medium text-[var(--color-foreground)]">
            Section: {citation.section}
          </div>
          <p className="whitespace-pre-wrap">{citation.snippet}...</p>
        </div>
      )}
    </div>
  )
}
