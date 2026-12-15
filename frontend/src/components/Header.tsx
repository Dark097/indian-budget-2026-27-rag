interface HeaderProps {
  isDark: boolean
  onToggleTheme: () => void
  onNewChat: () => void
  hasMessages: boolean
}

export function Header({ isDark, onToggleTheme, onNewChat, hasMessages }: HeaderProps) {
  return (
    <header className="sticky top-0 z-20 border-b border-[var(--color-border)] bg-[var(--color-background)]/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-4xl items-center justify-between px-4 py-3.5 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-primary)] text-xs font-bold tracking-tight text-[var(--color-background)]">
            UB
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-sm font-semibold tracking-tight sm:text-base">
                Union Budget 2026–27
              </h1>
              <span className="rounded-full border border-[var(--color-border)] px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider text-[var(--color-muted-foreground)]">
                RAG Assistant
              </span>
            </div>
            <p className="text-xs text-[var(--color-muted-foreground)]">
              Grounded in official Speech, Tax Memo, Budget at a Glance &amp; FRBM PDFs
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {hasMessages && (
            <button
              type="button"
              onClick={onNewChat}
              className="rounded-lg border border-[var(--color-border)] px-3 py-1.5 text-xs font-medium transition-opacity hover:opacity-75"
            >
              New Chat
            </button>
          )}
          <button
            type="button"
            onClick={onToggleTheme}
            aria-label="Toggle color theme"
            className="rounded-lg border border-[var(--color-border)] px-2.5 py-1.5 text-xs font-medium transition-opacity hover:opacity-75"
          >
            {isDark ? "Light" : "Dark"}
          </button>
        </div>
      </div>
    </header>
  )
}
