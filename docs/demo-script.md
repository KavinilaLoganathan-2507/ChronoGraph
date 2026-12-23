# ChronoGraph — Final Demonstration Script

## 1. Pre-Demo Setup (5 Minutes Before Presentation)

1. Ensure `.env` exists at the repository root (copied from `.env.example`) with Neo4j credentials (and optional `LLM_API_KEY` if demonstrating live external LLM mode; otherwise deterministic grounded mode works out of the box):
   ```powershell
   cd c:\Kavinila\chrono\ChronoGraph
   Copy-Item .env.example .env
   ```
2. Start Neo4j and seed the synthetic enterprise dataset:
   ```powershell
   docker compose up -d neo4j
   .\backend\.venv\Scripts\python.exe scripts\seed_neo4j.py --reset
   ```
3. Start the backend and frontend servers in two terminals:
   ```powershell
   # Terminal 1 (Backend)
   cd c:\Kavinila\chrono\ChronoGraph\backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

   # Terminal 2 (Frontend)
   cd c:\Kavinila\chrono\ChronoGraph\frontend
   npm.cmd run dev
   ```
4. Open `http://localhost:5173/` in your browser.

---

## 2. Live Walkthrough Flow (5–7 Minutes)

### Step 1: Dashboard (`/`)
- Point out the top navbar badge: **API Online (development)** and live Neo4j status (**healthy**).
- Show real database counters (`4` Documents, `25` Entities, `34` Temporal Relationships, `8` Events) and the recent UTC event feed.

### Step 2: Knowledge Graph Explorer (`/graph`)
- Show the React Flow canvas color-coded by entity type (`Employee`, `Department`, `Project`, `System`, `Organization`, `Location`).
- Point out **dashed historical edges** (closed `valid_to`) vs **solid animated active edges**.
- Click **Employee A (Aarav Mehta)** to show both the historical `WORKS_IN Finance Department` (Jan 10 → Mar 1) and active `WORKS_IN IT Department` (Mar 1 → Present).
- Apply a date filter (`2026-02-01` to `2026-02-28`) to demonstrate historical subgraph filtering.

### Step 3: Investigation Workspace (`/investigations`)
- Click the example prompt:
  > *"Who was associated with Project Alpha in April, and how did their responsibility change by June?"*
- Click **Run Investigation** and highlight:
  - **Identified Entities:** `Project Alpha`
  - **Detected Changes:** `Employee A` `Contributor -> Project Lead` + `MANAGES Project Alpha`
  - **Traceable Evidence Cards:** Exact passages from `doc_project_roster_2026` and `doc_exec_change_memos_2026` with UTC timestamps.
- Ask a follow-up question: `"What happened?"` to show ambiguity handling (`clarification_needed`), and `"Which department did Employee A belong to in February?"` to show exact point-in-time retrieval (`Finance Department`).

### Step 4: Timeline & Evidence Explorer (`/timeline`, `/evidence`)
- Open **Timeline** to show the Recharts monthly event chart and chronological sequence (`evt_001` through `evt_008`).
- Click `evt_007` (*Employee A Promoted to Project Alpha Lead*) to inspect the evidence passage and contrast `Event Time` (June 1) with `Recorded At` (August 15).
- Open **Evidence Explorer** and search `"handover"` or `"transfer"` to filter supporting document passages.

### Step 5: Document Upload & Pipeline (`/documents`, `/processing`)
- Upload the ready-to-use synthetic sample files from `data/sample/demo_uploads/` (`hr_transfers_synthetic.csv`, `project_alpha_memo_synthetic.txt`, `iam_audit_synthetic.json`) via `UploadDropzone`, click **Process**, and open **Data Processing** to show the 7-step visual pipeline, audit logs, and updated counts on the Dashboard.
- Optionally run the automated verification script:
  ```powershell
  .\backend\.venv\Scripts\python.exe scripts\verify_system.py --run-questions
  ```
