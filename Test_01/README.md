# PDF RAG Project

A strictly grounded Retrieval-Augmented Generation (RAG) system that answers questions exclusively from an assigned PDF using ChromaDB for persistent local vector storage.

## RAG Architecture and Workflow

```text
Assigned PDF
   │
   ▼
[1. PDF Ingestion] (ingest.py / pypdf)
   │  Extracts text page-by-page with page numbers
   ▼
[2. Text Chunking] (ingest.py)
   │  Splits text into overlapping chunks (chunk_size=800, overlap=150)
   │  Assigns deterministic IDs: page_<N>_chunk_<M>
   ▼
[3. Embedding Generation & Vector Store] (embeddings.py + ChromaDB)
   │  Generates vector embeddings and persists to ./chroma_db
   ▼
[4. Retrieval & Strict Grounding] (rag.py -> answer(question))
   │  Queries top-k relevant chunks from persisted ChromaDB
   │  Prompts LLM to answer ONLY from retrieved context
   │  Returns "[not found]" if answer is absent from the PDF
   ▼
Output: {"answer": <str>, "sources": ["Page X (page_X_chunk_Y)", ...]}
```

## Implementation Details

- **PDF Ingestion (`ingest.py`)**: Uses `pypdf.PdfReader` to extract and normalize text page-by-page while preserving 1-based page numbers.
- **Text Chunking (`ingest.py`)**: Uses boundary-aware overlapping character chunking (`CHUNK_SIZE=800`, `CHUNK_OVERLAP=150`), preferring paragraph, sentence, or word boundaries. Each chunk gets metadata `{"page": <int>, "chunk_id": "page_<p>_chunk_<c>", "source": "<filename>"}`.
- **Embedding Generation (`embeddings.py`)**: Uses ChromaDB's local ONNX `DefaultEmbeddingFunction` (`all-MiniLM-L6-v2`) by default, with optional `gemini` or `openai` embedding providers configurable via `.env`.
- **ChromaDB Persistence (`ingest.py`, `rag.py`)**: Uses `chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)` so embeddings are stored on disk (`./chroma_db`) and reloaded on subsequent runs without re-embedding.
- **Required Interface (`rag.py`)**:
  ```python
  def answer(question: str) -> dict:
      """Returns {"answer": <str>, "sources": [<page_or_chunk_id>, ...]}"""
  ```
- **Strict Grounding & `[not found]` Handling (`rag.py`)**: Uses `temperature=0.0` and a strict system prompt forbidding external knowledge or assumptions. If the answer is unavailable in the retrieved context, `answer()` returns `{"answer": "[not found]", "sources": []}`.

## Setup & Usage

1. **Create virtual environment and install dependencies**:
   ```bash
   uv venv --python 3.12 .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure environment variables**:
   ```bash
   cp .env.example .env
   # Add your GEMINI_API_KEY or OPENAI_API_KEY in .env
   ```

3. **Ingest the assigned PDF**:
   ```bash
   python main.py --ingest path/to/assigned.pdf
   ```

4. **Run assessment questions, interactive CLI, or Web UI**:
   ```bash
   python main.py --eval questions.json
   # or
   python main.py --question "Your question here"
   # or launch the Web UI:
   python app.py
   ```
   Then open `http://127.0.0.1:5000` in your browser.

## Assessment Questions (Q1–Q5)

1. **Q1:** What is the cliff period and total vesting schedule for Employee Stock Ownership Plans (ESOPs) granted to Band-3 engineers?
2. **Q2:** Which items are listed on the 4th-floor cafeteria lunch menu for this Friday?
3. **Q3:** What is the maximum daily hotel-lodging reimbursement limit, in USD, for employee business travel to Tier-1 international cities?
4. **Q4:** How many weeks of paid paternity leave are full-time employees entitled to, and within what period after the child's birth must the leave be taken?
5. **Q5:** What annual percentage rate (APR) is charged on NovaPay's consumer gold credit card?

## Generated Answers with Source References

- **Q1:** All Band-3 ESOP grants are governed by a mandatory 1-year (12-month) cliff period, and the total vesting schedule is 4 years (48 months).  
  **Sources:** `['Page 11 (page_11_chunk_1)']`
- **Q2:** `[not found]`  
  **Sources:** `[]`
- **Q3:** The maximum daily hotel lodging reimbursement cap for Tier-1 international cities is $350 USD per night.  
  **Sources:** `['Page 27 (page_27_chunk_1)']`
- **Q4:** Full-time NovaPay employees are entitled to 6 weeks (30 working days) of paid paternity leave, which must be taken within 6 months (26 weeks) of the date of birth or adoption placement.  
  **Sources:** `['Page 39 (page_39_chunk_1)']`
- **Q5:** `[not found]`  
  **Sources:** `[]`

## Expected Answers vs. Actual Generated Answers

| Question | Expected Answer | Actual Generated Answer | Sources | Match |
| :--- | :--- | :--- | :--- | :--- |
| Q1 | 1-year (12-month) cliff period; 4-year (48-month) total vesting schedule (Page 11, Section 3.1) | All Band-3 ESOP grants are governed by a mandatory 1-year (12-month) cliff period, and the total vesting schedule is 4 years (48 months). | `Page 11 (page_11_chunk_1)` | Yes |
| Q2 | `[not found]` (Not in PDF) | `[not found]` | `[]` | Yes |
| Q3 | $350 USD per night (Page 27, Section 6.2) | The maximum daily hotel lodging reimbursement cap for Tier-1 international cities is $350 USD per night. | `Page 27 (page_27_chunk_1)` | Yes |
| Q4 | 6 weeks (30 working days) of paid paternity leave, taken within 6 months (26 weeks) of birth or adoption placement (Page 39, Section 8.4) | Full-time NovaPay employees are entitled to 6 weeks (30 working days) of paid paternity leave, which must be taken within 6 months (26 weeks) of the date of birth or adoption placement. | `Page 39 (page_39_chunk_1)` | Yes |
| Q5 | `[not found]` (Not in PDF) | `[not found]` | `[]` | Yes |

## Execution Output

```text
$ .venv/bin/python main.py --eval questions.json
Q1: What is the cliff period and total vesting schedule for Employee Stock Ownership Plans (ESOPs) granted to Band-3 engineers?
Answer: All Band-3 ESOP grants are governed by a mandatory 1-year (12-month) cliff period, and the total vesting schedule is 4 years (48 months).
Sources: ['Page 11 (page_11_chunk_1)']
------------------------------------------------------------
Q2: Which items are listed on the 4th-floor cafeteria lunch menu for this Friday?
Answer: [not found]
Sources: []
------------------------------------------------------------
Q3: What is the maximum daily hotel-lodging reimbursement limit, in USD, for employee business travel to Tier-1 international cities?
Answer: The maximum daily hotel lodging reimbursement cap for Tier-1 international cities is $350 USD per night.
Sources: ['Page 27 (page_27_chunk_1)']
------------------------------------------------------------
Q4: How many weeks of paid paternity leave are full-time employees entitled to, and within what period after the child's birth must the leave be taken?
Answer: Full-time NovaPay employees are entitled to 6 weeks (30 working days) of paid paternity leave, which must be taken within 6 months (26 weeks) of the date of birth or adoption placement.
Sources: ['Page 39 (page_39_chunk_1)']
------------------------------------------------------------
Q5: What annual percentage rate (APR) is charged on NovaPay's consumer gold credit card?
Answer: [not found]
Sources: []
------------------------------------------------------------
```

### Web UI Screenshots

![NovaPay RAG Web UI - Q1 to Q3](assets/screenshot_q1_q3.jpg)

![NovaPay RAG Web UI - Q3 to Q5](assets/screenshot_q3_q5.jpg)
