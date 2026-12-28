"""Step 3: recheck the engagement rate of 10 posts using only core Python.

Reads the RAW file with the csv module (no pandas), so it is an independent check.
An Excel copy with live formulas is written for hand verification.
"""
import csv
import random
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

ROOT = Path(__file__).resolve().parents[1]


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def latest_snapshots(rows):
    """Keep the latest (trending date, views) row for every video_id."""
    best = {}
    for row in rows:
        key = (datetime.strptime(row["trending_date"], "%y.%d.%m"), int(row["views"]))
        vid = row["video_id"]
        if vid not in best or key >= best[vid][0]:
            best[vid] = (key, row)
    return {vid: row for vid, (_, row) in best.items()}


def main(sample_size=10, seed=24):
    raw = latest_snapshots(read_csv(ROOT / "data" / "raw" / "USvideos.csv"))
    clean = {r["video_id"]: r for r in read_csv(ROOT / "data" / "processed" / "videos_clean.csv")}
    eligible = sorted(v for v, r in clean.items() if r["er_eligible"] == "1")
    results = []
    for vid in random.Random(seed).sample(eligible, sample_size):
        r = raw[vid]
        likes, comments, views = int(r["likes"]), int(r["comment_count"]), int(r["views"])
        manual = (likes + comments) / views * 100
        pipeline = float(clean[vid]["engagement_rate"])
        results.append([vid, likes, comments, views, round(manual, 6), pipeline,
                        "PASS" if abs(manual - pipeline) < 0.00001 else "FAIL"])

    wb = Workbook()
    ws = wb.active
    ws.title = "ER check"
    ws.append(["video_id", "likes", "comments", "views", "excel_er_pct", "python_er_pct", "result"])
    for i, row in enumerate(results, start=2):
        ws.append(row[:4] + [f"=(B{i}+C{i})/D{i}*100", row[5],
                             f'=IF(ABS(E{i}-F{i})<0.00001,"PASS","FAIL")'])
        ws.cell(i, 1).data_type = "s"
    for line in ws.iter_rows():
        for cell in line:
            cell.font = Font(name="Arial", bold=cell.row == 1)
    for col, width in zip("ABCDEFG", [18, 12, 12, 14, 16, 16, 10]):
        ws.column_dimensions[col].width = width
    wb.save(ROOT / "reports" / "verification_10_posts.xlsx")

    passed = sum(r[-1] == "PASS" for r in results)
    print(f"{passed}/{sample_size} posts verified")
    if passed != sample_size:
        raise SystemExit("Verification failed")


if __name__ == "__main__":
    main()
