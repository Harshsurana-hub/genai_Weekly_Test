import json
from typing import List, Dict, Any

import chromadb

import config
from embeddings import get_embedding_function

SYSTEM_PROMPT = """You are a strict document-grounded question-answering assistant.
Rules you MUST follow without exception:
1. Answer the question using ONLY the information explicitly stated in the provided PDF context excerpts below.
2. Do NOT use any external knowledge, prior training facts, or assumptions.
3. If the answer to the question is not available in the provided context excerpts, return EXACTLY:
{"answer": "[not found]", "sources": []}
4. Otherwise, return a JSON object with:
- "answer": concise, accurate answer directly supported by the context. Quote numerical values and units (e.g., months, weeks, years, USD) verbatim from the context.
- "sources": list of the exact source tags (e.g. "Page 11 (page_11_chunk_1)") that support your answer.
Respond with valid JSON only."""


def _get_collection():
    """Load the persisted ChromaDB collection."""
    client = chromadb.PersistentClient(path=config.CHROMA_PERSIST_DIR)
    embedding_fn = get_embedding_function()
    collection = client.get_or_create_collection(
        name=config.CHROMA_COLLECTION,
        embedding_function=embedding_fn,
    )
    if collection.count() == 0:
        raise RuntimeError(
            f"ChromaDB collection '{config.CHROMA_COLLECTION}' is empty. "
            "Run ingestion first (e.g., `python ingest.py --pdf <path>`)."
        )
    return collection


def _call_llm(user_prompt: str) -> str:
    """Call the configured LLM provider with strict grounding system instructions."""
    provider = config.LLM_PROVIDER
    if provider == "gemini":
        from google import genai
        from google.genai import types

        if not config.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is not set in .env or environment.")
        client = genai.Client(api_key=config.GEMINI_API_KEY)
        response = client.models.generate_content(
            model=config.GEMINI_MODEL,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.0,
            ),
        )
        return (response.text or "").strip()

    if provider == "openai":
        from openai import OpenAI

        if not config.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set in .env or environment.")
        client = OpenAI(api_key=config.OPENAI_API_KEY)
        response = client.chat.completions.create(
            model=config.OPENAI_MODEL,
            temperature=0.0,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        return (response.choices[0].message.content or "").strip()

    raise ValueError(f"Unsupported LLM_PROVIDER: {provider!r}")


def answer(question: str) -> dict:
    """Returns {"answer": <str>, "sources": [<page_or_chunk_id>, ...]}"""
    if not question or not question.strip():
        return {"answer": "[not found]", "sources": []}

    collection = _get_collection()
    results = collection.query(
        query_texts=[question],
        n_results=config.TOP_K,
        include=["documents", "metadatas", "distances"],
    )

    documents: List[str] = results.get("documents", [[]])[0]
    metadatas: List[Dict[str, Any]] = results.get("metadatas", [[]])[0]

    if not documents:
        return {"answer": "[not found]", "sources": []}

    context_blocks: List[str] = []
    sources: List[str] = []
    seen_sources = set()

    for doc, meta in zip(documents, metadatas):
        page = meta.get("page", "?")
        chunk_id = meta.get("chunk_id", "unknown")
        source_label = f"Page {page} ({chunk_id})"
        context_blocks.append(f"[{source_label}]\n{doc}")
        if source_label not in seen_sources:
            seen_sources.add(source_label)
            sources.append(source_label)

    context_text = "\n\n---\n\n".join(context_blocks)
    user_prompt = (
        f"Context excerpts from the PDF:\n\n{context_text}\n\n"
        f"Question: {question}\n\n"
        "Answer (or [not found] if unavailable in the context):"
    )

    raw_answer = _call_llm(user_prompt)

    # Strip optional markdown code fences if present
    cleaned = raw_answer.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()

    try:
        parsed = json.loads(cleaned)
        ans_text = str(parsed.get("answer", "")).strip()
        cited_sources = [s for s in parsed.get("sources", []) if s in seen_sources]
    except Exception:
        ans_text = raw_answer.strip()
        cited_sources = []

    if not ans_text or ans_text.lower() == "[not found]" or "[not found]" in ans_text.lower():
        return {"answer": "[not found]", "sources": []}

    return {"answer": ans_text, "sources": cited_sources or sources}
