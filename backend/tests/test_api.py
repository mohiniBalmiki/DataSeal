import pytest
from fastapi.testclient import TestClient

from app.chain import FakeChain
from app.main import create_app


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(chain=FakeChain(), database_url=f"sqlite:///{tmp_path}/test.db"))


def upload(files):
    return [("files", (name, content)) for name, content in files.items()]


V1 = {"train.csv": b"id,label\n1,cat\n2,dog\n", "meta.json": b'{"source":"lab"}'}


def register(client, files=V1, dataset="pets", **data):
    return client.post(f"/datasets/{dataset}/versions", files=upload(files), data={"label": "v1", "licence_uri": "https://example.org/cc-by", **data})


def test_register_returns_root_and_metrics(client):
    r = register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["version"] == 0 and len(body["root"]) == 64 and body["files"] == 2
    assert body["metrics"]["bytes_on_chain"] == 32 and body["metrics"]["hash_ms"] >= 0


def test_verify_untouched_dataset(client):
    register(client)
    r = client.post("/datasets/pets/verify", files=upload(V1))
    assert r.status_code == 200 and r.json()["intact"] is True and r.json()["manifest_trustworthy"] is True


def test_verify_detects_modified_missing_and_added(client):
    register(client)
    tampered = {"train.csv": b"id,label\n1,cat\n2,CAT\n", "extra.txt": b"new"}
    body = client.post("/datasets/pets/verify", files=upload(tampered)).json()
    assert body["intact"] is False
    assert body["changes"] == {"modified": ["train.csv"], "missing": ["meta.json"], "added": ["extra.txt"]}


def test_versions_are_tracked_and_verifiable_individually(client):
    register(client)
    v2 = {**V1, "train.csv": b"id,label\n1,cat\n2,dog\n3,bird\n"}
    assert register(client, v2).json()["version"] == 1
    assert client.post("/datasets/pets/verify", files=upload(V1), data={"version": 0}).json()["intact"] is True
    assert client.post("/datasets/pets/verify", files=upload(V1)).json()["intact"] is False  # latest is v2
    hist = client.get("/datasets/pets/versions").json()
    assert [h["version"] for h in hist] == [0, 1] and all(h["records_match"] for h in hist)


def test_licence_pointer_is_kept_on_chain(client):
    register(client)
    assert client.get("/datasets/pets/versions").json()[0]["licence_uri"] == "https://example.org/cc-by"


def test_tampered_offchain_manifest_is_flagged(client, tmp_path):
    chain = FakeChain()
    app = create_app(chain=chain, database_url=f"sqlite:///{tmp_path}/t2.db")
    c = TestClient(app)
    register(c)
    chain.store["pets"][0]["root"] = "00" * 31 + "01"  # simulate the DB and chain disagreeing
    body = c.post("/datasets/pets/verify", files=upload(V1)).json()
    assert body["intact"] is False and body["manifest_trustworthy"] is False


def test_validation_errors(client):
    assert register(client, dataset="bad id!").status_code == 400
    assert register(client, algorithm="md5").status_code == 400
    assert client.post("/datasets/nope/verify", files=upload(V1)).status_code == 404
    assert client.get("/datasets/nope/versions").status_code == 404


def test_list_datasets(client):
    register(client)
    register(client, dataset="other")
    assert {d["dataset_id"] for d in client.get("/datasets").json()} == {"pets", "other"}
