USE taobao;

-- 1 整体漏斗，次数口径
SELECT '漏斗-次数口径' AS metric,
       SUM(behavior_type=1) AS pv,
       SUM(behavior_type=2) AS fav,
       SUM(behavior_type=3) AS cart,
       SUM(behavior_type=4) AS buy,
       ROUND(SUM(behavior_type=2 OR behavior_type=3)/SUM(behavior_type=1)*100,2) AS pv_to_intent,
       ROUND(SUM(behavior_type=4)/SUM(behavior_type=2 OR behavior_type=3)*100,2) AS intent_to_buy,
       ROUND(SUM(behavior_type=4)/SUM(behavior_type=1)*100,2) AS pv_to_buy
FROM user_behavior;

-- 2 复购率，口径：统计期内两天及以上有购买
SELECT '复购率' AS metric,
       COUNT(*) AS buyer_cnt,
       SUM(days>=2) AS repeat_cnt,
       ROUND(SUM(days>=2)/COUNT(*)*100,2) AS repeat_rate
FROM (SELECT user_id, COUNT(DISTINCT DATE(ts)) AS days
      FROM user_behavior WHERE behavior_type=4 GROUP BY user_id) t;

-- 3 复购间隔分布，相对首购日
SELECT gap_bucket, COUNT(*) AS times, ROUND(COUNT(*)/SUM(COUNT(*)) OVER ()*100,2) AS pct
FROM (
  SELECT CASE
           WHEN gap BETWEEN 1 AND 3 THEN '1-3天'
           WHEN gap BETWEEN 4 AND 7 THEN '4-7天'
           WHEN gap BETWEEN 8 AND 10 THEN '8-10天'
           WHEN gap BETWEEN 11 AND 15 THEN '11-15天'
           ELSE '16天以上' END AS gap_bucket
  FROM (
    SELECT DATEDIFF(d, first_d) AS gap
    FROM (
      SELECT user_id, d, MIN(d) OVER (PARTITION BY user_id) AS first_d
      FROM (SELECT DISTINCT user_id, DATE(ts) AS d FROM user_behavior WHERE behavior_type=4) x
    ) y
    WHERE d > first_d
  ) z
) w
GROUP BY gap_bucket
ORDER BY MIN(CASE gap_bucket WHEN '1-3天' THEN 1 WHEN '4-7天' THEN 2 WHEN '8-10天' THEN 3 WHEN '11-15天' THEN 4 ELSE 5 END);

-- 4 双十二当天 vs 平日，同一口径
SELECT CASE WHEN DATE(ts)='2014-12-12' THEN '活动当天' ELSE '平日' END AS grp,
       SUM(behavior_type=1) AS pv,
       SUM(behavior_type=2 OR behavior_type=3) AS intent,
       SUM(behavior_type=4) AS buy,
       ROUND(SUM(behavior_type=2 OR behavior_type=3)/SUM(behavior_type=1)*100,2) AS pv_to_intent,
       ROUND(SUM(behavior_type=4)/SUM(behavior_type=2 OR behavior_type=3)*100,2) AS intent_to_buy
FROM user_behavior
GROUP BY grp;

-- 5 活动前十天意向行为日趋势
SELECT DATE(ts) AS d, SUM(behavior_type=2 OR behavior_type=3) AS intent_cnt, SUM(behavior_type=4) AS buy_cnt
FROM user_behavior
WHERE DATE(ts) BETWEEN '2014-12-01' AND '2014-12-12'
GROUP BY DATE(ts)
ORDER BY d;
