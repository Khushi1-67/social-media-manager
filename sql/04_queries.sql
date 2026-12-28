-- Q1 Best posting day
SELECT * FROM v_day_rank ORDER BY median_er DESC FETCH FIRST 1 ROWS ONLY;

-- Q2 Best posting hour
SELECT * FROM v_hour_rank ORDER BY median_er DESC FETCH FIRST 1 ROWS ONLY;

-- Q3 Best day and hour slots
SELECT * FROM v_day_hour_rank ORDER BY median_er DESC FETCH FIRST 5 ROWS ONLY;

-- Q4 Content types ranked
SELECT category_name, videos, median_er, weighted_er,
       RANK() OVER (ORDER BY median_er DESC) AS er_rank
FROM v_category_rank ORDER BY er_rank;

-- Q5 Top 3 videos per category (window function, minimum 10000 views)
SELECT category_name, title, views, er_pct, rn
FROM (SELECT category_name, title, views, ROUND(er_pct, 3) AS er_pct,
             ROW_NUMBER() OVER (PARTITION BY category_name
                                ORDER BY er_pct DESC, video_id) AS rn
      FROM v_engagement WHERE er_eligible = 1 AND views >= 10000)
WHERE rn <= 3 ORDER BY category_name, rn;

-- Q6 Effect of viral outliers
SELECT is_viral, COUNT(*) AS videos, ROUND(MEDIAN(er_pct), 3) AS median_er
FROM v_engagement WHERE er_eligible = 1 GROUP BY is_viral ORDER BY is_viral;

-- Q7 Data check: zero-view or ineligible posts
SELECT COUNT(*) AS total_videos,
       SUM(CASE WHEN views = 0 THEN 1 ELSE 0 END) AS zero_view,
       SUM(CASE WHEN er_eligible = 0 THEN 1 ELSE 0 END) AS er_blank
FROM fact_video;
