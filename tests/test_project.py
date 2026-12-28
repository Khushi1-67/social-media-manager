import csv
import json
import re
import sqlite3
import statistics
import sys
from pathlib import Path

import pandas as pd
import pytest
import sqlglot

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from clean import clean, engagement_rate  # noqa: E402

CATS = {10: "Music"}


def post(vid="a", **changes):
    row = dict(video_id=vid, trending_date="18.01.01", title="t", channel_title="c",
               category_id="10", publish_time="2017-12-28T02:00:00.000Z", views="1000",
               likes="50", dislikes="1", comment_count="10", comments_disabled="False",
               ratings_disabled="False", video_error_or_removed="False")
    row.update(changes)
    return row


def run(*rows):
    return clean(pd.DataFrame(rows), CATS)


def test_formula():
    assert engagement_rate(50, 10, 1000) == 6.0


def test_zero_views():
    assert engagement_rate(0, 0, 0) is None
    df, dq = run(post(views="0", likes="0", comment_count="0"), post("b"))
    assert dq["zero_view_videos"] == 1
    assert pd.isna(df.set_index("video_id").loc["a", "engagement_rate"])


def test_deleted_post_excluded_from_every_snapshot():
    df, _ = run(post(), post(trending_date="18.02.01", video_error_or_removed="True"), post("b"))
    assert list(df["video_id"]) == ["b"]


def test_viral_outlier_flagged_and_median_stable():
    rows = [post(f"v{i}") for i in range(200)]
    rows.append(post("viral", views="90000000", likes="100"))
    df, _ = run(*rows)
    assert df.set_index("video_id").loc["viral", "is_viral"] == 1
    assert df["engagement_rate"].median() == 6.0


def test_latest_snapshot_and_duplicates():
    df, dq = run(post(), post(), post(trending_date="18.02.01", views="2000"))
    assert len(df) == 1 and df.iloc[0]["views"] == 2000 and df.iloc[0]["days_trending"] == 2
    assert dq["exact_duplicate_rows_removed"] == 1


def test_disabled_comments_blank_er():
    df, _ = run(post(comments_disabled="True", comment_count="0"))
    assert pd.isna(df.iloc[0]["engagement_rate"])


def test_timezone_conversion():
    df, _ = run(post())                       # 02:00 UTC Thu = 21:00 Wed New York
    assert (df.iloc[0]["day_name"], df.iloc[0]["publish_hour"]) == ("Wednesday", 21)


def test_bad_rows_and_missing_column():
    _, dq = run(post(), post("b", views="abc"), post("c", likes="-5"))
    assert dq["invalid_rows_removed"] == 2
    with pytest.raises(ValueError):
        clean(pd.DataFrame([post()]).drop(columns="views"), CATS)


class Median:
    def __init__(self):
        self.values = []

    def step(self, value):
        if value is not None:
            self.values.append(value)

    def finalize(self):
        return statistics.median(self.values) if self.values else None


@pytest.fixture(scope="module")
def db():
    """Run the Oracle scripts (translated to SQLite) to check their logic."""
    con = sqlite3.connect(":memory:")
    con.create_aggregate("MED_AGG", 1, Median)
    for name in ["01_ddl", "02_load", "03_views"]:
        text = (ROOT / "sql" / f"{name}.sql").read_text(encoding="utf-8")
        text = "\n".join(l for l in text.splitlines() if not l.startswith(("SET ", "--")))
        text = text.replace("CREATE OR REPLACE VIEW", "CREATE VIEW")
        if name == "02_load":
            text = re.sub(r"DATE ('\d{4}-\d\d-\d\d')", r"\1", text).replace("COMMIT;", "")
            con.executescript(text)
            continue
        for stmt in sqlglot.transpile(text.replace("MEDIAN(", "MED_AGG("), read="oracle", write="sqlite"):
            con.execute(stmt.replace("* 100 /", "* 100.0 /"))
    return con


def test_sql_row_count_and_total_views(db):
    kpi = json.loads((ROOT / "reports" / "kpis.json").read_text())
    assert db.execute("SELECT COUNT(*), SUM(views) FROM fact_video").fetchone() == (
        kpi["videos"], kpi["total_views"])


@pytest.mark.parametrize("view,keys,file", [
    ("v_category_rank", ["category_name"], "category_ranking"),
    ("v_day_rank", ["day_name"], "day_ranking"),
    ("v_hour_rank", ["publish_hour"], "hour_ranking"),
    ("v_day_hour_rank", ["day_name", "publish_hour"], "day_hour_ranking")])
def test_sql_matches_python(db, view, keys, file):
    got = pd.read_sql(f"SELECT * FROM {view}", db).set_index(keys).sort_index()
    want = pd.read_csv(ROOT / "reports" / f"{file}.csv").set_index(keys).sort_index()
    assert list(got.index) == list(want.index)
    for col in ["videos", "median_er", "weighted_er"]:
        assert got[col].values == pytest.approx(want[col].values, abs=0.0011)


def test_all_queries_run(db):
    text = (ROOT / "sql" / "04_queries.sql").read_text()
    statements = sqlglot.transpile(text.replace("MEDIAN(", "MED_AGG("), read="oracle", write="sqlite")
    assert len(statements) == 7
    for stmt in statements:
        assert db.execute(stmt.replace("* 100 /", "* 100.0 /")).fetchall()


def test_ten_posts_match():
    with open(ROOT / "data" / "processed" / "videos_clean.csv", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["er_eligible"] == "1"][:10]
    for r in rows:
        manual = (int(r["likes"]) + int(r["comment_count"])) / int(r["views"]) * 100
        assert float(r["engagement_rate"]) == pytest.approx(manual, abs=1e-5)
