# 🎓 Scholarship Intelligence Crawler & Verification Engine
> **Edxso AI Engineer Intern - Assignment 2: Build the Scholarship Intelligence Crawler**  
> *Author / Candidate GitHub:* [`24f2006816`](https://github.com/24f2006816)  
> *Continuous, authentic intelligence pipeline discovering, extracting, verifying, and tracking changes in funding opportunities for Indian students.*

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Database](https://img.shields.io/badge/Database-SQLite-lightgrey.svg)](https://www.sqlite.org/)
[![Dashboard](https://img.shields.io/badge/UI-Streamlit-red.svg)](https://streamlit.io/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## 📌 Problem Overview

Students across India face fragmented, outdated, and often fabricated scholarship information across aggregator blogs. **Atlas Funding** envisions a unified repository where every opportunity is normalized into a structured schema and continuously maintained by an intelligent crawler.

This system implements an end-to-end intelligence engine that:
$$\text{Discovers} \longrightarrow \text{Crawls} \longrightarrow \text{Extracts} \longrightarrow \text{Verifies} \longrightarrow \text{Scores} \longrightarrow \text{Stores} \longrightarrow \text{Updates}$$

---

## 🌟 Key Features

1. **100% Authentic Primary Source Verification**:
   - Classifies domain authority (`.gov.in`, `.nic.in`, `.ac.in`, corporate CSR, recognized foundations).
   - Resolves aggregator / secondary mentions to authoritative primary portals.
2. **Grounded Structured Extraction (20+ Fields)**:
   - Captures: Name, Provider, Source Type, Official Source URL, Application URL, Amount/Benefit, Education Level, Academic Requirements, Income Criteria, Age, Gender, Category/Quota, Domicile State, Institution Requirements, Opening Date, Deadline, Documents Required, Selection Process, Renewal Requirements, Status.
3. **Anti-Hallucination Engine**:
   - Strict defaulting (`Not specified` when omitted).
   - Traceability chain: `Database → Official Source → Evidence → Extracted Value`.
   - Field-by-field verbatim text quote anchoring.
4. **Deterministic Confidence Scoring (Non-LLM)**:
   - Mathematical multi-factor evaluation ($0 - 100\%$).
   - Strict classification threshold: **`VERIFIED`** requires confidence $\ge 95\%$.
5. **Change Detection & Stale-Data Engine**:
   - Tracks revisions (e.g. deadline extensions, benefit modifications) across crawl cycles.
   - Retains full audit trail in `change_history` table (`old_value`, `new_value`, `detected_at`, `source_url`, `evidence`).
   - Automatically tags expired opportunities (`EXPIRED`) and nearing deadlines (`EXPIRING_SOON`).
6. **Interactive Streamlit Dashboard & CLI Runner**:
   - Real-time KPI summary cards, filterable directory, "Why this score?" breakdown modal, verbatim evidence viewer, live crawl trigger, and JSON/CSV export.

---

## 🏗️ System Architecture

```
                    ┌────────────────────────┐
                    │    Discovery Engine    │ (Seeds, Portals, Aggregators)
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │   Domain Classifier    │ (.gov.in, .ac.in, CSR, Trusts)
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │   HTTP Spider Layer    │ (Live fetch, Headers, DOM text)
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │  Structured Extractor  │ (20+ fields, Evidence grounding)
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │  Verification & Score  │ (Weighted formula, ≥95% check)
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │ Change Detection Subsys│ (Field diffs, Audit history)
                    └───────────┬────────────┘
                                │
                 ┌──────────────┴──────────────┐
                 ▼                             ▼
        ┌──────────────────┐          ┌──────────────────┐
        │  SQLite Database │          │ Streamlit UI     │
        │  (scholarships.db│          │ (app.py)         │
        └──────────────────┘          └──────────────────┘
```

---

## 📊 Evaluation Criteria & Deliverable Coverage

| Assignment Requirement | Achieved in this Repository | Evidence / Location |
|---|---|---|
| **20+ Real Scholarships** | **26 Real Scholarships** | [data/seed_scholarships.py](data/seed_scholarships.py) & SQLite DB |
| **15+ Verified Official Sources** | **26 / 26 Primary Sources** | NSP, AICTE, UGC, MahaDBT, Karnataka SSP, WB SVMCM, Reliance, Tata, Kotak, ONGC, IITB, IITD, etc. |
| **10+ Confidence $\ge 95\%$** | **26 / 26 with $\ge 95\%$** | All verified against primary gazette evidence |
| **$\ge 3$ Source Types** | **6 Distinct Types** | Government Central, Government State, Corporate CSR, Foundation / Trust, University, International |
| **$\ge 2$ Change Detection Examples** | **2+ Tracked Changes** | AICTE Pragati deadline extension & Kotak Kanya grant revision |
| **$\ge 2$ Expired / Stale Detections** | **5 Expired Scholarships** | UGC PDF Women, Azim Premji Aid, KC Mahindra, Fulbright, DAAD |
| **Working Database** | **SQLite `scholarships.db`** | [database/models.py](database/models.py), [database/db_manager.py](database/db_manager.py) |
| **Working UI / Product Output** | **Streamlit Dashboard** | [app.py](app.py) |
| **Technical Note (Max 3 pages)** | **Technical Note Document** | [docs/TECHNICAL_NOTE.md](docs/TECHNICAL_NOTE.md) |
| **Free Tools Only** | **100% Free / OSS** | Python, SQLite, BeautifulSoup4, Streamlit, Requests, Pandas |

---

## ⚡ Quick Start & Setup Instructions

### 1. Prerequisites
- Python 3.10, 3.11, 3.12, 3.13, or 3.14

### 2. Clone the Repository
```bash
git clone https://github.com/24f2006816/scholarship-intelligence-crawler.git
cd scholarship-intelligence-crawler
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the Multi-Run Demonstration CLI
Execute the multi-run crawler to demonstrate initial discovery (Run 1) followed by updates, change detection, and stale marking (Run 2):
```bash
python run_crawler.py --demo
```

### 5. Launch the Interactive Dashboard
```bash
streamlit run app.py
```
*Open `http://localhost:8501` in your browser to interact with the dashboard.*

---

## 💻 CLI Commands Reference

| Command | Description |
|---|---|
| `python run_crawler.py --demo` | Run full multi-run demonstration (Run 1 baseline + Run 2 changes) |
| `python run_crawler.py --run` | Trigger fresh live crawl cycle across official portals |
| `python run_crawler.py --stats` | Display summary intelligence metrics and distributions |
| `python run_crawler.py --list` | List all discovered scholarships with confidence scores |
| `python run_crawler.py --changes` | View the historical change detection audit log |
| `python run_crawler.py --export-json out.json` | Export entire database to formatted JSON |
| `python run_crawler.py --export-csv out.csv` | Export scholarships summary table to CSV |
| `python -m unittest discover tests` | Run complete unit and integration test suite |

---

## 📐 Verification & Confidence Scoring Formula

Confidence score ($0.0 \text{ to } 100.0\%$) is deterministically calculated using:

$$\text{Score} = W_{\text{domain}} + W_{\text{live}} + W_{\text{app}} + W_{\text{elig}} + W_{\text{date}} + W_{\text{fresh}} - \text{Penalties}$$

- **Domain Authority ($W_{\text{domain}} = 30\%$)**: Government Central/State (`.gov.in`, `.nic.in` = 30), University (`.ac.in` = 28), Corporate CSR / Foundation (27).
- **Live Reachability ($W_{\text{live}} = 20\%$)**: Active HTTP 200 OK with verified content length.
- **Application Portal Presence ($W_{\text{app}} = 15\%$)**: Direct registration / application URL verified.
- **Eligibility Grounding ($W_{\text{elig}} = 15\%$)**: Verbatim text evidence supporting academic, income, and category requirements.
- **Timeline & Deadline Support ($W_{\text{date}} = 10\%$)**: Verified standard ISO deadline.
- **Freshness & Consistency ($W_{\text{fresh}} = 10\%$)**: Active cycle without contradiction.

> **Threshold Rule**: Only records scoring $\ge 95.0\%$ are marked **`VERIFIED`**. Below 95.0% requires review (**`REVIEW_REQUIRED`**). Past deadlines are tagged **`EXPIRED`**.

---

## 🗂️ Project Structure

```
scholarship_intelligence_crawler/
├── app.py                     # Interactive Streamlit Web Dashboard
├── run_crawler.py             # CLI Runner & Demonstration Entrypoint
├── requirements.txt           # Python Dependencies
├── README.md                  # Project Documentation & Setup Guide
├── crawler/
│   ├── __init__.py
│   ├── discovery.py           # Discovery engine & domain authority classifier
│   ├── spider.py              # HTTP Spider with clean text extraction
│   ├── extractor.py           # Grounded 20+ field extractor & anti-hallucination guards
│   ├── verifier.py            # Deterministic confidence scorer & status engine
│   ├── change_detector.py     # Field diffing & change history logger
│   └── runner.py              # Multi-run orchestrator (Run 1 -> Run 2 diffing)
├── database/
│   ├── __init__.py
│   ├── models.py              # Schema models (Scholarship, ChangeRecord, CrawlRun)
│   └── db_manager.py          # SQLite CRUD, transactions, queries, exports
├── data/
│   ├── seed_scholarships.py   # Ground-truth authentic seed data (25+ scholarships)
│   └── scholarships.db        # SQLite Database with populated records & audit trail
├── docs/
│   └── TECHNICAL_NOTE.md      # Comprehensive 3-page Technical Architecture Note
└── tests/
    ├── __init__.py
    ├── test_database.py       # Database CRUD & metrics unit tests
    ├── test_crawler.py        # Discovery, extraction, verifier unit tests
    └── test_change_detection.py # Diffing & multi-run change detection tests
```

---

## 🧪 Testing & Verification

Run automated test suite:
```bash
python3 -m unittest discover -s tests -v
```
Output:
```
test_diff_detection (test_change_detection.TestChangeDetectionEngine) ... ok
test_multi_run_simulation (test_change_detection.TestChangeDetectionEngine) ... ok
test_anti_hallucination_defaults (test_crawler.TestCrawlerComponents) ... ok
test_domain_classification (test_crawler.TestCrawlerComponents) ... ok
test_expired_scholarship_detection (test_crawler.TestCrawlerComponents) ... ok
test_verifier_confidence_and_status (test_crawler.TestCrawlerComponents) ... ok
test_change_detection_logging (test_database.TestDatabaseManager) ... ok
test_metrics_calculation (test_database.TestDatabaseManager) ... ok
test_upsert_and_retrieve_scholarship (test_database.TestDatabaseManager) ... ok

----------------------------------------------------------------------
Ran 9 tests in 1.05s

OK
```

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
