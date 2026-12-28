# Problem statement
Content teams need to know what to publish and when. Using US YouTube trending videos, find
the best publish day and hour and rank content types by engagement rate.

# KPI definitions
| KPI | Definition |
|---|---|
| Engagement rate (ER %) | (likes + comments) / views x 100, per video, latest snapshot |
| Median ER % | Middle ER of a group; used for ranking because viral videos barely move it |
| Weighted ER % | sum(likes + comments) / sum(views) x 100 |
| Viral video | Views above the 99th percentile |
| Eligible video | Views > 0 and both comments and ratings enabled |

Dislikes are left out of ER: it follows the common likes-plus-comments definition.
Publish day and hour are converted from UTC to US Eastern time.
Rankings require 30 or more eligible videos in a group.

# Data source
"Trending YouTube Video Statistics" (datasnaek, Kaggle: datasnaek/youtube-new), US files,
obtained from the public GitHub mirror ZhaoyiW/YouTube-Trending-Video-Analysis.
To reduce size, the tags, thumbnail_link and description columns were removed; all rows are kept.
The SHA-256 of the mirror's original CSV is in data/raw/original_sha256.txt.
