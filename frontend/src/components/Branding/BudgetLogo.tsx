interface BudgetLogoProps {
  size?: number
  animated?: boolean
  className?: string
}

/**
 * Original minimal geometric emblem representing Union Budget fiscal ledgers
 * (ascending allocation bars + baseline + growth trajectory accent).
 */
export function BudgetLogo({ size = 34, animated = false, className = "" }: BudgetLogoProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 36 36"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
      className={`group shrink-0 transition-transform duration-300 hover:scale-105 ${className}`}
    >
      <rect
        width="36"
        height="36"
        rx="9"
        className="fill-[var(--color-primary)]"
      />
      <path
        d="M9 26.5H27"
        className="stroke-[var(--color-background)]"
        strokeWidth="2"
        strokeLinecap="round"
      />
      <rect
        x="11"
        y="18"
        width="3.5"
        height="6.5"
        rx="1"
        style={{ transformBox: "fill-box" }}
        className={`fill-[var(--color-background)] opacity-65 ${animated ? "animate-bar-1" : ""}`}
      />
      <rect
        x="16.25"
        y="14"
        width="3.5"
        height="10.5"
        rx="1"
        style={{ transformBox: "fill-box" }}
        className={`fill-[var(--color-background)] opacity-85 ${animated ? "animate-bar-2" : ""}`}
      />
      <rect
        x="21.5"
        y="10"
        width="3.5"
        height="14.5"
        rx="1"
        style={{ transformBox: "fill-box" }}
        className={`fill-[var(--color-background)] ${animated ? "animate-bar-3" : ""}`}
      />
      <path
        d="M10.5 13.5L17 8.5L23.5 6.5"
        className="stroke-[var(--color-accent)]"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="24.5" cy="6.5" r="1.7" className="fill-[var(--color-accent)]" />
    </svg>
  )
}
