import json
import os
import re
import time

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select

from .chain import Web3Chain
from .db import VersionRow, make_session_factory
from .merkle import ALGORITHMS, diff, fingerprint, merkle_root

ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


async def read_files(files: list) -> dict:
    out = {}
    for f in files:
        name = os.path.basename(f.filename or "")
        if not name:
            raise HTTPException(400, "every file needs a name")
        if name in out:
            raise HTTPException(400, f"duplicate file name: {name}")
        out[name] = await f.read()
    if not out:
        raise HTTPException(400, "upload at least one file")
    return out


def create_app(chain=None, database_url: str | None = None) -> FastAPI:
    app = FastAPI(title="DataSeal", description="Tamper-evident versioning for AI training datasets")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
    Session = make_session_factory(database_url or os.getenv("DATABASE_URL", "sqlite:///./dataseal.db"))
    state = {"chain": chain}

    def get_chain():
        if state["chain"] is None:
            try:
                state["chain"] = Web3Chain.from_env()
            except Exception as exc:  # node down or contract not deployed
                raise HTTPException(503, f"blockchain unavailable: {exc}")
        return state["chain"]

    def check_id(dataset_id: str):
        if not ID_RE.match(dataset_id):
            raise HTTPException(400, "dataset id: 1-64 chars of letters, digits, '.', '_' or '-'")

    @app.get("/health")
    def health():
        try:
            get_chain()
            return {"status": "ok", "chain": "connected"}
        except HTTPException as e:
            return {"status": "degraded", "chain": e.detail}

    @app.get("/datasets")
    def list_datasets():
        with Session() as s:
            rows = s.execute(select(VersionRow.dataset_id, func.count()).group_by(VersionRow.dataset_id)).all()
        return [{"dataset_id": d, "versions": n} for d, n in rows]

    @app.post("/datasets/{dataset_id}/versions", status_code=201)
    async def register_version(
        dataset_id: str,
        files: list[UploadFile] = File(...),
        label: str = Form(""),
        licence_uri: str = Form(""),
        algorithm: str = Form("sha256"),
    ):
        check_id(dataset_id)
        if algorithm not in ALGORITHMS:
            raise HTTPException(400, f"algorithm must be one of {ALGORITHMS}")
        data = await read_files(files)
        t0 = time.perf_counter()
        hashes, root = fingerprint(data, algorithm)
        hash_ms = round((time.perf_counter() - t0) * 1000, 3)
        tx = get_chain().register(dataset_id, root, label, licence_uri)
        with Session() as s:
            s.add(VersionRow(dataset_id=dataset_id, idx=tx["index"], label=label, licence_uri=licence_uri, algorithm=algorithm,
                             root=root, manifest=json.dumps(hashes), tx_hash=tx["tx_hash"], gas_used=tx["gas_used"],
                             hash_ms=hash_ms, tx_ms=tx["latency_ms"]))
            s.commit()
        return {"dataset_id": dataset_id, "version": tx["index"], "root": root, "files": len(data), "algorithm": algorithm,
                "tx_hash": tx["tx_hash"], "metrics": {"hash_ms": hash_ms, "tx_latency_ms": tx["latency_ms"], "gas_used": tx["gas_used"],
                                                      "bytes_hashed": sum(len(b) for b in data.values()), "bytes_on_chain": 32}}

    @app.get("/datasets/{dataset_id}/versions")
    def history(dataset_id: str):
        check_id(dataset_id)
        with Session() as s:
            rows = s.scalars(select(VersionRow).where(VersionRow.dataset_id == dataset_id).order_by(VersionRow.idx)).all()
        if not rows:
            raise HTTPException(404, "unknown dataset")
        out = []
        for r in rows:
            rec = get_chain().get_version(dataset_id, r.idx)
            out.append({"version": r.idx, "label": r.label, "licence_uri": rec["licence_uri"], "algorithm": r.algorithm,
                        "root": r.root, "on_chain_root": rec["root"], "records_match": rec["root"] == r.root,
                        "contributor": rec["contributor"], "timestamp": rec["timestamp"], "tx_hash": r.tx_hash,
                        "files": len(r.manifest_dict()), "gas_used": r.gas_used})
        return out

    @app.post("/datasets/{dataset_id}/verify")
    async def verify(dataset_id: str, files: list[UploadFile] = File(...), version: int | None = Form(None)):
        check_id(dataset_id)
        data = await read_files(files)
        with Session() as s:
            q = select(VersionRow).where(VersionRow.dataset_id == dataset_id)
            q = q.where(VersionRow.idx == version) if version is not None else q.order_by(VersionRow.idx.desc())
            row = s.scalars(q).first()
        if row is None:
            raise HTTPException(404, "no such dataset or version")
        t0 = time.perf_counter()
        hashes, root = fingerprint(data, row.algorithm)
        hash_ms = round((time.perf_counter() - t0) * 1000, 3)
        on_chain = get_chain().get_version(dataset_id, row.idx)["root"]
        intact = root == on_chain
        manifest = row.manifest_dict()
        return {
            "dataset_id": dataset_id, "version": row.idx, "intact": intact, "computed_root": root, "on_chain_root": on_chain,
            "changes": diff(manifest, hashes) if not intact else {"modified": [], "missing": [], "added": []},
            # If the stored manifest no longer hashes to the on-chain root, the off-chain copy itself was tampered with.
            "manifest_trustworthy": merkle_root(manifest, row.algorithm) == on_chain,
            "metrics": {"hash_ms": hash_ms},
        }

    return app


app = create_app() if os.getenv("DATASEAL_AUTOSTART", "1") == "1" else None
