"""Fingerprinting: per-file hashes -> Merkle root. Pure functions, no I/O."""
import hashlib

ALGORITHMS = ("sha256", "sha3_256")


def file_hash(data: bytes, algorithm: str = "sha256") -> str:
    if algorithm not in ALGORITHMS:
        raise ValueError(f"unsupported algorithm: {algorithm}")
    return hashlib.new(algorithm, data).hexdigest()


def _h(data: bytes, algorithm: str) -> bytes:
    return hashlib.new(algorithm, data).digest()


def _leaf(name: str, fhash: str, algorithm: str) -> bytes:
    # 0x00 prefix for leaves and 0x01 for inner nodes prevents second-preimage attacks.
    return _h(b"\x00" + name.encode() + b"\x00" + bytes.fromhex(fhash), algorithm)


def merkle_root(file_hashes: dict, algorithm: str = "sha256") -> str:
    """Root over {filename: file_hash}. Order of input does not matter (sorted by name)."""
    if not file_hashes:
        raise ValueError("a dataset version needs at least one file")
    level = [_leaf(n, h, algorithm) for n, h in sorted(file_hashes.items())]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [_h(b"\x01" + level[i] + level[i + 1], algorithm) for i in range(0, len(level), 2)]
    return level[0].hex()


def fingerprint(files: dict, algorithm: str = "sha256"):
    """files = {filename: bytes}. Returns (file_hashes, root_hex)."""
    hashes = {name: file_hash(data, algorithm) for name, data in files.items()}
    return hashes, merkle_root(hashes, algorithm)


def diff(registered: dict, current: dict) -> dict:
    """Compare two {filename: hash} manifests."""
    return {
        "modified": sorted(n for n in registered if n in current and registered[n] != current[n]),
        "missing": sorted(n for n in registered if n not in current),
        "added": sorted(n for n in current if n not in registered),
    }
