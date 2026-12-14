import argparse
import json
from pathlib import Path

from ingest import ingest_pdf
from rag import answer


def run_eval(questions_file: str) -> None:
    """Run all questions from a JSON file and print formatted outputs."""
    path = Path(questions_file)
    if not path.exists():
        raise FileNotFoundError(f"Questions file not found: {path}")

    questions = json.loads(path.read_text(encoding="utf-8"))
    for idx, item in enumerate(questions, start=1):
        q = item["question"] if isinstance(item, dict) else str(item)
        result = answer(q)
        print(f"Q{idx}: {q}")
        print(f"Answer: {result['answer']}")
        print(f"Sources: {result['sources']}")
        print("-" * 60)


def interactive_loop() -> None:
    """Interactive Q&A loop."""
    print("PDF RAG Assistant ready. Type 'exit' or 'quit' to stop.\n")
    while True:
        try:
            q = input("Question: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not q or q.lower() in {"exit", "quit"}:
            break
        result = answer(q)
        print(f"Answer: {result['answer']}")
        print(f"Sources: {result['sources']}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="PDF RAG System CLI")
    parser.add_argument("--ingest", metavar="PDF_PATH", help="Ingest a PDF into ChromaDB.")
    parser.add_argument("--force", action="store_true", help="Force re-ingestion of the PDF.")
    parser.add_argument("--question", "-q", help="Ask a single question.")
    parser.add_argument("--eval", metavar="JSON_PATH", help="Run evaluation questions from a JSON file.")
    parser.add_argument("--interactive", "-i", action="store_true", help="Start interactive Q&A mode.")
    args = parser.parse_args()

    if args.ingest:
        ingest_pdf(args.ingest, force=args.force)

    if args.question:
        result = answer(args.question)
        print(json.dumps(result, indent=2, ensure_ascii=False))

    if args.eval:
        run_eval(args.eval)

    if args.interactive or not any([args.ingest, args.question, args.eval]):
        interactive_loop()


if __name__ == "__main__":
    main()
