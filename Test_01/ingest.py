import argparse
import re
from pathlib import Path
from typing import List, Dict, Any

import chromadb
from pypdf import PdfReader

import config
from embeddings import get_embedding_function


def extract_pdf_pages(pdf_path: Path) -> List[Dict[str, Any]]:
    """Extract cleaned text page by page from a PDF file."""
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    reader = PdfReader(str(pdf_path))
    pages: List[Dict[str, Any]] = []
    for idx, page in enumerate(reader.pages, start=1):
        raw_text = page.extract_text() or ""
        cleaned = re.sub(r"[ \t]+", " ", raw_text)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
        if cleaned:
            pages.append({"page": idx, "text": cleaned})
    return pages


def chunk_text(text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    """Split text into overlapping chunks, preferring sentence or word boundaries."""
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size.")

    if len(text) <= chunk_size:
        return [text]

    chunks: List[str] = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)
        if end < text_len:
            # Prefer breaking at paragraph, sentence, or space near the end
            window = text[start:end]
            split_pos = max(
                window.rfind("\n\n"),
                window.rfind(". "),
                window.rfind(" "),
            )
            if split_pos > chunk_size // 2:
                end = start + split_pos + 1

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= text_len:
            break
        start = max(end - chunk_overlap, start + 1)

    return chunks


def build_chunks(
    pages: List[Dict[str, Any]],
    source_name: str,
    chunk_size: int = config.CHUNK_SIZE,
    chunk_overlap: int = config.CHUNK_OVERLAP,
) -> List[Dict[str, Any]]:
    """Create chunk records with page numbers and deterministic chunk IDs."""
    records: List[Dict[str, Any]] = []
    for page_data in pages:
        page_num = page_data["page"]
        page_chunks = chunk_text(page_data["text"], chunk_size, chunk_overlap)
        for idx, content in enumerate(page_chunks, start=1):
            chunk_id = f"page_{page_num}_chunk_{idx}"
            records.append(
                {
                    "id": chunk_id,
                    "text": content,
                    "metadata": {
                        "page": page_num,
                        "chunk_id": chunk_id,
                        "source": source_name,
                    },
                }
            )
    return records


def ingest_pdf(pdf_path: str | Path = config.PDF_PATH, force: bool = False) -> int:
    """Ingest a PDF into persistent ChromaDB. Skips if already populated unless force=True."""
    path = Path(pdf_path)
    client = chromadb.PersistentClient(path=config.CHROMA_PERSIST_DIR)
    embedding_fn = get_embedding_function()

    if force:
        try:
            client.delete_collection(name=config.CHROMA_COLLECTION)
        except Exception:
            pass

    collection = client.get_or_create_collection(
        name=config.CHROMA_COLLECTION,
        embedding_function=embedding_fn,
    )

    existing_count = collection.count()
    if existing_count > 0 and not force:
        print(
            f"ChromaDB collection '{config.CHROMA_COLLECTION}' already has "
            f"{existing_count} chunks. Skipping re-ingestion (use --force to rebuild)."
        )
        return existing_count

    pages = extract_pdf_pages(path)
    records = build_chunks(pages, source_name=path.name)
    if not records:
        raise ValueError(f"No extractable text found in {path}")

    batch_size = 100
    for i in range(0, len(records), batch_size):
        batch = records[i : i + batch_size]
        collection.add(
            ids=[r["id"] for r in batch],
            documents=[r["text"] for r in batch],
            metadatas=[r["metadata"] for r in batch],
        )

    print(f"Ingested {len(records)} chunks from {len(pages)} pages of '{path.name}' into '{config.CHROMA_PERSIST_DIR}'.")
    return len(records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest a PDF into persistent ChromaDB.")
    parser.add_argument("--pdf", default=config.PDF_PATH, help="Path to the PDF file.")
    parser.add_argument("--force", action="store_true", help="Rebuild the vector database from scratch.")
    args = parser.parse_args()
    ingest_pdf(args.pdf, force=args.force)
