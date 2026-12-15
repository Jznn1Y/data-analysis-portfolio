USE taobao;

-- A 复购间隔：相邻两次购买日的间隔，而不是距首购日
SELECT gap_bucket, COUNT(*) AS times, ROUND(COUNT(*)/SUM(COUNT(*)) OVER ()*100,2) AS pct
FROM (
  SELECT CASE
           WHEN gap BETWEEN 1 AND 3 THEN '1-3天'
           WHEN gap BETWEEN 4 AND 7 THEN '4-7天'
           WHEN gap BETWEEN 8 AND 10 THEN '8-10天'
           WHEN gap BETWEEN 11 AND 15 THEN '11-15天'
           WHEN gap BETWEEN 16 AND 20 THEN '16-20天'
           ELSE '21天以上' END AS gap_bucket,
         CASE WHEN gap BETWEEN 1 AND 3 THEN 1
              WHEN gap BETWEEN 4 AND 7 THEN 2
              WHEN gap BETWEEN 8 AND 10 THEN 3
              WHEN gap BETWEEN 11 AND 15 THEN 4
              WHEN gap BETWEEN 16 AND 20 THEN 5
              ELSE 6 END AS ord
  FROM (
    SELECT DATEDIFF(d, LAG(d) OVER (PARTITION BY user_id ORDER BY d)) AS gap
    FROM (SELECT DISTINCT user_id, DATE(ts) AS d FROM user_behavior WHERE behavior_type=4) x
  ) y
  WHERE gap IS NOT NULL
) z
GROUP BY gap_bucket, ord
ORDER BY ord;

-- B 成交归因：成交商品中曾被加购、曾被收藏的比例
SELECT
  (SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=4) b) AS buy_pairs,
  (SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=4) b
     JOIN (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=3) c USING(user_id,item_id)) AS buy_with_cart,
  (SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=4) b
     JOIN (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=2) f USING(user_id,item_id)) AS buy_with_fav;

-- C 收藏、加购的商品最后被同一用户买走的比例
SELECT '收藏' AS kind,
  (SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=2) t) AS pairs,
  (SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=2) t
     JOIN (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=4) b USING(user_id,item_id)) AS bought,
  ROUND((SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=2) t
     JOIN (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=4) b USING(user_id,item_id)) /
     (SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=2) t)*100,2) AS conv
UNION ALL
SELECT '加购' AS kind,
  (SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=3) t) AS pairs,
  (SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=3) t
     JOIN (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=4) b USING(user_id,item_id)) AS bought,
  ROUND((SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=3) t
     JOIN (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=4) b USING(user_id,item_id)) /
     (SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=3) t)*100,2) AS conv;
