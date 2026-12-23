USE taobao;

DROP TABLE IF EXISTS user_behavior;

CREATE TABLE user_behavior (
  user_id       BIGINT       NOT NULL,
  item_id       BIGINT       NOT NULL,
  behavior_type TINYINT      NOT NULL,
  user_geohash  VARCHAR(12)  NULL,
  category_id   BIGINT       NULL,
  ts_raw        VARCHAR(20)  NOT NULL,
  ts            DATETIME GENERATED ALWAYS AS (
                  STR_TO_DATE(CONCAT(ts_raw, ':00:00'), '%Y-%m-%d %H:%i:%s')
                ) STORED
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
