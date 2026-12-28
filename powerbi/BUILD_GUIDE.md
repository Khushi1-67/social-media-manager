# Build the Power BI dashboard (.pbix)

The .pbix is NOT included: it can only be created in Power BI Desktop (Windows, free).
Allow about 30-45 minutes.

## 1. Load
Get data > Text/CSV, load the five files in `data/model/`. In Power Query check that `full_date`
is Date, `engagement_rate` is Decimal and `video_id` is Text. Close & Apply.

## 2. Model (Model view, all one-to-many, single direction)
- dim_date[date_key] -> fact_video[date_key]
- dim_time[publish_hour] -> fact_video[publish_hour]
- dim_category[category_id] -> fact_video[category_id]
- dim_channel[channel_id] -> fact_video[channel_id]

Select dim_date[day_name] > Column tools > Sort by column > day_num.
Set publish_hour, date_key and the ID columns to "Don't summarize".

## 3. Measures and theme
Add the measures from `measures.dax`. View > Themes > Browse > `theme.json`.

## 4. Page "Overview"
| Visual | Fields |
|---|---|
| 5 cards | Videos, Total Views, Median ER %, Weighted ER %, Viral Videos |
| Bar chart | category_name by Ranked Median ER %, sorted descending |
| Column chart (drill-down) | X: day_name then publish_hour; Y: Median ER % |
| Matrix (heatmap) | rows day_name, columns publish_hour, values Median ER %, background colour scale |
| 4 slicers | category_name, day_name, day_part, is_viral |

Turn on the drill-down arrows of the column chart to go from day to hour.

## 5. Page "Video detail" (drill-through)
Drag category_name into the Drill through box. Add a table: title, channel_title, views,
likes, comment_count, engagement_rate. Right-click a category on Overview to open it.

## 6. Check (no slicers selected)
Videos 6,347; Total Views 12,456,489,178; Median ER % 2.794;
Weighted ER % 3.21; top category Howto & Style.
Save as `powerbi/engagement_dashboard.pbix`.
