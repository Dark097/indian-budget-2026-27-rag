import { useState } from "react"
import type { CitationItem } from "@/types/chat"

interface CitationCardProps {
  citation: CitationItem
  index: number
}

export function CitationCard({ citation, index }: CitationCardProps) {
  const [expanded, setExpanded] = useState(false)

  return (
    <div className="rounded-lg border border-[var(--color-border)] text-xs">
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left hover:opacity-80"
      >
        <span className="font-medium">
          [{index}] {citation.doc_title} &middot; Page {citation.page}
        </span>
        <span className="shrink-0 text-[11px] text-[var(--color-muted-foreground)]">
          {citation.content_type === "table" ? "Table" : "Text"} &middot;{" "}
          {expanded ? "Hide" : "View"}
        </span>
      </button>

      {expanded && (
        <div className="border-t border-[var(--color-border)] px-3 py-2 text-[11px] leading-relaxed text-[var(--color-muted-foreground)]">
          <div className="mb-1 font-medium text-[var(--color-foreground)]">
            Section: {citation.section}
          </div>
          <p className="whitespace-pre-wrap">{citation.snippet}...</p>
        </div>
      )}
    </div>
  )
}
