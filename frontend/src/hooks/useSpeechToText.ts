import { useCallback, useEffect, useRef, useState } from "react"

interface SpeechRecognitionAlternativeLike {
  transcript: string
}

interface SpeechRecognitionResultLike {
  isFinal: boolean
  0: SpeechRecognitionAlternativeLike
}

interface SpeechRecognitionEventLike {
  resultIndex: number
  results: ArrayLike<SpeechRecognitionResultLike>
}

interface SpeechRecognitionErrorEventLike {
  error: string
}

interface SpeechRecognitionInstance {
  continuous: boolean
  interimResults: boolean
  lang: string
  onresult: ((event: SpeechRecognitionEventLike) => void) | null
  onerror: ((event: SpeechRecognitionErrorEventLike) => void) | null
  onend: (() => void) | null
  start: () => void
  stop: () => void
}

type SpeechRecognitionCtor = new () => SpeechRecognitionInstance

function getSpeechRecognitionCtor(): SpeechRecognitionCtor | null {
  if (typeof window === "undefined") return null
  const w = window as unknown as {
    SpeechRecognition?: SpeechRecognitionCtor
    webkitSpeechRecognition?: SpeechRecognitionCtor
  }
  return w.SpeechRecognition || w.webkitSpeechRecognition || null
}

interface UseSpeechToTextOptions {
  onTranscript: (text: string) => void
}

export function useSpeechToText({ onTranscript }: UseSpeechToTextOptions) {
  const [isListening, setIsListening] = useState(false)
  const [speechError, setSpeechError] = useState<string | null>(null)
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null)
  const isSupported = getSpeechRecognitionCtor() !== null

  const stop = useCallback(() => {
    recognitionRef.current?.stop()
    setIsListening(false)
  }, [])

  const start = useCallback(() => {
    setSpeechError(null)
    const Ctor = getSpeechRecognitionCtor()
    if (!Ctor) {
      setSpeechError("Voice input is not supported in this browser. Try Chrome or Edge.")
      return
    }

    try {
      const recognition = new Ctor()
      recognition.continuous = false
      recognition.interimResults = true
      recognition.lang = "en-IN"

      recognition.onresult = (event: SpeechRecognitionEventLike) => {
        let transcript = ""
        for (let i = 0; i < event.results.length; i += 1) {
          transcript += event.results[i][0].transcript
        }
        onTranscript(transcript.trim())
      }

      recognition.onerror = (event: SpeechRecognitionErrorEventLike) => {
        if (event.error === "not-allowed" || event.error === "service-not-allowed") {
          setSpeechError("Microphone permission denied. Please allow mic access in browser settings.")
        } else if (event.error === "no-speech") {
          setSpeechError("No speech detected. Please try speaking again.")
        } else if (event.error !== "aborted") {
          setSpeechError("Voice recognition error. Please type your question or try again.")
        }
        setIsListening(false)
      }

      recognition.onend = () => {
        setIsListening(false)
      }

      recognitionRef.current = recognition
      recognition.start()
      setIsListening(true)
    } catch {
      setSpeechError("Unable to start microphone recording.")
      setIsListening(false)
    }
  }, [onTranscript])

  const toggle = useCallback(() => {
    if (isListening) stop()
    else start()
  }, [isListening, start, stop])

  useEffect(() => {
    return () => {
      recognitionRef.current?.stop()
    }
  }, [])

  return {
    isSupported,
    isListening,
    speechError,
    clearSpeechError: () => setSpeechError(null),
    toggle,
    stop,
  }
}
