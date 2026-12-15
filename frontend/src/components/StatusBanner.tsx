interface StatusBannerProps {
  backendState: "waking" | "ready" | "error"
  errorMessage: string | null
  onDismissError: () => void
}

export function StatusBanner({ backendState, errorMessage, onDismissError }: StatusBannerProps) {
  if (backendState === "waking") {
    return (
      <div className="rounded-xl border border-[var(--color-border)] px-4 py-2.5 text-xs text-[var(--color-muted-foreground)]">
        Waking up backend server (free-tier cold start can take 30–50 seconds)...
      </div>
    )
  }

  if (errorMessage) {
    return (
      <div className="flex items-center justify-between gap-3 rounded-xl border border-red-500/40 bg-red-500/5 px-4 py-2.5 text-xs">
        <span>{errorMessage}</span>
        <button
          type="button"
          onClick={onDismissError}
          className="shrink-0 font-medium underline hover:opacity-75"
        >
          Dismiss
        </button>
      </div>
    )
  }

  return null
}
