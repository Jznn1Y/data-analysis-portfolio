import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

KAGGLE = "https://www.kaggle.com/api/v1/datasets/download/yijiajia/taobao-userbehavior"
OUT = r"D:\data\taobao_raw.zip"
TMP = r"D:\data\parts"
THREADS = 8

os.makedirs(TMP, exist_ok=True)

# Kaggle 的下载入口不接受 Range，要先普通 GET 拿到跳转后的签名地址
probe = urllib.request.Request(KAGGLE, headers={"User-Agent": "curl/8.0"})
with urllib.request.urlopen(probe, timeout=120) as r:
    url = r.geturl()
    total = int(r.headers.get("Content-Length"))
print(f"redirect ok, total {total/1024/1024:.1f} MB", flush=True)

size = (total + THREADS - 1) // THREADS
done = [0] * THREADS


def fetch(i):
    start = i * size
    end = min(total - 1, start + size - 1)
    if start > end:
        return
    path = os.path.join(TMP, f"part{i:02d}")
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


with ThreadPoolExecutor(max_workers=THREADS) as pool:
    futures = [pool.submit(fetch, i) for i in range(THREADS)]
    while any(not f.done() for f in futures):
        time.sleep(5)
        print(f"progress: {sum(done)/1024/1024:.1f} MB / {total/1024/1024:.1f} MB", flush=True)
    for f in futures:
        f.result()

parts = [os.path.join(TMP, f"part{i:02d}") for i in range(THREADS)]
sizes = [os.path.getsize(p) for p in parts]
if sum(sizes) != total:
    print(f"size mismatch: {sum(sizes)} vs {total}", flush=True)
    sys.exit(2)
with open(OUT, "wb") as out:
    for p in parts:
        with open(p, "rb") as f:
            out.write(f.read())
print(f"DONE {os.path.getsize(OUT)/1024/1024:.1f} MB -> {OUT}", flush=True)
