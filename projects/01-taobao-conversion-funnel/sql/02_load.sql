USE taobao;

LOAD DATA LOCAL INFILE 'D:/data/UserBehavior.csv'
INTO TABLE user_behavior
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(user_id, item_id, behavior_type, user_geohash, category_id, ts_raw);
