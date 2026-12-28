# P24 - Social Media Engagement Analysis

## Run (Python 3.10+)
    pip install -r requirements.txt
    python run_all.py

This cleans the data, ranks day, hour and content type, checks 10 posts, writes the Oracle
load script and runs the tests. The notebook is notebooks/engagement_walkthrough.ipynb.

## Oracle SQL (SQL Developer or SQL*Plus, UTF-8)
    @sql/01_ddl.sql
    @sql/02_load.sql
    @sql/03_views.sql
    @sql/04_queries.sql

## Folders
| Folder | Contents |
|---|---|
| data | raw input, cleaned table, star-schema CSVs |
| python | cleaning, analysis, verification, SQL load generator |
| sql | DDL, load, views, queries |
| powerbi | build guide, DAX measures, theme |
| docs | problem and KPIs, star schema, demo script |
| reports | data quality, insights, rankings, charts, 10-post check |
| tests | edge cases and SQL-versus-Python reconciliation |

## Test cases from the brief
| Case | Handling | Test |
|---|---|---|
| Zero views | ER blank, excluded from rankings (none in the real data, so tested with sample rows) | test_zero_views |
| Deleted posts | Removed or errored videos excluded | test_deleted_post_excluded_from_every_snapshot |
| Viral outliers | Flagged, kept, median ranking | test_viral_outlier_flagged_and_median_stable |

## Status
- Python and tests: run and passing.
- Oracle scripts: logic tested by translating to SQLite; NOT yet run on an Oracle server.
- Power BI .pbix: build it with powerbi/BUILD_GUIDE.md.
- GitHub repository and demo video: to be done by the student.

## Publish to GitHub
Create an empty repository on github.com, then:

    git init && git add . && git commit -m "P24 engagement analysis"
    git branch -M main
    git remote add origin <your-repository-url>
    git push -u origin main
