import { ArrowRight } from "lucide-react"

import { BudgetLogo } from "@/components/Branding/BudgetLogo"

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

const STAGGER_CLASSES = ["stagger-1", "stagger-2", "stagger-3", "stagger-4"]

export function SuggestedQuestions({ onSelect, disabled }: SuggestedQuestionsProps) {
  return (
    <div className="mx-auto max-w-2xl py-6 text-center sm:py-8">
      <div className="animate-fade-up mb-4 flex justify-center">
        <BudgetLogo size={46} animated />
      </div>
      <h2 className="animate-fade-up stagger-1 text-lg font-semibold tracking-tight sm:text-xl">
        Ask anything about the Union Budget 2026–27
      </h2>
      <p className="animate-fade-up stagger-2 mt-1.5 text-sm text-[var(--color-muted-foreground)]">
        Answers are strictly grounded in the 4 official budget documents with exact page citations.
      </p>
      <div className="mt-6 grid gap-2.5 text-left sm:grid-cols-2">
        {STARTER_PROMPTS.map((prompt, idx) => (
          <button
            key={prompt}
            type="button"
            disabled={disabled}
            onClick={() => onSelect(prompt)}
            className={`animate-fade-up ${STAGGER_CLASSES[idx]} group flex items-center justify-between gap-2 rounded-xl border border-[var(--color-border)] p-3.5 text-xs leading-relaxed transition-all duration-200 hover:-translate-y-0.5 hover:border-[var(--color-accent)]/70 hover:shadow-md active:translate-y-0 disabled:opacity-50 sm:text-sm`}
          >
            <span>{prompt}</span>
            <ArrowRight className="h-3.5 w-3.5 shrink-0 text-[var(--color-accent)] opacity-0 transition-all duration-200 group-hover:translate-x-0.5 group-hover:opacity-100" />
          </button>
        ))}
      </div>
    </div>
  )
}
