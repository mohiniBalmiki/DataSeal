"""Measures the three metrics from the seminar's evaluation plan on a running node:
hash-generation time, transaction latency and on-chain storage overhead.

    python scripts/benchmark.py            # sizes 1, 10, 50 MB x 5 runs
    python scripts/benchmark.py 5 25 100   # custom sizes in MB
"""
import os
import statistics as st
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.chain import Web3Chain  # noqa: E402
from app.merkle import fingerprint  # noqa: E402

RUNS, FILES = 5, 10
sizes_mb = [int(a) for a in sys.argv[1:]] or [1, 10, 50]
chain = Web3Chain.from_env()

print(f"{'size':>6} {'algo':>9} {'hash ms':>10} {'tx ms':>9} {'gas':>9} {'on-chain B':>11} {'rho = chain/data':>17}")
for mb in sizes_mb:
    per_file = mb * 1024 * 1024 // FILES
    data = {f"shard_{i:02d}.bin": os.urandom(per_file) for i in range(FILES)}
    total = sum(len(v) for v in data.values())
    for algo in ("sha256", "sha3_256"):
        hash_ms, tx_ms, gas = [], [], []
        for run in range(RUNS):
            t0 = time.perf_counter()
            _, root = fingerprint(data, algo)
            hash_ms.append((time.perf_counter() - t0) * 1000)
            tx = chain.register(f"bench-{mb}mb-{algo}", root, f"run{run}", "")
            tx_ms.append(tx["latency_ms"]); gas.append(tx["gas_used"])
        print(f"{mb:>4}MB {algo:>9} {st.mean(hash_ms):>10.1f} {st.mean(tx_ms):>9.1f} {int(st.mean(gas)):>9} {32:>11} {32 / total:>17.2e}")
