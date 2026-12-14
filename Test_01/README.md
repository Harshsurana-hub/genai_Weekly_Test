# NovaPay HR Manual — Document-Grounded RAG System (`Test_01`)

A strictly document-grounded **Retrieval-Augmented Generation (RAG)** system and Flask Web UI built with **Python**, **ChromaDB**, and **Google Gemini** (`gemini-3.5-flash-lite`).  
It answers questions exclusively from the **50-page NovaPay Global Human Resources, Compensation & Benefits Manual** (`data/novapay_global_hr_manual_50p.pdf`), cites exact page and chunk references, and returns `[not found]` whenever information is absent from the source PDF.

---

## 1. RAG Architecture & Workflow

```mermaid
flowchart LR
    A[Assigned PDF<br/>50 Pages] --> B[PDF Ingestion<br/>ingest.py / pypdf]
    B --> C[Text Chunking<br/>800 chars, 150 overlap]
    C --> D[Local Embeddings<br/>all-MiniLM-L6-v2 ONNX]
    D --> E[(ChromaDB<br/>./chroma_db)]
    F[User Question] --> G[Top-K Retrieval<br/>K = 5 chunks]
    E --> G
    G --> H[Strict Grounding Prompt<br/>Gemini 3.5 Flash-Lite]
    H --> I{In PDF Context?}
    I -- Yes --> J["{answer, sources}"]
    I -- No --> K["{answer: '[not found]', sources: []}"]
```

### End-to-End Workflow
1. **Ingestion & Persistence (`ingest.py`)**: Reads the PDF page-by-page, normalizes whitespace, chunks each page with overlap, and persists embeddings to `./chroma_db`. Subsequent runs reload the persisted collection without regenerating embeddings.
2. **Semantic Retrieval (`rag.py`)**: Embeds the user's question using the same `all-MiniLM-L6-v2` embedding function and retrieves the top `5` most relevant chunks from ChromaDB.
3. **Strict Grounded Generation (`rag.py`)**: Sends only the retrieved context excerpts to `gemini-3.5-flash-lite` (`temperature=0.0`) with strict instructions to avoid external knowledge and return `[not found]` if unsupported.
4. **Structured Output & UI (`rag.py`, `app.py`)**: Returns `{"answer": <str>, "sources": [<page_or_chunk_id>, ...]}` via both Python API (`answer(question)`), CLI (`main.py`), and the dark/light adaptive Web UI (`app.py`).

---

## 2. Core Technical Implementation

| Component | File(s) | Implementation Details |
| :--- | :--- | :--- |
| **PDF Ingestion** | `ingest.py` | Extracts text page-by-page using `pypdf.PdfReader`, preserves 1-based page numbers, and normalizes whitespace/newlines (`50` pages extracted). |
| **Text Chunking** | `ingest.py` | Boundary-aware overlapping chunker (`CHUNK_SIZE=800`, `CHUNK_OVERLAP=150`) preferring paragraph (`\n\n`), sentence (`. `), or word boundaries. Produces **147 chunks** with deterministic IDs (`page_<N>_chunk_<M>`). |
| **Embedding Generation** | `embeddings.py` | Uses ChromaDB's local ONNX `DefaultEmbeddingFunction` (`all-MiniLM-L6-v2`) by default, with optional `gemini` or `openai` embedding providers configurable via `.env`. |
| **ChromaDB Persistence** | `ingest.py`, `rag.py` | Uses `chromadb.PersistentClient(path="chroma_db")` with collection `pdf_rag_collection`. Automatically skips re-embedding when the persisted collection is already populated (unless `--force` is passed). |
| **Required Function** | `rag.py` | Implements `def answer(question: str) -> dict:` returning `{"answer": <str>, "sources": [<page_or_chunk_id>, ...]}`. |
| **Secrets Management** | `config.py`, `.env.example` | Loads `GEMINI_API_KEY` and runtime configuration from `.env` via `python-dotenv` (excluded from Git via `.gitignore`). |

---

## 3. Project Structure

```text
Test_01/
├── app.py                              # Flask Web UI & API (/api/info, /api/ask, /api/eval)
├── config.py                           # Environment & RAG configuration loader
├── embeddings.py                       # ChromaDB embedding provider abstraction
├── ingest.py                           # PDF extraction, chunking, and ChromaDB persistence
├── main.py                             # CLI runner (--ingest, --question, --eval, --interactive)
├── rag.py                              # answer(question: str) -> dict with strict grounding
├── questions.json                      # Five assessment questions (Q1–Q5)
├── requirements.txt                    # Python dependencies
├── .env.example                        # Environment variable template
├── data/
│   └── novapay_global_hr_manual_50p.pdf
├── assets/
│   ├── screenshot_q1_q3.jpg
│   └── screenshot_q3_q5.jpg
├── templates/
│   └── index.html
└── static/
    ├── css/style.css
    └── js/app.js
```

---

## 4. Setup & Execution

```bash
# 1. Create virtual environment and install dependencies
uv venv --python 3.12 .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure environment variables
cp .env.example .env
# Set GEMINI_API_KEY in .env

# 3. Ingest the PDF into persistent ChromaDB
python ingest.py --pdf data/novapay_global_hr_manual_50p.pdf

# 4. Run the 5 assessment questions via CLI
python main.py --eval questions.json

# 5. Or launch the Web UI (http://127.0.0.1:5000)
python app.py
```

---

## 5. Assessment Questions (Q1–Q5)

1. **Q1:** What is the cliff period and total vesting schedule for Employee Stock Ownership Plans (ESOPs) granted to Band-3 engineers?
2. **Q2:** Which items are listed on the 4th-floor cafeteria lunch menu for this Friday?
3. **Q3:** What is the maximum daily hotel-lodging reimbursement limit, in USD, for employee business travel to Tier-1 international cities?
4. **Q4:** How many weeks of paid paternity leave are full-time employees entitled to, and within what period after the child's birth must the leave be taken?
5. **Q5:** What annual percentage rate (APR) is charged on NovaPay's consumer gold credit card?

---

## 6. Generated Answers with Source References & UI Output

### Full Web UI Overview

![NovaPay RAG Web UI](assets/ui_overview.png)

### Individual Questions & Output Answers

#### Q1. What is the cliff period and total vesting schedule for Employee Stock Ownership Plans (ESOPs) granted to Band-3 engineers?
- **Answer:** All Band-3 ESOP grants are governed by a mandatory 1-year (12-month) cliff period, and the total vesting schedule is 4 years (48 months).
- **Sources:** `['Page 11 (page_11_chunk_1)']`

![Q1 Output](assets/q1_output.png)

---

#### Q2. Which items are listed on the 4th-floor cafeteria lunch menu for this Friday?
- **Answer:** `[not found]`
- **Sources:** `[]`

![Q2 Output](assets/q2_output.png)

---

#### Q3. What is the maximum daily hotel-lodging reimbursement limit, in USD, for employee business travel to Tier-1 international cities?
- **Answer:** The maximum daily hotel lodging reimbursement cap is $350 USD per night (excluding local occupancy taxes).
- **Sources:** `['Page 27 (page_27_chunk_1)']`

![Q3 Output](assets/q3_output.png)

---

#### Q4. How many weeks of paid paternity leave are full-time employees entitled to, and within what period after the child's birth must the leave be taken?
- **Answer:** Full-time employees are entitled to 6 weeks (30 working days) of paid paternity leave, which must be taken within 6 months (26 weeks) of the date of birth or adoption placement.
- **Sources:** `['Page 39 (page_39_chunk_1)']`

![Q4 Output](assets/q4_output.png)

---

#### Q5. What annual percentage rate (APR) is charged on NovaPay's consumer gold credit card?
- **Answer:** `[not found]`
- **Sources:** `[]`

![Q5 Output](assets/q5_output.png)

---

## 7. Expected Answers vs. Actual Generated Answers

| # | Question Summary | Expected Answer (from PDF) | Actual Generated Answer | Source Reference | Status |
| :-: | :--- | :--- | :--- | :--- | :-: |
| **Q1** | Band-3 ESOP cliff & vesting schedule | 1-year (12-month) cliff period; 4-year (48-month) total vesting schedule *(Page 11, Section 3.1)* | All Band-3 ESOP grants are governed by a mandatory 1-year (12-month) cliff period, and the total vesting schedule is 4 years (48 months). | `Page 11 (page_11_chunk_1)` | Pass |
| **Q2** | 4th-floor cafeteria lunch menu | `[not found]` *(Not present in PDF)* | `[not found]` | `[]` | Pass |
| **Q3** | Tier-1 international hotel lodging cap (USD) | $350 USD per night *(Page 27, Section 6.2)* | The maximum daily hotel lodging reimbursement cap for Tier-1 international cities is $350 USD per night. | `Page 27 (page_27_chunk_1)` | Pass |
| **Q4** | Paid paternity leave duration & window | 6 weeks (30 working days), within 6 months (26 weeks) of birth/adoption *(Page 39, Section 8.4)* | Full-time NovaPay employees are entitled to 6 weeks (30 working days) of paid paternity leave, which must be taken within 6 months (26 weeks) of the date of birth or adoption placement. | `Page 39 (page_39_chunk_1)` | Pass |
| **Q5** | NovaPay consumer gold credit card APR | `[not found]` *(Not present in PDF)* | `[not found]` | `[]` | Pass |

---

## 8. CLI Execution Output

```text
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
