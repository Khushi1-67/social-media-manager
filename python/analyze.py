"""Step 2: KPIs, best day/hour, content ranking, charts and written reports."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
REP = ROOT / "reports"
MIN_SAMPLE = 30          # smallest group allowed into a ranking
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def rank(df, keys):
    """Median-ER ranking of groups having at least MIN_SAMPLE eligible videos."""
    g = df[df["er_eligible"] == 1].groupby(keys)
    t = g.agg(videos=("video_id", "size"), median_er=("engagement_rate", "median"),
              likes=("likes", "sum"), comments=("comment_count", "sum"), views=("views", "sum"))
    t["weighted_er"] = (t["likes"] + t["comments"]) / t["views"] * 100
    t = t[t["videos"] >= MIN_SAMPLE].drop(columns=["likes", "comments"])
    return t.sort_values("median_er", ascending=False).round(3).reset_index()


def bar(table, label, title, filename):
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(table[label].astype(str), table["median_er"], color="#2563eb")
    ax.set_title(title)
    ax.set_ylabel("Median engagement rate (%)")
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    fig.tight_layout()
    fig.savefig(REP / "charts" / filename, dpi=130)
    plt.close(fig)


def md_table(t):
    head = "| " + " | ".join(t.columns) + " |\n|" + "---|" * len(t.columns)
    return head + "\n" + "\n".join("| " + " | ".join(map(str, r)) + " |"
                                   for r in t.itertuples(index=False))


def main():
    df = pd.read_csv(OUT / "videos_clean.csv")
    dq = json.loads((OUT / "dq_counts.json").read_text())
    (REP / "charts").mkdir(parents=True, exist_ok=True)

    cats, days, hours = rank(df, "category_name"), rank(df, "day_name"), rank(df, "publish_hour")
    slots = rank(df, ["day_name", "publish_hour"])
    for name, t in [("category_ranking", cats), ("day_ranking", days),
                    ("hour_ranking", hours), ("day_hour_ranking", slots)]:
        t.to_csv(REP / f"{name}.csv", index=False)

    bar(cats, "category_name", "Content types ranked", "category_er.png")
    bar(days.set_index("day_name").reindex(DAYS).reset_index(), "day_name",
        "Engagement by publish day (US Eastern)", "day_er.png")
    bar(hours.sort_values("publish_hour"), "publish_hour",
        f"Engagement by publish hour (groups with {MIN_SAMPLE}+ videos)", "hour_er.png")

    elig = df[df["er_eligible"] == 1]
    heat = elig.pivot_table(index="day_name", columns="publish_hour", values="engagement_rate",
                            aggfunc="median").reindex(index=DAYS, columns=range(24))
    fig, ax = plt.subplots(figsize=(12, 4))
    im = ax.imshow(heat.values, aspect="auto", cmap="YlOrRd")
    ax.set_xticks(range(24), range(24))
    ax.set_yticks(range(7), DAYS)
    ax.set_title("Median ER by day and hour (small cells are less reliable)")
    fig.colorbar(im, ax=ax)
    fig.tight_layout()
    fig.savefig(REP / "charts" / "day_hour_heatmap.png", dpi=130)
    plt.close(fig)

    weighted = (elig["likes"].sum() + elig["comment_count"].sum()) / elig["views"].sum() * 100
    no_viral = elig[elig["is_viral"] == 0]
    kpi = {
        "videos": len(df), "total_views": int(df["views"].sum()),
        "median_er": round(elig["engagement_rate"].median(), 3),
        "weighted_er": round(weighted, 3),
        "median_er_without_viral": round(no_viral["engagement_rate"].median(), 3),
        "best_day": days.iloc[0]["day_name"],
        "best_hour": int(hours.iloc[0]["publish_hour"]),
        "best_slot": f"{slots.iloc[0]['day_name']} {int(slots.iloc[0]['publish_hour']):02d}:00",
        "top_category": cats.iloc[0]["category_name"],
    }
    (REP / "kpis.json").write_text(json.dumps(kpi, indent=2))

    rows = "\n".join(f"| {k.replace('_', ' ')} | {v:,} |" for k, v in dq.items())
    (REP / "data_quality_report.md").write_text(f"""# Data quality report

| Check | Count |
|---|---|
{rows}

## Rules applied
1. Exact duplicate rows are dropped.
2. Rows with unparseable dates or counts, negative counts, or a broken ID are dropped.
3. Each video is counted once, using its latest trending snapshot (counts are cumulative).
4. A video marked removed or errored in any snapshot is excluded.
5. Zero views, disabled comments or disabled ratings give a blank engagement rate.
6. Viral videos (top 1% by views) are flagged and kept; medians limit their influence.
""")

    s = slots.iloc[0]
    (REP / "insights_summary.md").write_text(f"""# Insights summary

US YouTube trending videos, publish times in US Eastern. Ranking metric: median
engagement rate; groups need at least {MIN_SAMPLE} eligible videos.

- **Videos analysed:** {kpi['videos']:,}. Median ER {kpi['median_er']}%, weighted ER {kpi['weighted_er']}%.
- **Best publish day:** {kpi['best_day']} ({days.iloc[0]['median_er']}%).
- **Best publish hour:** {kpi['best_hour']:02d}:00 ({hours.iloc[0]['median_er']}%, {int(hours.iloc[0]['videos'])} videos).
- **Best day and hour combined:** {kpi['best_slot']} ({s['median_er']}%, {int(s['videos'])} videos).
- **Top content type:** {kpi['top_category']}.
- **Viral effect:** median ER without the top 1% is {kpi['median_er_without_viral']}%.

## Content types ranked
{md_table(cats)}

## Days ranked
{md_table(days)}

Days differ by well under 1 percentage point apart from Sunday, so the publish day matters
far less than the content type. The combined day-and-hour slot rests on a small group.

## Recommendations to test
1. Try publishing around {kpi['best_slot']} and compare with your usual slot.
2. Study the formats used in {kpi['top_category']} and {cats.iloc[1]['category_name']}.
3. Compare engagement rate within a category, not across all content.

## Limits
- Only videos that reached Trending are included, so this does not describe all uploads.
- Data covers trending dates from November 2017 to June 2018.
- These are associations, not proof that a day or hour causes higher engagement.
""")
    print(json.dumps(kpi, indent=2))


if __name__ == "__main__":
    main()
