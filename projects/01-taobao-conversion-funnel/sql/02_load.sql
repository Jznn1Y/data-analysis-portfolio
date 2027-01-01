USE taobao;

-- 改成 UserBehavior.csv 的实际路径
LOAD DATA LOCAL INFILE '/path/to/UserBehavior.csv'
INTO TABLE user_behavior
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(user_id, item_id, behavior_type, user_geohash, category_id, ts_raw);
