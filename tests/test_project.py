"""Checks the cleaning, margin, experiment and dashboard. Needs data/raw. Run: python -m pytest"""

from pathlib import Path

import duckdb
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def queries(con, file):
    text = (ROOT / file).read_text(encoding="utf-8")
    blocks = [b for b in text.split(";") if b.strip()]
    return [con.execute(b).fetchall() for b in blocks]


@pytest.fixture(scope="module")
def con():
    with pytest.MonkeyPatch.context() as mp:
        mp.chdir(ROOT)  # the SQL uses paths relative to the project folder
        db = duckdb.connect()
        db.execute((ROOT / "sql/01_clean.sql").read_text(encoding="utf-8"))
        yield db


def one(con, sql):
    return con.execute(sql).fetchone()


def test_cleaning_counts(con):
    assert one(con, "SELECT count(*) FROM orders")[0] == 316981
    assert one(con, "SELECT (SELECT count(*) FROM typed) - (SELECT count(*) FROM dedup)")[0] == 3702
    assert one(con, "SELECT count(*) FROM raw WHERE ends_with(created_at,'Z')")[0] == 102224


def test_orders_are_unique_and_clean(con):
    assert one(con, "SELECT count(*) - count(DISTINCT order_id), count(DISTINCT city), "
                    "count(*) FILTER (WHERE is_test) FROM orders") == (0, 4, 0)


def test_refunds(con):
    assert one(con, "SELECT count(*) FILTER (WHERE refund > 0), count(*) FILTER (WHERE refund > gmv + 0.01) "
                    "FROM orders") == (10005, 0)


def test_calendar_nights(con):
    assert one(con, "SELECT count(DISTINCT ts_ist::DATE), date_diff('day', min(ts_ist)::DATE, max(ts_ist)::DATE) + 1, "
                    "count(DISTINCT (store_id, ts_ist::DATE)) FROM orders "
                    "WHERE since_launch AND band='night'") == (56, 56, 896)


def test_margin_queries(con):
    q6 = dict(queries(con, "sql/02_questions.sql")[5])
    assert q6 == {"day": 97.17, "night": -21.52}
    rows = [r for r in queries(con, "sql/03_unit_economics.sql")[0] if r[0] == "00-04"]
    total = sum(orders * margin for _, _, orders, margin in rows) / sum(r[2] for r in rows)
    assert total == pytest.approx(-21.52, abs=0.01)


def test_dashboard_data_matches_sql(con):
    night = one(con, "SELECT avg(margin) FROM 'dashboard/orders.parquet' WHERE band='night' AND since_launch")[0]
    assert night == pytest.approx(-21.52, abs=0.005)


def test_experiment(con):
    q12 = queries(con, "sql/02_questions.sql")[11]
    assert q12 == [(0.747, 0.65, 14.85)]
    assert dict(one_row for one_row in con.execute(
        "SELECT experiment_group, count(*) FROM read_csv('data/raw/experiment_assignment.csv') GROUP BY 1"
    ).fetchall()) == {"free_delivery": 21098, "control": 20902}


def test_dashboard_app():
    app = AppTest.from_file(str(ROOT / "dashboard/app.py"), default_timeout=60).run()
    app.sidebar.multiselect[1].select("00-04 night").run()
    assert not app.exception
    assert app.metric[0].value == "29,343"
    app.sidebar.button[0].click().run()
    assert app.metric[0].value == "173,726"
