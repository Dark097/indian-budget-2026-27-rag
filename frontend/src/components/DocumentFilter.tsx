import type { DocFilter, DocumentInfo } from "@/types/chat"

interface DocumentFilterProps {
  selected: DocFilter
  onSelect: (filter: DocFilter) => void
  documents: DocumentInfo[]
}

const DEFAULT_LABELS: Record<DocFilter, string> = {
  all: "All Documents",
  budget_speech: "Budget Speech",
  tax_memo: "Tax Memorandum",
  budget_at_a_glance: "Budget at a Glance",
  fiscal_policy: "Fiscal Policy (FRBM)",
}

export function DocumentFilter({ selected, onSelect, documents }: DocumentFilterProps) {
  const counts = new Map(documents.map((d) => [d.doc_id, d.chunk_count]))
  const options: DocFilter[] = [
    "all",
    "budget_speech",
    "tax_memo",
    "budget_at_a_glance",
    "fiscal_policy",
  ]

  return (
    <div className="flex flex-wrap items-center gap-1.5">
      {options.map((key) => {
        const active = selected === key
        const count = counts.get(key)
        return (
          <button
            key={key}
            type="button"
            onClick={() => onSelect(key)}
            className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
              active
                ? "border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-background)]"
                : "border-[var(--color-border)] text-[var(--color-muted-foreground)] hover:text-[var(--color-foreground)]"
            }`}
          >
            {DEFAULT_LABELS[key]}
            {count !== undefined && <span className="ml-1 opacity-70">({count})</span>}
          </button>
        )
      })}
    </div>
  )
}
