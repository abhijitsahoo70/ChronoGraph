import React, { useEffect, useState } from 'react';
import { Database, PlusCircle, RotateCcw, Search } from 'lucide-react';
import { chronographClient } from '../../api/chronographClient';

export default function EvidenceVaultView({ onDataMutated, onSelectCitation }) {
  const [records, setRecords] = useState([]);
  const [originFilter, setOriginFilter] = useState('ALL');
  const [kindFilter, setKindFilter] = useState('ALL');
  const [search, setSearch] = useState('');

  // Live Custom Ingestion Form State
  const [showIngestForm, setShowIngestForm] = useState(false);
  const [recordId, setRecordId] = useState(`LIVE-${Date.now().toString().slice(-4)}`);
  const [sourceKind, setSourceKind] = useState('slack');
  const [author, setAuthor] = useState('Abhijit Sahoo');
  const [timestamp, setTimestamp] = useState(new Date().toISOString().slice(0, 19) + 'Z');
  const [location, setLocation] = useState('#architecture');
  const [content, setContent] = useState('');
  const [statusMsg, setStatusMsg] = useState('');

  async function fetchSources() {
    try {
      const originParam = originFilter === 'ALL' ? '' : originFilter;
      const res = await chronographClient.getSources(originParam);
      setRecords(res.records || []);
    } catch {
      setRecords([]);
    }
  }

  useEffect(() => {
    fetchSources();
  }, [originFilter]);

  async function handleIngestSubmit(e) {
    e.preventDefault();
    if (!content.trim()) return;
    setStatusMsg('Ingesting live record into TemporalGraphStore...');
    try {
      const res = await chronographClient.ingestCustomRecords([
        {
          id: recordId.trim(),
          source_kind: sourceKind,
          author: author.trim(),
          timestamp: timestamp.trim(),
          location: location.trim(),
          content: content.trim(),
        },
      ]);
      setStatusMsg(
        `Ingested ${res.live_records_added} live record (${res.triples_extracted} total triples indexed).`
      );
      setContent('');
      setRecordId(`LIVE-${Date.now().toString().slice(-4)}`);
      await fetchSources();
      if (onDataMutated) await onDataMutated();
    } catch (err) {
      setStatusMsg(`Error: ${err.message}`);
    }
  }

  async function handleResetToDemo() {
    await chronographClient.reingestDemo();
    setStatusMsg('Restored baseline demo dataset (18 records).');
    await fetchSources();
    if (onDataMutated) await onDataMutated();
  }

  const visibleRecords = records.filter((r) => {
    if (kindFilter !== 'ALL' && r.source_kind !== kindFilter) return false;
    if (!search.trim()) return true;
    const hay = `${r.id} ${r.author} ${r.location} ${r.content}`.toLowerCase();
    return hay.includes(search.toLowerCase());
  });

  return (
    <div className="space-y-6 animate-fade-in">
      <section className="enterprise-panel p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Database className="w-4 h-4 text-cyan-400" />
              <span>Evidence Intelligence Vault &amp; Live Record Ingestion</span>
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Search primary Slack, GitHub PR, and Jira evidence. Demo fixtures are strictly tagged separately from live ingested events.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setShowIngestForm((p) => !p)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white transition"
            >
              <PlusCircle className="w-3.5 h-3.5" />
              <span>{showIngestForm ? 'Hide Ingest Form' : 'Ingest Live Evidence'}</span>
            </button>
            <button
              type="button"
              onClick={handleResetToDemo}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-700 text-xs text-slate-300 hover:text-white transition"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Reset to Demo</span>
            </button>
          </div>
        </div>

        {showIngestForm && (
          <form onSubmit={handleIngestSubmit} className="p-4 rounded-xl bg-[#060b19] border border-emerald-500/30 space-y-3">
            <div className="text-xs font-bold text-emerald-300">Submit Real Event Record (Tagged data_origin: live_ingested)</div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 text-xs">
              <input
                value={recordId}
                onChange={(e) => setRecordId(e.target.value)}
                placeholder="Record ID"
                className="rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-slate-100 font-mono"
              />
              <select
                value={sourceKind}
                onChange={(e) => setSourceKind(e.target.value)}
                className="rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-slate-100"
              >
                <option value="slack">Slack Message</option>
                <option value="github_pr">GitHub PR</option>
                <option value="jira">Jira Ticket</option>
              </select>
              <input
                value={author}
                onChange={(e) => setAuthor(e.target.value)}
                placeholder="Author"
                className="rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-slate-100"
              />
              <input
                value={timestamp}
                onChange={(e) => setTimestamp(e.target.value)}
                placeholder="ISO Timestamp"
                className="rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-slate-100 font-mono"
              />
            </div>
            <input
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="Channel / Repo / Priority"
              className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-slate-100"
            />
            <textarea
              rows={2}
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="Engineering statement mentioning Redis, PostgreSQL, GCP GKE, Terraform, Cloud KMS, etc..."
              className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-slate-100"
            />
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white"
            >
              Extract Triples &amp; Index Live Record
            </button>
          </form>
        )}

        {statusMsg && <p className="text-xs font-mono text-emerald-300">{statusMsg}</p>}

        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search citations by ID, engineer, or quote..."
              className="w-full pl-9 pr-3 py-2 rounded-xl bg-[#060b19] border border-slate-700 text-xs text-slate-100"
            />
          </div>
          <select
            value={originFilter}
            onChange={(e) => setOriginFilter(e.target.value)}
            className="rounded-xl bg-[#060b19] border border-slate-700 px-3 py-2 text-xs text-slate-200"
          >
            <option value="ALL">All Origins</option>
            <option value="demo">Demo Dataset Only</option>
            <option value="live_ingested">Live Ingested Only</option>
          </select>
          <select
            value={kindFilter}
            onChange={(e) => setKindFilter(e.target.value)}
            className="rounded-xl bg-[#060b19] border border-slate-700 px-3 py-2 text-xs text-slate-200"
          >
            <option value="ALL">All Channels</option>
            <option value="slack">Slack</option>
            <option value="github_pr">GitHub PR</option>
            <option value="jira">Jira</option>
          </select>
        </div>
      </section>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {visibleRecords.map((rec) => (
          <button
            key={rec.id}
            type="button"
            onClick={() => onSelectCitation && onSelectCitation({ ...rec, source_id: rec.id })}
            className="enterprise-panel p-4 text-left hover:border-cyan-500/40 transition space-y-2"
          >
            <div className="flex items-center justify-between gap-2 text-[11px] font-mono">
              <div className="flex items-center gap-2">
                <span className="text-cyan-300 font-bold">{rec.id}</span>
                <span className="px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-300 uppercase">
                  {rec.source_kind}
                </span>
              </div>
              <span
                className={`px-2 py-0.5 rounded border text-[10px] ${
                  rec.data_origin === 'live_ingested'
                    ? 'bg-emerald-500/15 border-emerald-500/30 text-emerald-300'
                    : 'bg-amber-500/10 border-amber-500/30 text-amber-300'
                }`}
              >
                {rec.data_origin === 'live_ingested' ? 'LIVE DATA' : 'DEMO DATA'}
              </span>
            </div>
            <div className="flex items-center justify-between text-xs text-slate-300">
              <span className="font-semibold">{rec.author}</span>
              <span className="font-mono text-[11px] text-slate-500">
                {rec.timestamp.slice(0, 10)} • {rec.location}
              </span>
            </div>
            <p className="text-xs text-slate-300 leading-relaxed">&ldquo;{rec.content}&rdquo;</p>
          </button>
        ))}
      </div>
    </div>
  );
}
