<p align="center">
  <img src="dashboard/logo.svg" width="110" alt="Zippto Night Owl logo">
</p>

<h1 align="center">Zippto Night Owl</h1>

<p align="center">Are late-night grocery orders making or losing money?</p>

<div align="center">

[![Dashboard](https://img.shields.io/badge/dashboard-live-success)](https://zippto-night-owl-mp.streamlit.app)
[![Report](https://img.shields.io/badge/report-PDF-blue)](reports/report.pdf)
![Python](https://img.shields.io/badge/python-3-blue)
![SQL](https://img.shields.io/badge/SQL-DuckDB-lightgrey)

</div>

---

## Table of Contents

- [The answer](#the-answer)
- [All 12 questions](#all-12-questions)
- [Stack](#stack)
- [Dashboard preview](#dashboard-preview)
- [Night margin by city](#night-margin-by-city)
- [Free delivery experiment](#free-delivery-experiment)
- [How it works](#how-it-works)
- [Project structure](#project-structure)
- [Setup](#setup)
- [Assumptions and limits](#assumptions-and-limits)
- [Status](#status)
- [Project rules](#project-rules)

## The answer

Zippto, a 10-minute grocery app, launched midnight–4 AM delivery in 4 cities and waived the fee for a random half of users.

> **Night orders lose money.** Each one loses **₹21.52**, while a day order earns **₹97.17**.
> **Recommendation:** end free night delivery and reduce night stores in Gurugram and Hyderabad.

| Measure (since 28 Sep 2026) | Night | Day |
|---|---:|---:|
| Contribution margin per order | **−₹21.52** | ₹97.17 |
| Average order value | ₹475.08 | ₹575.30 |
| On-time delivery | 80.31% | 66.58% |
| Refund rate | 2.72% | 1.81% |

## All 12 questions

| # | Question | Answer |
|--:|---|---|
| 1 | Delivered orders after cleaning | 316,981 |
| 2 | Net GMV by city since launch | Bengaluru ₹3,21,23,772 · Mumbai ₹2,91,64,027 · Gurugram ₹1,70,17,373 · Hyderabad ₹1,68,15,853 |
| 3 | Night share of orders | 16.89% |
| 4 | Average order value, night / day | ₹475.08 / ₹575.30 |
| 5 | On-time, night / day | 80.31% / 66.58% |
| 6 | Margin per order, night / day | −₹21.52 / ₹97.17 |
| 7 | Most negative city per night order | Hyderabad (−₹52.14) |
| 8 | Night repeat rate | 85.72% |
| 9 | Refund rate, night / day | 2.72% / 1.81% |
| 10 | Duplicate rows removed | 3,702 |
| 11 | Raw rows in UTC | 102,224 |
| 12 | Night orders per user, free / control | 0.747 / 0.650 (+14.85%) |

Queries: [`sql/02_questions.sql`](sql/02_questions.sql)

## Stack

- **Python and pandas** for profiling and statistics
- **DuckDB SQL** for cleaning, the 12 business questions and unit economics
- **Streamlit** for the public interactive dashboard
- **VS Code** for development

## Dashboard preview

[![Dashboard preview](assets/dashboard.png)](https://zippto-night-owl-mp.streamlit.app)

## Night margin by city

| City | Margin per night order |
|---|---:|
| Hyderabad | −₹52.14 |
| Gurugram | −₹50.65 |
| Mumbai | −₹9.41 |
| Bengaluru | −₹1.77 |

## Free delivery experiment

Night orders per assigned user rose **14.85%** (0.747 vs 0.650), but the lift faded to zero and night margin per user fell by ₹12.48 (before store cost).

```mermaid
xychart-beta
    title "Weekly lift in night orders per user (%)"
    x-axis [W1, W2, W3, W4, W5, W6, W7, W8]
    y-axis "Lift %" -5 --> 40
    bar [36.6, 27.2, 12.0, 14.4, 10.2, 12.5, 7.5, 0]
```

## How it works

```mermaid
flowchart LR
    A[Raw CSVs<br>340,249 rows] --> B[Clean<br>DuckDB SQL]
    B --> C[316,981<br>delivered orders]
    C --> D[12 questions]
    C --> E[Unit economics]
    C --> F[Experiment]
    C --> G[Dashboard]
    D & E & F --> H[Report and CFO memo]
```

### Data quality fixes

| Issue | Rows | Fix |
|---|---:|---|
| UTC timestamps mixed with IST | 102,224 | Converted to IST |
| Duplicate order rows | 3,702 | One row per order ID and status |
| Test orders (after deduplication) | 900 | Removed |
| Refund rows | 10,005 | Matched to their orders |
| City spellings | 13 → 4 | Standardised |

## Project structure

```text
Zippto-Night-Owl/
├── dashboard/
│   ├── app.py                  # Streamlit app
│   ├── logo.svg
│   ├── orders.parquet          # compact data for the public app
│   └── requirements.txt
├── data/
│   ├── raw/                    # supplied files (not committed)
│   └── processed/
├── reports/
│   ├── report.pdf              # report and CFO memo
│   └── build_report.py
├── sql/
│   ├── 01_clean.sql            # cleaning rules
│   ├── 02_questions.sql        # the 12 questions
│   └── 03_unit_economics.sql   # margin by hour band and city
├── src/
│   ├── profile_data.py         # first look at the raw data
│   ├── experiment.py           # balance, confidence intervals, weekly lift
│   └── build_dashboard_data.py
├── assets/                   # README images
├── run.py                      # cleans data and answers the questions
└── requirements.txt
```

## Setup

1. Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate      # Windows
source .venv/bin/activate   # Mac or Linux
```

2. Install dependencies: `pip install -r requirements.txt`
3. Place the supplied CSV and JSON files in `data/raw/` (do not commit raw assessment data unless permitted).
4. Run the initial audit: `python src/profile_data.py`
5. Clean the data and answer all 12 questions: `python run.py`
6. Run the experiment analysis: `python src/experiment.py`
7. Build the dashboard data: `python src/build_dashboard_data.py`
8. Start the dashboard: `streamlit run dashboard/app.py`
9. Run the tests: `python -m pytest`

## Assumptions and limits

- Net revenue is 22% of (GMV − discount) plus delivery fee. Refunds are not deducted from margin.
- Night store cost is ₹2,300 × 16 stores × 56 nights.
- Eight weeks of data cannot show long-term habit.

## Status

- [x] Data cleaning and 12 business questions
- [x] Unit economics and experiment analysis
- [x] [Live dashboard](https://zippto-night-owl-mp.streamlit.app)
- [x] [Report with CFO memo](reports/report.pdf)
- [ ] Bonus: day-time behaviour of night users and night demand forecast

## Project rules

- Preserve raw data and write cleaned outputs separately.
- Convert timestamps to IST before assigning night or day.
- Keep refund rows linked to their original order.
- Document every cleaning rule and row count before and after.
- Do not publish conclusions until queries and calculations are validated.

---

<div align="center">Data Analyst (Gen AI) · Build assessment project</div>