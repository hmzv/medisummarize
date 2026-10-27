import { type FormEvent, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ApiError, createRecord, importDemoZip, listRecords, type RecordResponse } from "../api/client";
import { PrototypeShell } from "../components/PrototypeShell";
import { Icon } from "../components/Icon";

export function RecordsPage() {
  const navigate = useNavigate();
  const [records, setRecords] = useState<RecordResponse[]>([]);
  const [label, setLabel] = useState("");
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState("newest");
  const [creating, setCreating] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const zipInput = useRef<HTMLInputElement>(null);
  const [importing, setImporting] = useState(false);
  const [importError, setImportError] = useState<string | null>(null);
  const [imported, setImported] = useState<RecordResponse[]>([]);
  async function refresh() {
    setLoading(true); setError(null);
    try { setRecords(await listRecords()); }
    catch (err) { setError(err instanceof ApiError ? err.message : "Unable to load records. Check System status and try again."); }
    finally { setLoading(false); }
  }
  useEffect(() => { void refresh(); }, []);
  async function onSubmit(event: FormEvent) {
    event.preventDefault(); if (!label.trim()) return;
    setError(null); setPending(true);
    try { const record = await createRecord(label.trim()); navigate(`/records/${record.id}`); }
    catch (err) { setError(err instanceof ApiError ? err.message : "Unable to create record. Try again."); }
    finally { setPending(false); }
  }
  async function onImport(file: File) {
    setImportError(null);
    setImported([]);
    if (!/\.zip$/i.test(file.name) || file.size > 2 * 1024 * 1024) {
      setImportError("Choose a MediSummarize demo ZIP of 2 MB or less.");
      return;
    }
    setImporting(true);
    try {
      const restored = await importDemoZip(file);
      setImported(restored);
      setRecords(current => [...restored, ...current.filter(record => !restored.some(item => item.id === record.id))]);
    } catch (err) {
      setImportError(err instanceof ApiError ? err.message : "Unable to import the demo ZIP. Choose it again to retry.");
    } finally {
      setImporting(false);
    }
  }
  const visible = records.filter(r => r.display_label.toLowerCase().includes(query.toLowerCase())).sort((a, b) => sort === "name" ? a.display_label.localeCompare(b.display_label) : Date.parse(b.created_at) - Date.parse(a.created_at));
  return <PrototypeShell><main className="workspace">
    <div className="page-heading"><div><h1>Record workspace</h1></div><div className="record-primary-actions">
      <input type="file" accept=".zip,application/zip" aria-label="MediSummarize demo ZIP" hidden ref={zipInput} onChange={event => {
        const file = event.currentTarget.files?.[0];
        event.currentTarget.value = "";
        if (file) void onImport(file);
      }} />
      <button type="button" className="button" disabled={importing || loading} onClick={() => zipInput.current?.click()}><Icon name="upload" />{importing ? "Importing…" : "Import demo ZIP"}</button>
      <button className="button primary" onClick={() => setCreating(!creating)} aria-expanded={creating}><Icon name="plus" />New record</button>
    </div></div>
    {creating && <form className="create-form" onSubmit={onSubmit}><label htmlFor="record-label">Record name<input id="record-label" autoFocus value={label} onChange={e => setLabel(e.target.value)} maxLength={120} required placeholder="e.g. January follow-up" /></label><button className="button primary" disabled={pending || !label.trim()}>{pending ? "Creating…" : "Create record"}</button><button type="button" className="button" disabled={pending} onClick={() => setCreating(false)}>Cancel</button></form>}
    {error && <div className="error-message" role="alert">{error} <button className="text-button" onClick={() => void refresh()}>Retry</button></div>}
    {importError && <p className="error-message" role="alert">{importError}</p>}
    {imported.length > 0 && <div className="success-message"><p role="status">{imported.length} demo {imported.length === 1 ? "record ready" : "records ready"}. Open a case to review its saved summary.</p>
      <ul>{imported.map(record => <li key={record.id}><Link className="text-link" to={`/records/${record.id}`}>{record.display_label} <Icon name="arrow" size={16} /></Link></li>)}</ul>
    </div>}
    <div className="workspace-intro"><div><h2>Your records</h2></div><span className="count-label">{loading ? "Loading…" : `${records.length} record${records.length === 1 ? "" : "s"}`}</span></div>
    <div className="list-toolbar"><label className="search-field"><Icon name="search" /><input aria-label="Search records" placeholder="Search by case label…" value={query} onChange={e => setQuery(e.target.value)} /></label><label className="sort-field">Sort by<select value={sort} onChange={e => setSort(e.target.value)}><option value="newest">Newest first</option><option value="name">Case label</option></select></label></div>
    <div className="record-list" aria-busy={loading}>
      <div className="list-head"><span>Case record</span><span>Created</span><span>Open</span></div>
      {loading ? <p className="empty-state" role="status">Loading your records…</p> : visible.length ? visible.map(r => <Link className="record-row" to={`/records/${r.id}`} key={r.id}><span className="record-name"><span className="file-symbol"><Icon name="records" size={23} /></span><span><strong>{r.display_label}</strong></span></span><time dateTime={r.created_at}>{new Date(r.created_at).toLocaleDateString("en-GB", {day:"numeric",month:"short",year:"numeric"})}</time><Icon name="arrow" /></Link>) : <div className="empty-state"><Icon name={query ? "search" : "records"} size={36} /><h3>{query ? "No matching records" : "No records yet"}</h3><p>{query ? "Try another label or clear your search." : "Create a record to add reports, prescriptions, and notes."}</p><button className="button" onClick={() => query ? setQuery("") : setCreating(true)}>{query ? "Clear search" : "Create your first record"}</button></div>}
    </div>
  </main></PrototypeShell>;
}
