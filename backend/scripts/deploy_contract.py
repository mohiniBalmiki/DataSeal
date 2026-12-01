"""Deploy DatasetRegistry to the node at CHAIN_URL and write contracts/build/address.json."""
import json
import os
import sys
import time
from pathlib import Path

from web3 import Web3

build = Path(os.getenv("BUILD_DIR", Path(__file__).resolve().parents[2] / "contracts" / "build"))
url = os.getenv("CHAIN_URL", "http://127.0.0.1:8545")
w3 = Web3(Web3.HTTPProvider(url))
for _ in range(30):  # wait for the node (useful in docker-compose)
    if w3.is_connected():
        break
    time.sleep(1)
else:
    sys.exit(f"cannot reach {url}")

art = json.loads((build / "DatasetRegistry.json").read_text())
contract = w3.eth.contract(abi=art["abi"], bytecode=art["bytecode"])
receipt = w3.eth.wait_for_transaction_receipt(contract.constructor().transact({"from": w3.eth.accounts[0]}))
(build / "address.json").write_text(json.dumps({"address": receipt.contractAddress}))
print("DatasetRegistry deployed at", receipt.contractAddress)
