-- Oracle 12c+ star schema. Run once, in order 01 -> 02 -> 03 -> 04.
-- To re-run, drop fact_video first, then the four dimension tables.
CREATE TABLE dim_channel (
  channel_id     NUMBER(8)          PRIMARY KEY,
  channel_title  VARCHAR2(200 CHAR) NOT NULL
);
CREATE TABLE dim_category (
  category_id    NUMBER(4)          PRIMARY KEY,
  category_name  VARCHAR2(50 CHAR)  NOT NULL
);
CREATE TABLE dim_date (
  date_key       NUMBER(8)          PRIMARY KEY,
  full_date      DATE               NOT NULL,
  year_num       NUMBER(4),
  month_num      NUMBER(2),
  month_name     VARCHAR2(10),
  day_num        NUMBER(1),
  day_name       VARCHAR2(10)
);
CREATE TABLE dim_time (
  publish_hour   NUMBER(2)          PRIMARY KEY,
  day_part       VARCHAR2(10)
);
CREATE TABLE fact_video (
  video_id          VARCHAR2(20)       PRIMARY KEY,
  title             VARCHAR2(400 CHAR),
  date_key          NUMBER(8)          NOT NULL REFERENCES dim_date,
  publish_hour      NUMBER(2)          NOT NULL REFERENCES dim_time,
  category_id       NUMBER(4)          NOT NULL REFERENCES dim_category,
  channel_id        NUMBER(8)          NOT NULL REFERENCES dim_channel,
  views             NUMBER(12)         NOT NULL CHECK (views >= 0),
  likes             NUMBER(12)         NOT NULL,
  dislikes          NUMBER(12)         NOT NULL,
  comment_count     NUMBER(12)         NOT NULL,
  engagement_rate   NUMBER(12,6),
  days_trending     NUMBER(4),
  er_eligible       NUMBER(1)          NOT NULL,
  is_viral          NUMBER(1)          NOT NULL,
  comments_disabled NUMBER(1),
  ratings_disabled  NUMBER(1)
);
