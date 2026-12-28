"""Step 1: load, validate, clean and model the YouTube trending posts.

Run from the project root:  python python/clean.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
MODEL = ROOT / "data" / "model"
TIMEZONE = "America/New_York"      # audience is the US; source times are UTC
VIRAL_QUANTILE = 0.99              # top 1% by views = viral outlier
REQUIRED = ["video_id", "trending_date", "title", "channel_title", "category_id",
            "publish_time", "views", "likes", "dislikes", "comment_count",
            "comments_disabled", "ratings_disabled", "video_error_or_removed"]
COUNTS = ["views", "likes", "dislikes", "comment_count"]
FLAGS = ["comments_disabled", "ratings_disabled", "video_error_or_removed"]


def load_categories(path):
    """Return {category_id: category_name} from the YouTube category JSON."""
    with open(path, encoding="utf-8") as f:
        return {int(i["id"]): i["snippet"]["title"] for i in json.load(f)["items"]}


def engagement_rate(likes, comments, views):
    """ER % = (likes + comments) / views * 100. None when views is 0 or missing."""
    if not views or views <= 0:
        return None
    return (likes + comments) / views * 100


def clean(raw, categories):
    """Return (one row per video, dict of data-quality counts)."""
    missing = [c for c in REQUIRED if c not in raw.columns]
    if missing:
        raise ValueError(f"Input is missing columns: {missing}")
    dq = {"raw_rows": len(raw)}
    df = raw[REQUIRED].copy()

    df = df.drop_duplicates()
    dq["exact_duplicate_rows_removed"] = dq["raw_rows"] - len(df)

    for col in FLAGS:
        df[col] = df[col].astype(str).str.strip().str.lower().eq("true")
    for col in COUNTS + ["category_id"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["trending_date"] = pd.to_datetime(df["trending_date"], format="%y.%d.%m", errors="coerce")
    df["publish_utc"] = pd.to_datetime(df["publish_time"], utc=True, errors="coerce")

    bad = (df[COUNTS + ["category_id", "trending_date", "publish_utc"]].isna().any(axis=1)
           | (df[COUNTS] < 0).any(axis=1)
           | df["video_id"].isna() | df["video_id"].astype(str).str.startswith("#"))
    dq["invalid_rows_removed"] = int(bad.sum())
    df = df[~bad]

    # A video trends on many days and its counts are cumulative: keep the latest.
    df = df.sort_values(["video_id", "trending_date", "views"])
    removed_ids = set(df.loc[df["video_error_or_removed"], "video_id"])
    dq["removed_or_error_rows"] = int(df["video_error_or_removed"].sum())
    days = df.groupby("video_id")["trending_date"].nunique().rename("days_trending")
    before = len(df)
    df = df.drop_duplicates("video_id", keep="last").join(days, on="video_id")
    dq["repeat_trending_rows_collapsed"] = before - len(df)

    # Deleted posts: exclude a video if ANY of its snapshots is marked removed.
    df["is_removed"] = df["video_id"].isin(removed_ids)
    dq["removed_videos_excluded"] = int(df["is_removed"].sum())
    df = df[~df["is_removed"]].copy()

    local = df["publish_utc"].dt.tz_convert(TIMEZONE)
    df["publish_local"] = local.dt.tz_localize(None)
    df["publish_date"] = df["publish_local"].dt.normalize()
    df["publish_hour"] = local.dt.hour
    df["day_name"] = local.dt.day_name()
    df["day_num"] = local.dt.dayofweek + 1          # Monday = 1

    df["category_id"] = df["category_id"].astype(int)
    df["category_name"] = df["category_id"].map(categories).fillna("Unknown")
    df[COUNTS] = df[COUNTS].astype("int64")

    df["zero_views"] = df["views"] == 0
    # A disabled metric is stored as 0, which would understate ER, so ER is left blank.
    eligible = ~(df["zero_views"] | df["comments_disabled"] | df["ratings_disabled"])
    df["er_eligible"] = eligible.astype(int)
    df["engagement_rate"] = [
        engagement_rate(l, c, v) if ok else None
        for l, c, v, ok in zip(df["likes"], df["comment_count"], df["views"], eligible)
    ]
    df["engagement_rate"] = df["engagement_rate"].astype(float).round(6)
    cutoff = df["views"].quantile(VIRAL_QUANTILE)
    df["is_viral"] = (df["views"] > cutoff).astype(int)

    dq.update({
        "final_videos": len(df),
        "zero_view_videos": int(df["zero_views"].sum()),
        "comments_disabled_videos": int(df["comments_disabled"].sum()),
        "ratings_disabled_videos": int(df["ratings_disabled"].sum()),
        "er_eligible_videos": int(df["er_eligible"].sum()),
        "viral_views_cutoff": int(cutoff),
        "viral_videos_flagged": int(df["is_viral"].sum()),
    })
    for col in ["comments_disabled", "ratings_disabled"]:
        df[col] = df[col].astype(int)
    return df.drop(columns=["video_error_or_removed", "is_removed", "zero_views"]), dq


def build_star(df):
    """Split the clean table into one fact and four dimensions."""
    channels = pd.DataFrame({"channel_title": sorted(df["channel_title"].unique())})
    channels.insert(0, "channel_id", range(1, len(channels) + 1))
    dates = pd.DataFrame({"full_date": sorted(df["publish_date"].unique())})
    dates.insert(0, "date_key", dates["full_date"].dt.strftime("%Y%m%d").astype(int))
    dates["year_num"] = dates["full_date"].dt.year
    dates["month_num"] = dates["full_date"].dt.month
    dates["month_name"] = dates["full_date"].dt.month_name()
    dates["day_num"] = dates["full_date"].dt.dayofweek + 1
    dates["day_name"] = dates["full_date"].dt.day_name()
    times = pd.DataFrame({"publish_hour": range(24)})
    times["day_part"] = ["Night"] * 6 + ["Morning"] * 6 + ["Afternoon"] * 6 + ["Evening"] * 6
    cats = df[["category_id", "category_name"]].drop_duplicates().sort_values("category_id")

    fact = df.merge(channels, on="channel_title")
    fact["date_key"] = fact["publish_date"].dt.strftime("%Y%m%d").astype(int)
    fact = fact[["video_id", "title", "date_key", "publish_hour", "category_id", "channel_id",
                 "views", "likes", "dislikes", "comment_count", "engagement_rate",
                 "days_trending", "er_eligible", "is_viral",
                 "comments_disabled", "ratings_disabled"]].sort_values("video_id")
    dates["full_date"] = dates["full_date"].dt.strftime("%Y-%m-%d")
    return {"dim_channel": channels, "dim_category": cats, "dim_date": dates,
            "dim_time": times, "fact_video": fact}


def main():
    try:
        raw = pd.read_csv(RAW / "USvideos.csv", dtype=str, keep_default_na=False)
        categories = load_categories(RAW / "US_category_id.json")
    except FileNotFoundError as err:
        sys.exit(f"Data file not found: {err.filename}")
    df, dq = clean(raw, categories)
    OUT.mkdir(parents=True, exist_ok=True)
    MODEL.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "videos_clean.csv", index=False)
    for name, table in build_star(df).items():
        table.to_csv(MODEL / f"{name}.csv", index=False)
    (OUT / "dq_counts.json").write_text(json.dumps(dq, indent=2))
    print(json.dumps(dq, indent=2))


if __name__ == "__main__":
    main()
