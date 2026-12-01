import pytest

from app.merkle import diff, file_hash, fingerprint, merkle_root


def test_hash_known_vector():
    assert file_hash(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_root_is_deterministic_and_order_independent():
    a = {"a.csv": file_hash(b"1"), "b.csv": file_hash(b"2"), "c.csv": file_hash(b"3")}
    b = dict(reversed(list(a.items())))
    assert merkle_root(a) == merkle_root(b)


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 8, 9])
def test_any_file_count(n):
    files = {f"f{i}.txt": f"data{i}".encode() for i in range(n)}
    _, root = fingerprint(files)
    assert len(root) == 64


def test_changing_content_changes_root():
    _, r1 = fingerprint({"a": b"x", "b": b"y"})
    _, r2 = fingerprint({"a": b"x", "b": b"Y"})
    assert r1 != r2


def test_renaming_a_file_changes_root():
    _, r1 = fingerprint({"a.csv": b"x"})
    _, r2 = fingerprint({"b.csv": b"x"})
    assert r1 != r2


def test_sha3_gives_a_different_root():
    files = {"a": b"x", "b": b"y"}
    assert fingerprint(files, "sha256")[1] != fingerprint(files, "sha3_256")[1]


def test_empty_and_bad_algorithm_rejected():
    with pytest.raises(ValueError):
        merkle_root({})
    with pytest.raises(ValueError):
        file_hash(b"x", "md5")


def test_diff():
    old = {"a": "1", "b": "2", "c": "3"}
    new = {"a": "1", "b": "X", "d": "4"}
    assert diff(old, new) == {"modified": ["b"], "missing": ["c"], "added": ["d"]}
