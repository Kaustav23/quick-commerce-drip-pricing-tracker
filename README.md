# Quick-Commerce Drip Pricing & Dark Pattern Tracker (Consumer Analytics + NLP)

A layman-friendly Python & Streamlit analytics application for auditing checkout drip pricing, isolating 18% GST on surcharges, scoring platform transparency (0–100) against India's **CCPA Dark Patterns Guidelines (2023)** and **Consumer Protection (E-Commerce) (Amendment) Rules (2026)**, and classifying consumer grievances offline with VADER + TF-IDF NLP.

## Key Features

- **Strict Three-Tier Data Integrity (Zero Hallucinations):**
  - **Tier A (`regulatory_benchmarks.py`):** Verified statutory rules, enforcement records, LocalCircles (2025–2026) & Datum Intelligence (June 2026) audits, and peer-reviewed academic citations.
  - **Tier B (`data_loader.py`):** Blank downloadable CSV templates (`cart_audit_template.csv`, `grievance_text_template.csv`) with strict schema validation plus an interactive **Live Receipt Calculator**.
  - **Tier C (`is_calibration_fixture = True`):** 12 deterministic checkout rule-testing scenarios and 15 canonical regulatory test utterances, always labeled with a clear calibration banner.
- **Deterministic Verdict Engine (`verdict_engine.py`):** Computes Drip Inflation %, Hidden Burden %, 18% GST on Fees, 5 deterministic CCPA legal breach flags, and the 0–100 **Platform Transparency Index**.
- **Offline Consumer Grievance NLP (`nlp_grievance_analyzer.py`):** Runs locally with zero LLM API keys using VADER sentiment, TF-IDF term salience, and weighted 5-category CCPA dark-pattern lexicon matching.

## Project Structure

```text
quick_commerce_drip_pricing_tracker/
├── app.py                        # 5-tab layman-friendly Streamlit dashboard
├── regulatory_benchmarks.py      # Tier A verified statutory & empirical constants
├── verdict_engine.py             # Mathematical formulas, 5 CCPA flags & 0–100 index
├── nlp_grievance_analyzer.py     # Offline VADER + TF-IDF + CCPA lexicon NLP
├── data_loader.py                # Tier B CSV validators/templates & Tier C fixtures
├── requirements.txt              # Pinned Python dependencies
├── METHODOLOGY_AND_CITATIONS.md  # Full formulas, legal mapping & bibliography
├── README.md                     # Setup, usage & architecture guide
└── tests/
    └── test_verdict_engine.py    # Automated unit tests for math, flags & NLP
```

## Quick Start

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 2. Install pinned dependencies
pip install -r requirements.txt

# 3. Run unit tests
pytest tests/test_verdict_engine.py -v

# 4. Launch the Streamlit dashboard
streamlit run app.py
```

## Auditing Your Own Real Orders or Complaints

1. Open **Tab 5 (Methodology, Citations & Templates)** and download `cart_audit_template.csv` or `grievance_text_template.csv`.
2. Fill in rows from your own checkout screenshots/receipts or Reddit/Play Store complaint exports.
3. Upload the completed CSV in the **Sidebar** (for checkout receipts) or **Tab 3** (for consumer complaints).
4. For quick single-order checks without a CSV, use the **Audit Your Own Receipt** calculator in **Tab 1** or the **Live Offline NLP Box** in **Tab 3**.
