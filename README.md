# Zippto Night Owl

Data Analyst (Gen AI) – Build assessment project.

## Stack
- Python and pandas for profiling, cleaning, statistics and forecasting
- DuckDB SQL for the 12 business questions and unit economics
- Streamlit for the public interactive dashboard
- VS Code for development

## Setup
1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Place the supplied CSV/JSON files in `data/raw/` (do not commit raw assessment data unless permitted).
4. Run the initial audit: `python src/profile_data.py`
5. Clean the data and answer Q1-Q5: `python run.py`

## Project rules
- Preserve raw data; write cleaned outputs separately.
- Convert timestamps to IST before assigning night/day.
- Keep refund rows linked to their original order.
- Document every cleaning rule and row count before/after.
- Do not publish conclusions until queries and calculations are validated.
