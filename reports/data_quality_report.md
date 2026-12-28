# Data quality report

| Check | Count |
|---|---|
| raw rows | 40,949 |
| exact duplicate rows removed | 48 |
| invalid rows removed | 0 |
| removed or error rows | 23 |
| repeat trending rows collapsed | 34,550 |
| removed videos excluded | 4 |
| final videos | 6,347 |
| zero view videos | 0 |
| comments disabled videos | 105 |
| ratings disabled videos | 30 |
| er eligible videos | 6,228 |
| viral views cutoff | 25,192,923 |
| viral videos flagged | 64 |

## Rules applied
1. Exact duplicate rows are dropped.
2. Rows with unparseable dates or counts, negative counts, or a broken ID are dropped.
3. Each video is counted once, using its latest trending snapshot (counts are cumulative).
4. A video marked removed or errored in any snapshot is excluded.
5. Zero views, disabled comments or disabled ratings give a blank engagement rate.
6. Viral videos (top 1% by views) are flagged and kept; medians limit their influence.
