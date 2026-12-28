-- Reporting views. Groups need 30+ eligible videos (same rule as Python).
CREATE OR REPLACE VIEW v_engagement AS
SELECT f.video_id, f.title, c.category_name, ch.channel_title, d.full_date, d.day_name,
       f.publish_hour, f.views, f.likes, f.comment_count, f.er_eligible, f.is_viral,
       CASE WHEN f.er_eligible = 1
            THEN (f.likes + f.comment_count) * 100 / NULLIF(f.views, 0) END AS er_pct
FROM fact_video f
JOIN dim_category c ON c.category_id = f.category_id
JOIN dim_channel ch ON ch.channel_id = f.channel_id
JOIN dim_date d ON d.date_key = f.date_key;

CREATE OR REPLACE VIEW v_category_rank AS
SELECT category_name, COUNT(*) AS videos,
       ROUND(MEDIAN(er_pct), 3) AS median_er,
       ROUND((SUM(likes) + SUM(comment_count)) * 100 / NULLIF(SUM(views), 0), 3) AS weighted_er
FROM v_engagement
WHERE er_eligible = 1
GROUP BY category_name
HAVING COUNT(*) >= 30;

CREATE OR REPLACE VIEW v_day_rank AS
SELECT day_name, COUNT(*) AS videos,
       ROUND(MEDIAN(er_pct), 3) AS median_er,
       ROUND((SUM(likes) + SUM(comment_count)) * 100 / NULLIF(SUM(views), 0), 3) AS weighted_er
FROM v_engagement
WHERE er_eligible = 1
GROUP BY day_name
HAVING COUNT(*) >= 30;

CREATE OR REPLACE VIEW v_hour_rank AS
SELECT publish_hour, COUNT(*) AS videos,
       ROUND(MEDIAN(er_pct), 3) AS median_er,
       ROUND((SUM(likes) + SUM(comment_count)) * 100 / NULLIF(SUM(views), 0), 3) AS weighted_er
FROM v_engagement
WHERE er_eligible = 1
GROUP BY publish_hour
HAVING COUNT(*) >= 30;

CREATE OR REPLACE VIEW v_day_hour_rank AS
SELECT day_name, publish_hour, COUNT(*) AS videos,
       ROUND(MEDIAN(er_pct), 3) AS median_er,
       ROUND((SUM(likes) + SUM(comment_count)) * 100 / NULLIF(SUM(views), 0), 3) AS weighted_er
FROM v_engagement
WHERE er_eligible = 1
GROUP BY day_name, publish_hour
HAVING COUNT(*) >= 30;
