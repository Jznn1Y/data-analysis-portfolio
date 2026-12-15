USE taobao;

-- 完全重复的记录有多少
SELECT COUNT(*) AS dup_groups, COALESCE(SUM(c-1),0) AS dup_rows
FROM (
  SELECT user_id, item_id, behavior_type, ts, COUNT(*) AS c
  FROM user_behavior
  GROUP BY user_id, item_id, behavior_type, ts
  HAVING c > 1
) t;

-- 空值情况
SELECT SUM(user_geohash IS NULL OR user_geohash='') AS geohash_null,
       SUM(category_id IS NULL) AS cat_null,
       COUNT(*) AS total
FROM user_behavior;
