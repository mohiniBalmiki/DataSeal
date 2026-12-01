import { useEffect, useState } from "react";
import { getHistory, listDatasets, registerVersion, verifyDataset } from "./api.js";

const short = (h) => (h ? `${h.slice(0, 10)}…${h.slice(-6)}` : "");

function Result({ error, children }) {
  if (error) return <div className="banner bad">{error}</div>;
  return children || null;
}

function Register({ onDone }) {
  const [id, setId] = useState("");
  const [label, setLabel] = useState("");
  const [licence, setLicence] = useState("");
  const [algorithm, setAlgorithm] = useState("sha256");
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [res, setRes] = useState(null);
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    setBusy(true); setError(""); setRes(null);
    try {
      setRes(await registerVersion(id, files, { label, licence_uri: licence, algorithm }));
      onDone();
    } catch (err) { setError(err.message); }
    setBusy(false);
  }

  return (
    <form onSubmit={submit} className="panel">
      <h2>Register a dataset version</h2>
      <p className="hint">Files are hashed into a Merkle root. Only the 32-byte root, label and licence link go on-chain — the data never leaves your machine.</p>
      <label>Dataset ID<input required value={id} onChange={(e) => setId(e.target.value)} placeholder="pets-images" /></label>
      <label>Version label<input value={label} onChange={(e) => setLabel(e.target.value)} placeholder="v1 – cleaned" /></label>
      <label>Licence URL<input value={licence} onChange={(e) => setLicence(e.target.value)} placeholder="https://creativecommons.org/licenses/by/4.0/" /></label>
      <label>Hash algorithm
        <select value={algorithm} onChange={(e) => setAlgorithm(e.target.value)}>
          <option value="sha256">SHA-256</option><option value="sha3_256">SHA3-256</option>
        </select>
      </label>
      <label>Files<input required type="file" multiple onChange={(e) => setFiles(e.target.files)} /></label>
      <button disabled={busy}>{busy ? "Registering…" : "Register on-chain"}</button>
      <Result error={error}>
        {res && (
          <div className="banner good">
            <strong>Version {res.version} registered.</strong>
            <div>Merkle root: <code>{short(res.root)}</code></div>
            <div>Tx: <code>{short(res.tx_hash)}</code></div>
            <div className="metrics">
              <span>Hash time {res.metrics.hash_ms} ms</span><span>Tx latency {res.metrics.tx_latency_ms} ms</span>
              <span>Gas {res.metrics.gas_used}</span><span>{res.metrics.bytes_hashed} B hashed → {res.metrics.bytes_on_chain} B on-chain</span>
            </div>
          </div>
        )}
      </Result>
    </form>
  );
}

function Verify() {
  const [id, setId] = useState("");
  const [version, setVersion] = useState("");
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [res, setRes] = useState(null);
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    setBusy(true); setError(""); setRes(null);
    try { setRes(await verifyDataset(id, files, version)); } catch (err) { setError(err.message); }
    setBusy(false);
  }
  const list = (title, items) => items.length > 0 && <li><strong>{title}:</strong> {items.join(", ")}</li>;

  return (
    <form onSubmit={submit} className="panel">
      <h2>Verify a dataset</h2>
      <p className="hint">Upload your current copy. DataSeal recomputes the root and compares it with the one stored on the blockchain.</p>
      <label>Dataset ID<input required value={id} onChange={(e) => setId(e.target.value)} /></label>
      <label>Version (blank = latest)<input type="number" min="0" value={version} onChange={(e) => setVersion(e.target.value)} /></label>
      <label>Files<input required type="file" multiple onChange={(e) => setFiles(e.target.files)} /></label>
      <button disabled={busy}>{busy ? "Checking…" : "Verify integrity"}</button>
      <Result error={error}>
        {res && (
          <div className={`banner ${res.intact ? "good" : "bad"}`}>
            <strong>{res.intact ? `✔ Dataset matches version ${res.version}` : `✘ Dataset does NOT match version ${res.version}`}</strong>
            {!res.intact && (
              <ul>
                {list("Modified", res.changes.modified)}{list("Missing", res.changes.missing)}{list("Added", res.changes.added)}
                {!res.manifest_trustworthy && <li>The stored file list no longer matches the chain either — it may have been altered too.</li>}
              </ul>
            )}
            <div>Computed: <code>{short(res.computed_root)}</code></div>
            <div>On-chain: <code>{short(res.on_chain_root)}</code></div>
          </div>
        )}
      </Result>
    </form>
  );
}

function History({ refreshKey }) {
  const [datasets, setDatasets] = useState([]);
  const [id, setId] = useState("");
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => { listDatasets().then(setDatasets).catch(() => {}); }, [refreshKey]);
  async function load(target) {
    setError(""); setRows(null); setId(target);
    try { setRows(await getHistory(target)); } catch (err) { setError(err.message); }
  }

  return (
    <div className="panel">
      <h2>Version history</h2>
      <div className="chips">
        {datasets.map((d) => <button key={d.dataset_id} className="chip" onClick={() => load(d.dataset_id)}>{d.dataset_id} ({d.versions})</button>)}
        {datasets.length === 0 && <span className="hint">No datasets registered yet.</span>}
      </div>
      <Result error={error}>
        {rows && (
          <table>
            <thead><tr><th>#</th><th>Label</th><th>Files</th><th>Root</th><th>Licence</th><th>Contributor</th><th>Time</th><th>Chain check</th></tr></thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.version}>
                  <td>{r.version}</td><td>{r.label || "—"}</td><td>{r.files}</td><td><code>{short(r.on_chain_root)}</code></td>
                  <td>{r.licence_uri ? <a href={r.licence_uri} target="_blank" rel="noreferrer">link</a> : "—"}</td>
                  <td><code>{short(r.contributor)}</code></td><td>{new Date(r.timestamp * 1000).toLocaleString()}</td>
                  <td>{r.records_match ? "✔" : "✘ mismatch"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Result>
    </div>
  );
}

export default function App() {
  const [tab, setTab] = useState("register");
  const [refreshKey, setRefreshKey] = useState(0);
  return (
    <div className="app">
      <header>
        <h1>DataSeal</h1>
        <p>Tamper-evident versioning for AI training datasets</p>
      </header>
      <nav>
        {[["register", "Register"], ["verify", "Verify"], ["history", "History"]].map(([k, t]) => (
          <button key={k} className={tab === k ? "active" : ""} onClick={() => setTab(k)}>{t}</button>
        ))}
      </nav>
      {tab === "register" && <Register onDone={() => setRefreshKey((n) => n + 1)} />}
      {tab === "verify" && <Verify />}
      {tab === "history" && <History refreshKey={refreshKey} />}
    </div>
  );
}
