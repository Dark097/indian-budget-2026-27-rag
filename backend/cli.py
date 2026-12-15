"""Interactive terminal CLI for testing the Indian Budget 2026-27 RAG pipeline."""

import sys
import uuid
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND_ROOT))

from app.rag.graph import run_rag_query
from app.services.embeddings import get_embedding_model
from app.services.memory import get_session_memory
from app.services.vectorstore import get_vector_store


def main() -> int:
    print("Loading Budget 2026-27 RAG engine...")
    get_embedding_model()
    store = get_vector_store()
    session_id = str(uuid.uuid4())
    print(f"Ready! Indexed chunks: {len(store.chunks)} | Session: {session_id[:8]}")
    print("Commands: '/clear' to reset conversation, 'exit' or 'quit' to stop.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break
        if user_input.lower() == "/clear":
            get_session_memory().clear_session(session_id)
            print("[Session history cleared]\n")
            continue

        result = run_rag_query(session_id=session_id, question=user_input)
        print(f"\nAssistant ({result['provider']}:{result['model']} | tokens={result['total_tokens']} | cached={result['cached']}):")
        print(result["answer"])
        if result["citations"]:
            print("\nSources:")
            for c in result["citations"]:
                print(f"  - {c['doc_title']} (Page {c['page']}, Section: {c['section']})")
        print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
