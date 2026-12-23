import argparse
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KAGGLE = "https://www.kaggle.com/api/v1/datasets/download/yijiajia/taobao-userbehavior"
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
THREADS = 8


def main() -> None:
    ap = argparse.ArgumentParser(description="多线程下载淘宝用户行为数据压缩包")
    ap.add_argument("--out", type=Path, default=DATA_DIR / "UserBehavior.zip", help="输出 zip 路径")
    ap.add_argument("--tmp", type=Path, default=DATA_DIR / "parts", help="分片临时目录")
    ap.add_argument("--threads", type=int, default=THREADS, help="并发线程数")
    args = ap.parse_args()
    out, tmp, threads = args.out, args.tmp, args.threads
    tmp.mkdir(parents=True, exist_ok=True)
    out.parent.mkdir(parents=True, exist_ok=True)

    probe = urllib.request.Request(KAGGLE, headers={"User-Agent": "curl/8.0"})
    with urllib.request.urlopen(probe, timeout=120) as r:
        url = r.geturl()
        total = int(r.headers.get("Content-Length"))
    print(f"redirect ok, total {total/1024/1024:.1f} MB", flush=True)

    size = (total + threads - 1) // threads
    done = [0] * threads

    def fetch(i):
        start = i * size
        end = min(total - 1, start + size - 1)
        if start > end:
            return
        path = tmp / f"part{i:02d}"
        for attempt in range(8):
            got = os.path.getsize(path) if os.path.exists(path) else 0
            if got >= end - start + 1:
                return
            req = urllib.request.Request(url, headers={"Range": f"bytes={start+got}-{end}"})
            try:
                with urllib.request.urlopen(req, timeout=120) as r, open(path, "ab") as f:
                    while True:
                        block = r.read(1024 * 256)
                        if not block:
                            break
                        f.write(block)
                        done[i] += len(block)
                return
            except Exception as e:
                print(f"part{i} retry {attempt}: {e}", flush=True)
                time.sleep(3)

    with ThreadPoolExecutor(max_workers=threads) as pool:
        futures = [pool.submit(fetch, i) for i in range(threads)]
        while any(not f.done() for f in futures):
            time.sleep(5)
            print(f"progress: {sum(done)/1024/1024:.1f} MB / {total/1024/1024:.1f} MB", flush=True)
        for f in futures:
            f.result()

    parts = [tmp / f"part{i:02d}" for i in range(threads)]
    sizes = [os.path.getsize(p) for p in parts]
    if sum(sizes) != total:
        print(f"size mismatch: {sum(sizes)} vs {total}", flush=True)
        sys.exit(2)
    with open(out, "wb") as target:
        for p in parts:
            with open(p, "rb") as f:
                target.write(f.read())
    print(f"DONE {os.path.getsize(out)/1024/1024:.1f} MB -> {out}", flush=True)
    print("解压后把 UserBehavior.csv 放到上一级 data/ 目录即可运行 analysis.py", flush=True)


if __name__ == "__main__":
    main()
