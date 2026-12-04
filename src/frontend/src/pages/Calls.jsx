import React, { useEffect, useState } from "react";
import api from "../services/api";

export default function Calls() {
  const [calls, setCalls] = useState([]);
  const [selected, setSelected] = useState(null);
  const [form, setForm] = useState({ call_id: "", agent_id: "", transcript: "", duration_seconds: "" });
  const [message, setMessage] = useState("");

  async function load() { setCalls((await api.get("/calls")).data); }
  useEffect(() => { load(); }, []);

  async function submit(e) {
    e.preventDefault();
    try {
      const payload = { ...form, duration_seconds: form.duration_seconds ? Number(form.duration_seconds) : null };
      await api.post("/calls", payload);
      setMessage("Call submitted and analysed.");
      setForm({ call_id: "", agent_id: "", transcript: "", duration_seconds: "" });
      await load();
    } catch (e) { setMessage(e.response?.data?.detail || "Submission failed"); }
  }

  async function open(callId) { setSelected((await api.get(`/calls/${callId}`)).data); }

  async function review(id, status) {
    await api.post(`/violations/${id}/reviews`, { status, comments: "Reviewed by dashboard administrator", reviewer: "administrator" });
    await open(selected.call_id);
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[360px_1fr]">
      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <h2 className="mb-4 font-semibold">Submit transcript</h2>
        <form onSubmit={submit} className="space-y-3">
          <input className="input" placeholder="Unique call ID" value={form.call_id} onChange={e => setForm({...form, call_id:e.target.value})} required />
          <input className="input" placeholder="Agent ID" value={form.agent_id} onChange={e => setForm({...form, agent_id:e.target.value})} required />
          <input className="input" type="number" placeholder="Duration seconds" value={form.duration_seconds} onChange={e => setForm({...form, duration_seconds:e.target.value})} />
          <textarea className="input h-40" placeholder="Paste conversation transcript" value={form.transcript} onChange={e => setForm({...form, transcript:e.target.value})} required />
          <button className="w-full rounded-lg bg-cyan-500 py-2 font-semibold text-slate-950">Analyse call</button>
          {message && <p className="text-sm text-cyan-300">{message}</p>}
        </form>
      </section>
      <section className="space-y-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="mb-3 font-semibold">Call records</h2>
          <div className="max-h-64 overflow-y-auto">{calls.map(c => <button key={c.call_id} onClick={() => open(c.call_id)} className="flex w-full items-center justify-between border-t border-slate-800 py-3 text-left"><span className="font-mono text-sm">{c.call_id}</span><span className={c.is_flagged ? "text-red-400" : "text-green-400"}>{c.status}</span></button>)}</div>
        </div>
        {selected && <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="text-lg font-semibold">{selected.call_id}</h2><p className="mb-4 text-sm text-slate-400">Agent: {selected.agent_id} · Status: {selected.status}</p>
          {selected.analysis_error && <p className="mb-3 rounded bg-amber-950 p-3 text-amber-300">{selected.analysis_error}</p>}
          <pre className="mb-5 whitespace-pre-wrap rounded bg-slate-950 p-4 text-sm text-slate-300">{selected.transcript}</pre>
          {selected.violations.map(v => <div key={v.id} className="mb-3 rounded-lg border border-slate-700 p-4"><div className="flex justify-between"><b>{v.category}</b><span className="text-red-300">{v.severity}</span></div><p className="mt-2 text-sm text-slate-300">{v.explanation}</p><blockquote className="mt-2 border-l-2 border-cyan-500 pl-3 text-sm italic text-slate-400">"{v.excerpt}"</blockquote><p className="mt-2 text-xs text-slate-500">{v.detection_method} · confidence {Math.round(v.confidence * 100)}%</p><div className="mt-3 flex gap-2"><button onClick={() => review(v.id, "confirmed")} className="rounded bg-green-700 px-3 py-1 text-xs">Confirmed</button><button onClick={() => review(v.id, "false_positive")} className="rounded bg-slate-700 px-3 py-1 text-xs">False positive</button><button onClick={() => review(v.id, "needs_review")} className="rounded bg-amber-700 px-3 py-1 text-xs">Needs review</button></div></div>)}
          {selected.violations.length === 0 && <p className="text-green-400">No violations detected.</p>}
        </div>}
      </section>
    </div>
  );
}
