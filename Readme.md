<div align="center">

# NAMAL IQ

<h1>NAMAL IQ</h1>

<p><strong>A Locally Hosted Campus Helpdesk Built on Data Structures &amp; Algorithms</strong></p>

<p><code>Python 3.12+</code> &nbsp; |&nbsp; <code>FastAPI 0.115.6</code> &nbsp; |&nbsp; <code>8 Custom Data Structures</code> &nbsp; |&nbsp; <code>7/7 Tests Passing</code> &nbsp; |&nbsp; <code>Namal University, Mianwali</code></p>

</div>

---

**NAMAL IQ** is a locally hosted web helpdesk for **Namal University, Mianwali** that answers student and applicant questions about admissions, fees, scholarships, hostels, transport, the library, academics, and IT services.

Instead of relying on a language model or scanning records linearly, NAMAL IQ uses **8 custom Python data structures** to normalize English and Roman Urdu queries, resolve broader concepts through a directed graph, rank candidate answers, and queue unverified questions for administrators rather than guessing.

---

## Key Features

- **Verified Q&A Retrieval:** Searches **110 curated records** using weighted token matching, light stemming, synonym mapping (including Roman Urdu terms like *wazifa* and *kitni*), and typo recovery.
- **No Guessing (Smart Triage Queue):** Refuses unrelated answers when no candidate clears the `0.55` confidence threshold and forwards unanswered questions to a priority-ordered administrator queue.
- **Live Autocomplete & Concept Graph:** Prefix suggestions powered by a **Trie**, plus upward BFS on a directed concept graph (e.g., `cat → pet → animal`).
- **Admin Dashboard & Undo Stack:** Add, edit, delete, and dismiss records with safe atomic JSON persistence and LIFO stack-based undo.
- **Live DSA & Benchmark View:** Inspect internal structure states and run scaling benchmarks directly from the browser.

---

## System Architecture

```mermaid
flowchart TD
    UI["Web Interface (HTML, CSS, JS)"] --> API["FastAPI Routes (src/app.py)"]
    API --> SVC["Service Layer (src/service.py)"]
    SVC --> C["Concepts (Directed Graph)"]
    SVC --> S["Search Engine (Min-Heap Ranking)"]
    SVC --> T["Triage (Queue + Min-Heap)"]
    C & S & T --> KB["Knowledge Base & Storage\nHash Tables | BST | Trie | Atomic JSON"]
```

---

## Data Structures Used

All eight core structures are implemented from scratch inside `src/structures/` (452 lines of Python):

| Structure | File | Role in NAMAL IQ | Key Complexity (Avg) |
| --- | --- | --- | :---: |
| Hash Table (chaining) | `hash_table.py` | Record lookup by ID; question & answer inverted indexes | `O(1)` lookup / insert |
| Binary Search Tree | `bst.py` | Normalized question storage, sorted order, duplicate check | `O(log k)` search |
| Trie | `trie.py` | Prefix-based live autocomplete suggestions | `O(m)` insert |
| Singly Linked List | `linked_list.py` | Per-session chat history (last 10 turns) | `O(1)` append / evict |
| Queue (linked) | `fifo_queue.py` | Unanswered questions in arrival order (FIFO) | `O(1)` enqueue / dequeue |
| Min-Heap | `min_heap.py` | Top-5 search ranking & triage priority ordering | `O(log k)` push / pop |
| Stack | `stack.py` | Administrator undo history (LIFO) | `O(1)` amortized |
| Graph (Directed / Undirected) | `graph.py` | Concept hierarchy upward BFS; shortest-path benchmark | `O(V + E)` BFS |

---

## Performance Snapshot

Measured with `time.perf_counter` on shuffled string keys (Python 3.12, median of 5 runs):

| Operation (`n = 20,000` keys) | Time |
| --- | :---: |
| Hash Table: find all `n` keys | **15.25 ms** |
| BST: find all `n` keys (shuffled) | **15.93 ms** |
| Plain list: find all `n` keys (linear baseline) | **1,395.95 ms** |
| Trie: 100 prefix searches (top 20 matches each) | **1.74 ms** |
| Single end-to-end helpdesk query (110 real records) | **1.40 ms** |

> On the live dataset of 110 records, the Hash Table uses **64 buckets** (longest chain: **6**) and the BST holds **110 nodes** at height **14**.

---

## Project Structure

```text
NAMAL-IQ/
├── main.py                  # Start-up and first-run admin setup
├── requirements.txt         # FastAPI, Starlette, Uvicorn, Pydantic
├── Readme.md
├── data/
│   ├── knowledge_base.json  # 110 verified Q&A records
│   ├── campus_graph.json    # Office contact labels and campus paths
│   ├── concepts.json        # Concept graph rules and unverified topics
│   ├── search_settings.json # Stop words, synonyms, and urgent words
│   └── unanswered.json      # Pending triage queue
├── src/
│   ├── app.py               # FastAPI routes and validation
│   ├── auth.py              # Salted password hashing and session tokens
│   ├── benchmark.py         # Scaling benchmark harness
│   ├── concepts.py          # Concept resolution and small talk
│   ├── knowledge_base.py    # Keeps hash table, BST, trie, and indexes synced
│   ├── search.py            # Matching, ranking, and autocomplete
│   ├── service.py           # Core question pipeline, admin actions, undo
│   ├── storage.py           # Safe atomic JSON file read/write
│   ├── text_utils.py        # Tokenizing, stop words, stemming, synonyms
│   ├── triage.py            # Unanswered queue + min-heap priority
│   └── structures/          # 8 custom data structure implementations
├── static/                  # HTML, CSS, JavaScript, logo, and campus photos
└── tests/
    └── test_app.py          # Automated unittest suite
```

---

## Setup & Run (Windows PowerShell)

```powershell
git clone [https://github.com/ctrlZEngineer/NAMAL-IQ.git](https://github.com/ctrlZEngineer/NAMAL-IQ.git)
cd NAMAL-IQ
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

If PowerShell blocks virtual environment activation:

```powershell
Set-ExecutionPolicy -Scope Process RemoteSigned
```

- On first run, the terminal prompts you to create an admin ID and password.
- The app opens at `http://127.0.0.1:8000` (use `python main.py --no-browser` to skip auto-opening the browser).
- Forgot your admin password? Delete `data\admin.json` and run `python main.py` again.

---

## Running Tests

Run the automated test suite (7 tests covering retrieval, index synchronization, undo, triage, concept rules, and BST deletion):

```powershell
python -m unittest discover tests -v
```

---

## Quick Editing Guide

- **Q&A records:** Use the Knowledge Base page in the app (or edit `data/knowledge_base.json` while stopped).
- **Stop words, synonyms & urgent words:** `data/search_settings.json`
- **Concept graph & unverified topics:** `data/concepts.json`
- **Office contact labels:** `data/campus_graph.json` (`places` map)

---

## Limitations

- Keyword matching is not a language model and may miss unusual phrasing or negations (`14/20` on the unseen test set).
- The Binary Search Tree is not self-balancing; sorted insertions can degrade height to `O(n)`.
- Chat history, undo history, and active login tokens are stored in memory and reset on server restart.
- Fees and admission deadlines are sourced from `namal.edu.pk` and the 2026–27 Student Handbook and should be re-verified each admission cycle.

---

## Team Members

**Department of Computer Science — Namal University, Mianwali**

| S. No. | Name | Roll Number |
| :---: | --- | :---: |
| 1 | Adeel Ahmad Subhani | NUM-BSCS-2025-02 |
| 2 | Muhammad Abubakar | NUM-BSCS-2025-28 |
| 3 | Talha Nawaz | NUM-BSCS-2025-58 |

**Supervisor:** Sir Muhammad Bilal

---

## Acknowledgments

This project was developed with the assistance of **Claude (Anthropic)** and **Gemini (Google)** for implementation, search-matching refinement, testing, performance benchmarking, and documentation. All source code, data structures, test results, and report contents have been reviewed, understood, run, and verified by the group members.

Data sources include the official Namal University website ([namal.edu.pk](https://namal.edu.pk)) and the 2026–27 Student Handbook.
