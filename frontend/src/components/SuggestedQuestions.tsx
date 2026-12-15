interface SuggestedQuestionsProps {
  onSelect: (question: string) => void
  disabled: boolean
}

const STARTER_PROMPTS = [
  "What is the fiscal deficit target for FY 2026–27?",
  "What are the income tax slab rates under Section 115BAC?",
  "What is the total expenditure and capital expenditure in BE 2026–27?",
  "What major announcements were made for Yuva Shakti and employment?",
]

export function SuggestedQuestions({ onSelect, disabled }: SuggestedQuestionsProps) {
  return (
    <div className="mx-auto max-w-2xl py-8 text-center">
      <h2 className="text-lg font-semibold tracking-tight sm:text-xl">
        Ask anything about the Union Budget 2026–27
      </h2>
      <p className="mt-1.5 text-sm text-[var(--color-muted-foreground)]">
        Answers are strictly grounded in the 4 official budget documents with exact page citations.
      </p>
      <div className="mt-6 grid gap-2.5 text-left sm:grid-cols-2">
        {STARTER_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            type="button"
            disabled={disabled}
            onClick={() => onSelect(prompt)}
            className="rounded-xl border border-[var(--color-border)] p-3.5 text-xs leading-relaxed transition-colors hover:border-[var(--color-primary)] disabled:opacity-50 sm:text-sm"
          >
            {prompt}
          </button>
        ))}
      </div>
    </div>
  )
}
