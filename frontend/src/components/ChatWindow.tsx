import { useCallback, useEffect, useRef, useState } from "react"
import type { FormEvent } from "react"
import { Mic, MicOff } from "lucide-react"

import { BudgetLogo } from "@/components/Branding/BudgetLogo"
import { MessageBubble } from "@/components/MessageBubble"
import { SuggestedQuestions } from "@/components/SuggestedQuestions"
import { useSpeechToText } from "@/hooks/useSpeechToText"
import type { ChatMessage } from "@/types/chat"

interface ChatWindowProps {
  messages: ChatMessage[]
  isLoading: boolean
  onSend: (text: string) => void
}

const MAX_CHARS = 500

export function ChatWindow({ messages, isLoading, onSend }: ChatWindowProps) {
  const [input, setInput] = useState("")
  const bottomRef = useRef<HTMLDivElement | null>(null)

  const handleTranscript = useCallback((spoken: string) => {
    setInput(spoken.slice(0, MAX_CHARS))
  }, [])

  const { isSupported, isListening, speechError, clearSpeechError, toggle, stop } =
    useSpeechToText({ onTranscript: handleTranscript })

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages, isLoading])

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault()
    if (isListening) stop()
    const trimmed = input.trim()
    if (!trimmed || isLoading || trimmed.length > MAX_CHARS) return
    setInput("")
    clearSpeechError()
    onSend(trimmed)
  }

  return (
    <div className="flex flex-1 flex-col justify-between gap-4">
      <div className="flex-1 space-y-4">
        {messages.length === 0 ? (
          <SuggestedQuestions onSelect={onSend} disabled={isLoading} />
        ) : (
          messages.map((msg) => <MessageBubble key={msg.id} message={msg} />)
        )}

        {isLoading && (
          <div className="animate-fade-up flex items-center gap-2.5">
            <div className="hidden sm:block">
              <BudgetLogo size={26} animated />
            </div>
            <div className="animate-shimmer rounded-2xl border border-[var(--color-border)] px-4 py-3 text-xs text-[var(--color-muted-foreground)]">
              Searching Budget 2026–27 documents...
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form
        onSubmit={handleSubmit}
        className="sticky bottom-0 border-t border-[var(--color-border)] bg-[var(--color-background)]/95 py-3 backdrop-blur-md"
      >
        {speechError && (
          <div className="mb-2 flex items-center justify-between rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-[11px]">
            <span>{speechError}</span>
            <button type="button" onClick={clearSpeechError} className="underline">
              Dismiss
            </button>
          </div>
        )}

        <div className="flex items-end gap-2">
          <div className="relative flex-1">
            <input
              type="text"
              value={input}
              onChange={(e) => {
                setInput(e.target.value)
                if (speechError) clearSpeechError()
              }}
              maxLength={MAX_CHARS}
              placeholder={
                isListening
                  ? "Listening... speak your question"
                  : "Ask about tax slabs, fiscal deficit, schemes, or allocations..."
              }
              disabled={isLoading}
              className={`w-full rounded-xl border bg-transparent py-3 pl-4 pr-24 text-sm outline-none transition-all duration-200 disabled:opacity-50 ${
                isListening
                  ? "border-red-500/70 ring-2 ring-red-500/25"
                  : "border-[var(--color-border)] focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/15"
              }`}
            />
            <div className="absolute right-2.5 top-1/2 flex -translate-y-1/2 items-center gap-2">
              <span className="pointer-events-none text-[11px] text-[var(--color-muted-foreground)]">
                {input.length}/{MAX_CHARS}
              </span>
              <button
                type="button"
                onClick={toggle}
                disabled={isLoading}
                title={
                  !isSupported
                    ? "Voice input not supported in this browser"
                    : isListening
                      ? "Stop recording"
                      : "Speak your question"
                }
                aria-label={isListening ? "Stop voice recording" : "Start voice recording"}
                className={`rounded-lg p-1.5 transition-colors disabled:opacity-40 ${
                  isListening
                    ? "animate-pulse bg-red-500/15 text-red-500"
                    : "text-[var(--color-muted-foreground)] hover:bg-[var(--color-border)]/40 hover:text-[var(--color-foreground)]"
                }`}
              >
                {isListening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={isLoading || !input.trim()}
            className="shrink-0 rounded-xl bg-[var(--color-primary)] px-5 py-3 text-sm font-medium text-[var(--color-background)] transition-opacity hover:opacity-85 disabled:opacity-40"
          >
            Ask
          </button>
        </div>
      </form>
    </div>
  )
}
