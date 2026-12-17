import { Moon, PanelLeft, Sun } from "lucide-react"

import { BudgetLogo } from "@/components/Branding/BudgetLogo"

interface HeaderProps {
  isDark: boolean
  onToggleTheme: () => void
  onNewChat: () => void
  hasMessages: boolean
  isSidebarOpen: boolean
  onToggleSidebar: () => void
}

export function Header({
  isDark,
  onToggleTheme,
  onNewChat,
  hasMessages,
  isSidebarOpen,
  onToggleSidebar,
}: HeaderProps) {
  return (
    <header className="sticky top-0 z-20 border-b border-[var(--color-border)] bg-[var(--color-background)]/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-4xl items-center justify-between px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          {!isSidebarOpen && (
            <button
              type="button"
              onClick={onToggleSidebar}
              aria-label="Open chat history sidebar"
              className="rounded-lg border border-[var(--color-border)] p-1.5 text-[var(--color-muted-foreground)] transition-colors hover:text-[var(--color-foreground)]"
            >
              <PanelLeft className="h-4 w-4" />
            </button>
          )}
          <BudgetLogo size={34} />
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-sm font-semibold tracking-tight sm:text-base">
                Union Budget 2026–27
              </h1>
              <span className="hidden rounded-full border border-[var(--color-accent)]/40 bg-[var(--color-accent)]/10 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider text-[var(--color-accent)] sm:inline-block">
                2026–27 Edition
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
            className="flex items-center gap-1.5 rounded-lg border border-[var(--color-border)] px-2.5 py-1.5 text-xs font-medium transition-opacity hover:opacity-75"
          >
            {isDark ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
            <span className="hidden sm:inline">{isDark ? "Light" : "Dark"}</span>
          </button>
        </div>
      </div>
    </header>
  )
}
