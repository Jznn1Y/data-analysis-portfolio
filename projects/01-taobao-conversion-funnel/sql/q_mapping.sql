USE taobao;

SELECT 'type2 收藏假设' AS assumption,
       (SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=2) t) AS intent_pairs,
       (SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=2) t
          JOIN (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=4) b USING(user_id,item_id)) AS bought_pairs;

SELECT 'type3 收藏假设' AS assumption,
       (SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=3) t) AS intent_pairs,
       (SELECT COUNT(*) FROM (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=3) t
          JOIN (SELECT DISTINCT user_id,item_id FROM user_behavior WHERE behavior_type=4) b USING(user_id,item_id)) AS bought_pairs;
