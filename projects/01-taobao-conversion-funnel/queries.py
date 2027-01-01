from pathlib import Path

import duckdb

BASE = Path(__file__).resolve().parent
DATA = BASE / "data" / "UserBehavior.csv"


def connect(path: Path = DATA, threads: int = 4) -> duckdb.DuckDBPyConnection:
    if not path.exists():
        raise SystemExit(f"找不到数据文件：{path}\n请先按 data/README.md 下载到该目录。")
    con = duckdb.connect()
    con.execute(f"SET threads={threads}")
    p = path.as_posix().replace("'", "''")
    con.execute(
        f"""
CREATE VIEW ub AS
SELECT CAST(user_id AS BIGINT) AS user_id,
       CAST(item_id AS BIGINT) AS item_id,
       CAST(behavior_type AS INT) AS behavior_type,
       user_geohash,
       CAST(item_category AS BIGINT) AS item_category,
       CAST(strptime(time, '%Y-%m-%d %H') AS TIMESTAMP) AS ts
FROM read_csv('{p}', header=true, columns={{
  'user_id':'VARCHAR', 'item_id':'VARCHAR', 'behavior_type':'VARCHAR',
  'user_geohash':'VARCHAR', 'item_category':'VARCHAR', 'time':'VARCHAR'}})
"""
    )
    return con


def rates(pv: int, intent: int, buy: int) -> dict:
    return {
        "pv_intent": round(intent / pv * 100, 2) if pv else 0,
        "intent_buy": round(buy / intent * 100, 2) if intent else 0,
        "pv_buy": round(buy / pv * 100, 2) if pv else 0,
    }


def quality(con: duckdb.DuckDBPyConnection) -> dict:
    rows, users, items, cats, null_geo = con.execute(
        """
SELECT count(*), count(DISTINCT user_id), count(DISTINCT item_id), count(DISTINCT item_category),
       count(*) FILTER (WHERE user_geohash IS NULL OR user_geohash='')
FROM ub
"""
    ).fetchone()
    dup_rows = con.execute(
        """
SELECT COALESCE(SUM(c - 1), 0)
FROM (SELECT user_id, item_id, behavior_type, ts, count(*) AS c
      FROM ub GROUP BY 1, 2, 3, 4 HAVING c > 1)
"""
    ).fetchone()[0]
    return {
        "rows": int(rows),
        "users": int(users),
        "items": int(items),
        "cats": int(cats),
        "null_geohash": int(null_geo),
        "dup_rows": int(dup_rows),
    }


def funnel(con: duckdb.DuckDBPyConnection) -> dict:
    pv, fav, cart, buy = con.execute(
        """
SELECT SUM(behavior_type=1), SUM(behavior_type=2), SUM(behavior_type=3), SUM(behavior_type=4)
FROM ub
"""
    ).fetchone()
    return {"pv": int(pv), "fav": int(fav), "cart": int(cart), "buy": int(buy)}


def funnel_dedup(con: duckdb.DuckDBPyConnection) -> dict:
    pv, intent, buy = con.execute(
        """
SELECT sum(behavior_type=1), sum(behavior_type IN (2, 3)), sum(behavior_type=4)
FROM (SELECT DISTINCT user_id, item_id, behavior_type, ts FROM ub)
"""
    ).fetchone()
    return {"pv": int(pv), "intent": int(intent), "buy": int(buy)}


def users(con: duckdb.DuckDBPyConnection) -> dict:
    uv, buyer, repeat_buyer = con.execute(
        """
SELECT (SELECT count(DISTINCT user_id) FROM ub),
       (SELECT count(DISTINCT user_id) FROM ub WHERE behavior_type=4),
       (SELECT count(*) FROM (SELECT user_id FROM ub WHERE behavior_type=4
                              GROUP BY user_id HAVING count(DISTINCT CAST(ts AS DATE)) >= 2))
"""
    ).fetchone()
    return {"uv": int(uv), "buyer": int(buyer), "repeat_buyer": int(repeat_buyer)}


def daily(con: duckdb.DuckDBPyConnection):
    return con.execute(
        """
SELECT CAST(ts AS DATE) AS d,
       SUM(behavior_type=1) AS pv,
       SUM(behavior_type IN (2, 3)) AS intent,
       SUM(behavior_type=4) AS buy,
       count(DISTINCT user_id) AS uv,
       count(DISTINCT CASE WHEN behavior_type=4 THEN user_id END) AS payers
FROM ub GROUP BY d ORDER BY d
"""
    ).fetchdf()


def hourly(con: duckdb.DuckDBPyConnection):
    return con.execute(
        """
WITH h AS (
  SELECT CAST(ts AS DATE) AS d, hour(ts) AS h,
         count(*) FILTER (WHERE behavior_type=1) AS pv,
         count(DISTINCT CASE WHEN behavior_type=1 THEN user_id END) AS uv
  FROM ub GROUP BY 1, 2
)
SELECT h, avg(pv) AS pv, avg(uv) AS uv FROM h GROUP BY 1 ORDER BY 1
"""
    ).fetchdf()


def peak_share(con: duckdb.DuckDBPyConnection) -> float:
    return con.execute(
        """
SELECT round(sum(behavior_type=1 AND hour(ts) BETWEEN 19 AND 22) * 100.0 / sum(behavior_type=1), 2)
FROM ub
"""
    ).fetchone()[0]


def intent_mapping(con: duckdb.DuckDBPyConnection) -> list[tuple]:
    return con.execute(
        """
WITH b AS (SELECT DISTINCT user_id, item_id FROM ub WHERE behavior_type=4)
SELECT '加购' AS kind, count(*) AS pairs,
       ROUND((SELECT count(*) FROM (SELECT DISTINCT user_id,item_id FROM ub WHERE behavior_type=3) c
              JOIN b USING(user_id,item_id))*100.0/count(*), 2) AS conv
FROM (SELECT DISTINCT user_id,item_id FROM ub WHERE behavior_type=3) c
UNION ALL
SELECT '收藏',
       count(*),
       ROUND((SELECT count(*) FROM (SELECT DISTINCT user_id,item_id FROM ub WHERE behavior_type=2) f
              JOIN b USING(user_id,item_id))*100.0/count(*), 2)
FROM (SELECT DISTINCT user_id,item_id FROM ub WHERE behavior_type=2) f
"""
    ).fetchall()


def repurchase_gaps(con: duckdb.DuckDBPyConnection):
    return con.execute(
        """
WITH d AS (SELECT DISTINCT user_id, CAST(ts AS DATE) AS dt FROM ub WHERE behavior_type=4),
g AS (SELECT date_diff('day', lag(dt) OVER (PARTITION BY user_id ORDER BY dt), dt) AS gap FROM d)
SELECT CASE WHEN gap<=3 THEN '1-3天' WHEN gap<=7 THEN '4-7天' WHEN gap<=10 THEN '8-10天'
            WHEN gap<=15 THEN '11-15天' ELSE '16天以上' END AS gap_bucket,
       count(*) AS n, min(gap) AS ord
FROM g WHERE gap IS NOT NULL GROUP BY gap_bucket ORDER BY ord
"""
    ).fetchdf()


def purchase_freq(con: duckdb.DuckDBPyConnection):
    return con.execute(
        """
WITH f AS (SELECT user_id, count(*) AS n FROM ub WHERE behavior_type=4 GROUP BY 1)
SELECT CASE WHEN n=1 THEN '1 次' WHEN n<=5 THEN '2–5 次' WHEN n<=10 THEN '6–10 次'
            WHEN n<=20 THEN '11–20 次' WHEN n<=50 THEN '21–50 次' ELSE '50 次以上' END AS bucket,
       count(*) AS buyers, round(avg(n), 1) AS avg_orders, min(n) AS ord
FROM f GROUP BY bucket ORDER BY ord
"""
    ).fetchdf()


def rfm(con: duckdb.DuckDBPyConnection) -> dict:
    rows = con.execute(
        """
WITH f AS (
  SELECT user_id,
         date_diff('day', max(CAST(ts AS DATE)), DATE '2014-12-18') AS recency,
         count(*) AS freq
  FROM ub WHERE behavior_type=4 GROUP BY 1
),
g AS (SELECT recency, freq, avg(recency) OVER () AS ar, avg(freq) OVER () AS af FROM f)
SELECT CASE WHEN recency <= ar THEN 1 ELSE 0 END AS r,
       CASE WHEN freq > af THEN 1 ELSE 0 END AS f,
       count(*) AS users,
       round(any_value(ar), 2) AS avg_r,
       round(any_value(af), 2) AS avg_f
FROM g GROUP BY 1, 2
"""
    ).fetchall()
    return {
        "counts": {(r, f): int(n) for r, f, n, _, _ in rows},
        "avg_r": rows[0][3],
        "avg_f": rows[0][4],
    }
