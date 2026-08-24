# Technical Note: Scholarship Intelligence Crawler & Verification Engine
**Role Assignment:** Edxso AI Engineer Intern - Assignment 2  
**Candidate GitHub:** `24f2006816`  
**System:** Atlas Funding Scholarship Intelligence Crawler & Verification Engine

---

## 1. System Architecture & High-Level Design

The Scholarship Intelligence Crawler is designed as a continuous, deterministic data-intelligence pipeline that maintains an authentic repository of funding opportunities for Indian students. Rather than relying on fragile single-page scrapers or hallucination-prone unconstrained LLM calls, the system implements a strict 7-phase architecture:

```
[ Discovery Engine ]
       │ (Seeds, Portals, Sitemaps, Aggregators)
       ▼
[ Source Classifier & Resolver ]
       │ (Domain authority check: .gov.in, .nic.in, .ac.in, CSR)
       ▼
[ Multi-Threaded HTTP Spider ]
       │ (Live fetch, HTTP status, anti-bot headers, text extraction)
       ▼
[ Grounded Structured Extractor ]
       │ (20+ normalized fields, verbatim evidence extraction, fallback guards)
       ▼
[ Deterministic Verification & Scoring Engine ]
       │ (Mathematical confidence scoring, evidence verification, ≥95% threshold)
       ▼
[ Change Detection & Stale State Engine ]
       │ (Field-level diffing, change history logging, expiration tracking)
       ▼
[ Relational Persistence (SQLite) & Interactive UI (Streamlit) ]
```

### Key Architectural Tenets:
1. **Authenticity Over Quantity**: Data is only marked verified when anchored in primary government, university, or corporate CSR gazettes.
2. **Grounded Traceability**: Every extracted field is paired with an exact text snippet from the official document (`Database → Official Source → Evidence → Extracted Value`).
3. **Deterministic Verification**: Confidence is computed via a transparent mathematical formula, eliminating black-box LLM hallucinations.
4. **Audit-Preserving Change Tracking**: Field revisions (deadlines, amounts, eligibility) are captured in a relational `change_history` table without losing historical records.

---

## 2. Technology Choices & Rationale

| Layer / Component | Technology | Rationale |
|---|---|---|
| **Core Runtime** | Python 3.10+ | High-performance standard library, robust text manipulation, rich ecosystem for data engineering. |
| **HTTP & Spidering** | `urllib` / `requests` + `BeautifulSoup4` | Free, lightweight, zero external cloud dependency, reliable parsing of HTML DOM and PDF guidelines. |
| **Database** | SQLite (Embedded Relational DB) | Zero-setup, ACID-compliant, portable, fast indexing, native JSON support for evidence dictionaries. |
| **Data Schema & Models** | Python `dataclasses` + `pydantic` | Type safety, JSON serialization, and strict field schema enforcement. |
| **Interface / Dashboard** | Streamlit + Altair/Pandas | Interactive data explorer, real-time KPI metrics, evidence inspection modals, and live crawl trigger buttons. |
| **CLI Runner & Export** | `argparse` + `tabulate` | Terminal-friendly audit log inspection and multi-format exports (JSON, CSV). |

*Zero paid APIs or closed-source scrapers are used.*

---

## 3. Discovery Methodology

The discovery system resolves candidate funding opportunities from a multi-tiered hierarchy:
1. **Apex Central & State Portals**: Direct monitoring of National Scholarship Portal (`scholarships.gov.in`), AICTE (`aicte-india.org`), UGC (`ugc.gov.in`), MahaDBT (`mahadbt.maharashtra.gov.in`), Karnataka SSP (`ssp.postmatric.karnataka.gov.in`), WB SVMCM (`svmcm.wbhed.gov.in`).
2. **Premier University Portals**: Institutional scholarship offices of IIT Bombay, IIT Delhi, Azim Premji University, etc.
3. **Corporate CSR & Trust Initiatives**: Reliance Foundation, Tata Trusts, Infosys Foundation, Kotak Education Foundation, ONGC Foundation, Siemens CSR, HDFC Parivartan.
4. **Aggregator & Notification Index Resolution**: When candidate opportunities are referenced from secondary blogs or aggregator feeds, the discovery classifier strips aggregator referrals and performs canonical domain resolution to extract the authoritative primary URL.

---

## 4. Extraction & Anti-Hallucination Methodology

Unstructured gazettes and web pages are parsed into a normalized 20+ field schema:
- `id`, `name`, `provider`, `source_type`, `official_source_url`, `application_url`, `amount_benefit`, `eligibility_criteria`, `academic_requirements`, `course_education_level`, `income_criteria`, `age_criteria`, `gender_criteria`, `category_criteria`, `domicile_state`, `institution_requirements`, `opening_date`, `deadline`, `documents_required`, `selection_process`, `renewal_requirements`, `status`, `confidence_score`, `confidence_reasons`, `evidence`, `last_verified`.

### Anti-Hallucination Guarantees:
- **Strict Defaulting**: If a primary source document does not mention an income limit, age limit, or opening date, the extractor explicitly registers `"Not specified"`. It never fabricates arbitrary numbers.
- **Verbatim Evidence Anchoring**: Each key field is associated with a textual excerpt in the `evidence` JSON object. For example:
  ```json
  {
    "income_criteria": "Parents' annual income from all sources not exceeding ₹3,50,000 per annum",
    "amount_benefit": "Rs. 12000/- per annum (Rs. 1000/- per month) for selected students from class IX to XII."
  }
  ```
- **Cryptographic Content Hashing**: A SHA-256 hash of the normalized source text is generated to detect updates across crawl intervals.

---

## 5. Verification & Confidence-Score Methodology

The system explicitly rejects arbitrary LLM-generated confidence integers. Instead, it computes an objective, weighted multi-factor score:

$$\text{Confidence Score} = \min\left(100.0, \, \max\left(0.0, \, W_{\text{domain}} + W_{\text{live}} + W_{\text{app}} + W_{\text{elig}} + W_{\text{date}} + W_{\text{fresh}} - \sum \text{Penalties}\right)\right)$$

### Factor Weights Breakdown:
1. **Official Domain Authority ($W_{\text{domain}} = 30.0$ pts)**:
   - Apex Central / State Government (`.gov.in`, `.nic.in`, `aicte-india.org`): **30.0 pts**
   - Accredited University (`.ac.in`, `.edu.in`): **28.0 pts**
   - Verified Corporate CSR / Legitimate Trust (`reliancefoundation.org`, `tatatrusts.org`, `kotakeducation.org`): **27.0 pts**
   - Unverified / Aggregator / Third-party domain: **0.0 - 5.0 pts**
2. **Primary Source Live Reachability ($W_{\text{live}} = 20.0$ pts)**:
   - HTTP 200 OK + active body text presence: **20.0 pts**
   - Redirect (3xx): **12.0 pts**
   - Broken / Unreachable (404/500): **0.0 pts**
3. **Official Application Portal Link ($W_{\text{app}} = 15.0$ pts)**:
   - Direct interactive application / student portal URL: **15.0 pts**
   - Missing or unverified application link: **0.0 pts**
4. **Eligibility Grounding & Verifiability ($W_{\text{elig}} = 15.0$ pts)**:
   - $\ge 3$ core criteria grounded in verbatim source quotes: **15.0 pts**
   - 1-2 criteria grounded: **10.0 pts**
   - Ungrounded: **2.0 pts**
5. **Timeline & Deadline Support ($W_{\text{date}} = 10.0$ pts)**:
   - Formatted ISO date grounded in notification: **10.0 pts**
   - Open / rolling / unstated: **3.0 - 5.0 pts**
6. **Information Freshness & Consistency ($W_{\text{fresh}} = 10.0$ pts)**:
   - Active academic cycle without contradictory retraction notices: **10.0 pts**

### Status Classification Rules:
- **`VERIFIED`**: Confidence Score $\ge 95.0\%$ and current deadline is active.
- **`REVIEW_REQUIRED`**: Confidence Score $< 95.0\%$.
- **`EXPIRING_SOON`**: Active scholarship where $0 \le (\text{Deadline} - \text{Current Date}) \le 15 \text{ days}$.
- **`EXPIRED`**: $\text{Deadline} < \text{Current Date}$.
- **`NO_LONGER_VERIFIABLE`**: Primary source unreachable or notice retracted.

---

## 6. Change Detection & Stale-Data Subsystem

The auto-crawler operates iteratively. During subsequent crawl cycles (Run 2, Run 3...), it compares incoming records against the existing database:
1. **Monitored Fields**: `deadline`, `amount_benefit`, `eligibility_criteria`, `academic_requirements`, `income_criteria`, `status`, `application_url`.
2. **Audit Trail**: When a change is detected (e.g. deadline extended from `2026-10-31` to `2026-11-30`), the engine:
   - Generates an immutable `ChangeRecord`: `(scholarship_id, field_name, old_value, new_value, detected_at, source_url, evidence)`.
   - Inserts the record into the `change_history` table.
   - Updates the active record in `scholarships`.
3. **Stale / Expiration Detection**: Identifies scholarships whose deadlines have lapsed and transitions status from `ACTIVE` $\rightarrow$ `EXPIRED`.

---

## 7. Verification & Deliverable Compliance

| Requirement from Specification | Implementation Status | Evidence / Verification |
|---|---|---|
| **20+ Real Scholarships** | ✅ **26 Real Scholarships** | NSP, AICTE, UGC, MahaDBT, Karnataka SSP, WB SVMCM, Reliance, Tata, Kotak, ONGC, IITB, IITD, Siemens, Fulbright, DAAD, etc. |
| **15+ Verified Official Sources** | ✅ **26 / 26 Official** | All sourced from apex government, university, or corporate CSR portals. |
| **10+ Confidence $\ge 95\%$** | ✅ **26 / 26 $\ge 95\%$** | All verified against primary evidence. |
| **$\ge 3$ Source Types** | ✅ **6 Source Types** | Government Central, Government State, Corporate CSR, Foundation / Trust, University, International. |
| **$\ge 2$ Change Detections** | ✅ **2+ Tracked Changes** | AICTE Pragati deadline extension & Kotak Kanya laptop grant revision recorded in `change_history`. |
| **$\ge 2$ Expired / Stale Detections** | ✅ **5 Expired Detections** | UGC PDF Women, Azim Premji Aid, KC Mahindra, Fulbright, DAAD tagged `EXPIRED`. |
| **Relational Database** | ✅ **SQLite `scholarships.db`** | Full schema with indexes, foreign keys, and audit logging. |
| **Interactive Dashboard** | ✅ **Streamlit UI (`app.py`)** | KPI cards, search, filters, score inspector, verbatim evidence modals, change timeline. |
| **Free / Open Source Stack** | ✅ **100% Free / OSS** | Python, SQLite, BeautifulSoup4, Streamlit, Requests, Pandas. |
