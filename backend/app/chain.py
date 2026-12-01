"""Blockchain access. Web3Chain talks to a real node; FakeChain is for tests."""
import json
import os
import time
from pathlib import Path


class Web3Chain:
    def __init__(self, url: str, artifact_path: str, address_path: str):
        from web3 import Web3

        self.w3 = Web3(Web3.HTTPProvider(url))
        if not self.w3.is_connected():
            raise ConnectionError(f"cannot reach blockchain node at {url}")
        abi = json.loads(Path(artifact_path).read_text())["abi"]
        address = json.loads(Path(address_path).read_text())["address"]
        self.contract = self.w3.eth.contract(address=address, abi=abi)
        self.account = self.w3.eth.accounts[0]

    @classmethod
    def from_env(cls):
        root = Path(__file__).resolve().parents[2] / "contracts" / "build"
        return cls(
            os.getenv("CHAIN_URL", "http://127.0.0.1:8545"),
            os.getenv("ARTIFACT_PATH", str(root / "DatasetRegistry.json")),
            os.getenv("ADDRESS_PATH", str(root / "address.json")),
        )

    def register(self, dataset_id: str, root_hex: str, label: str, licence_uri: str) -> dict:
        start = time.perf_counter()
        tx_hash = self.contract.functions.registerVersion(
            dataset_id, bytes.fromhex(root_hex), label, licence_uri
        ).transact({"from": self.account})
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        latency_ms = (time.perf_counter() - start) * 1000
        event = self.contract.events.VersionRegistered().process_receipt(receipt)[0]
        return {
            "tx_hash": tx_hash.hex(),
            "index": int(event["args"]["index"]),
            "gas_used": int(receipt["gasUsed"]),
            "latency_ms": round(latency_ms, 2),
        }

    def get_version(self, dataset_id: str, index: int) -> dict:
        root, label, licence, contributor, ts = self.contract.functions.getVersion(dataset_id, index).call()
        return {"root": root.hex(), "label": label, "licence_uri": licence, "contributor": contributor, "timestamp": int(ts)}


class FakeChain:
    """In-memory stand-in with the same interface (used by the test-suite)."""

    def __init__(self):
        self.store = {}
        self.tx = 0

    def register(self, dataset_id, root_hex, label, licence_uri):
        versions = self.store.setdefault(dataset_id, [])
        versions.append({"root": root_hex, "label": label, "licence_uri": licence_uri, "contributor": "0xFAKE", "timestamp": int(time.time())})
        self.tx += 1
        return {"tx_hash": f"0xfake{self.tx:04d}", "index": len(versions) - 1, "gas_used": 100000, "latency_ms": 1.0}

    def get_version(self, dataset_id, index):
        return self.store[dataset_id][index]
