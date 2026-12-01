# DataSeal — tamper-evident versioning for AI training datasets

DataSeal fingerprints a dataset into a **Merkle root**, records that root (plus a version label and licence link) on an
**Ethereum** smart contract, and later tells you whether your copy of the data still matches — and, if not,
**exactly which files were modified, missing or added**.

It turns the ideas from the seminar *"Blockchain-Based Data Provenance and Integrity Framework for Trustworthy AI Datasets"*
into a working full-stack product: data stays off-chain, only 32 bytes per version go on-chain.

```
 React UI ──▶ FastAPI ──▶ hashlib (SHA-256 / SHA3-256) ──▶ Merkle tree ──▶ Web3.py ──▶ DatasetRegistry.sol (Ganache)
                 │                                                                         ▲
                 └──▶ SQL database (per-file hashes, metrics) ── cross-checked against ────┘
```

## Features
- Register dataset **versions** (multi-file upload) → Merkle root anchored on-chain with licence pointer and contributor address
- **Verify** a dataset against any version → intact / tampered, with a per-file diff
- **Double check:** the off-chain manifest is re-hashed and compared with the chain, so tampering with the database is detected too
- SHA-256 or SHA3-256; domain-separated Merkle tree (leaf/node prefixes) with deterministic ordering
- Every request returns the seminar's evaluation metrics: **hash time, transaction latency, gas used, on-chain bytes**
- 22 automated tests, GitHub Actions CI, Docker Compose setup, benchmark script

## Quick start (local)
Requirements: Python 3.11+, Node 18+.

```bash
# 1. Blockchain: compile the contract, start a local Ethereum node (Ganache)
cd contracts && npm install && npm run compile
npm run chain                        # leave running (port 8545)

# 2. Backend (new terminal)
cd backend && pip install -r requirements.txt
python scripts/deploy_contract.py    # deploys the contract, writes contracts/build/address.json
uvicorn app.main:app --port 8000     # API docs: http://localhost:8000/docs

# 3. Frontend (new terminal)
cd frontend && npm install && npm run dev    # http://localhost:5173
```

**Docker (one command):** `docker compose up --build` → UI on :5173, API on :8000. *(Compose file is provided but I could not run Docker in my build environment; the local steps above were tested end-to-end.)*

## API
| Method | Path | Purpose |
|---|---|---|
| POST | `/datasets/{id}/versions` | multipart `files[]`, `label`, `licence_uri`, `algorithm` → register a version |
| POST | `/datasets/{id}/verify` | multipart `files[]`, optional `version` → integrity verdict + per-file diff |
| GET | `/datasets/{id}/versions` | history, cross-checked with the chain |
| GET | `/datasets` | list datasets |
| GET | `/health` | API + blockchain status |

```bash
curl -X POST localhost:8000/datasets/pets/versions -F files=@train.csv -F files=@meta.json -F label=v1 -F licence_uri=https://creativecommons.org/licenses/by/4.0/
curl -X POST localhost:8000/datasets/pets/verify   -F files=@train.csv -F files=@meta.json
```

## Tests and benchmark
```bash
cd backend && python -m pytest -q          # 22 tests (Merkle logic + full API using an in-memory chain)
python scripts/benchmark.py 1 10 50        # hash time, tx latency, gas, overhead on the running node
```
Sample run on a local Ganache node (10 files per dataset, mean of 5 runs; **re-run on your machine before quoting numbers**):

| Dataset | Algorithm | Hash time | Tx latency | Gas | On-chain | Overhead (chain/data) |
|---|---|---|---|---|---|---|
| 1 MB | SHA-256 | 0.9 ms | 87 ms | ~127k | 32 B | 3.1e-5 |
| 10 MB | SHA-256 | 9.2 ms | 81 ms | ~127k | 32 B | 3.1e-6 |
| 50 MB | SHA-256 | 42 ms | 70 ms | ~127k | 32 B | 6.1e-7 |
| 50 MB | SHA3-256 | 159 ms | 56 ms | ~127k | 32 B | 6.1e-7 |

Takeaway: on-chain cost is **constant** (one root per version) while hashing time grows linearly with data size.

## How it maps to the seminar's eight parameters
| Parameter | DataSeal |
|---|---|
| Platform | Ethereum (Ganache test network), Solidity 0.8 |
| Consensus | Ganache automine (dev chain) — a public/permissioned network would change this |
| Storage split | Data + per-file hashes off-chain; root, label, licence URI, contributor on-chain |
| Hashing | SHA-256 / SHA3-256, Merkle tree with domain separation |
| Access control | None yet (single signer) — see roadmap |
| Domain | AI training datasets |
| Scalability | Constant on-chain cost per version; linear hashing cost |
| Evaluation metrics | Hash time, tx latency, gas, storage overhead |

## Limitations (be upfront in interviews)
- The chain proves a dataset is **unchanged since registration**, not that the data or labels were correct or lawfully obtained.
- Ganache is a local test chain; no real security or decentralisation guarantees.
- No user accounts or access control yet; one backend account signs all transactions.
- The licence field is a pointer; DataSeal does not check that the URL is valid or the licence is genuine.

## Roadmap ideas
JWT login + roles · Merkle **proofs** to verify a single file without the whole dataset · IPFS storage for the files · deploy the contract to a public testnet (Sepolia) · Hardhat tests for the contract · progress bar for large uploads.

## Project layout
```
contracts/   DatasetRegistry.sol, compile.js (solc-js), build/ (ABI + bytecode)
backend/     FastAPI app (merkle.py, chain.py, db.py, main.py), scripts/, tests/
frontend/    React + Vite UI
```
