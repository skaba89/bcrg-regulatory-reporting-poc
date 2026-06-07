import { useEffect, useState } from "react";
import "./App.css";
const API_URL = "http://localhost:8002";

type Bank = { id: number; code: string; name: string };
type ReportingType = { id: number; code: string; label: string };
type Submission = { id:number; bank_code:string; bank_name:string; reporting_type:string; period:string; file_name:string; status:string; score_quality:number };

export default function App() {
  const [banks, setBanks] = useState<Bank[]>([]);
  const [types, setTypes] = useState<ReportingType[]>([]);
  const [submissions, setSubmissions] = useState<Submission[]>([]);
  const [dashboard, setDashboard] = useState<any>({});
  const [bankId, setBankId] = useState("");
  const [typeId, setTypeId] = useState("");
  const [period, setPeriod] = useState("2026-03-31");
  const [file, setFile] = useState<File | null>(null);

  const loadData = async () => {
    const [b, t, s, d] = await Promise.all([
      fetch(`${API_URL}/api/banks`).then((r) => r.json()),
      fetch(`${API_URL}/api/reporting-types`).then((r) => r.json()),
      fetch(`${API_URL}/api/submissions`).then((r) => r.json()),
      fetch(`${API_URL}/api/dashboard`).then((r) => r.json()),
    ]);
    setBanks(b); setTypes(t); setSubmissions(s); setDashboard(d);
  };
  useEffect(() => { loadData(); }, []);

  const upload = async () => {
    if (!bankId || !typeId || !file) return alert("Veuillez sélectionner la banque, le type de reporting et le fichier.");
    const form = new FormData();
    form.append("bank_id", bankId); form.append("reporting_type_id", typeId); form.append("period", period); form.append("file", file);
    const res = await fetch(`${API_URL}/api/submissions/upload`, { method: "POST", body: form });
    const data = await res.json();
    alert(`Fichier contrôlé. Score qualité : ${data.score_quality}%`);
    await loadData();
  };

  const validate = async (id: number) => { await fetch(`${API_URL}/api/submissions/${id}/validate`, { method: "POST" }); await loadData(); };
  const reject = async (id: number) => { await fetch(`${API_URL}/api/submissions/${id}/reject`, { method: "POST" }); await loadData(); };

  return (
    <div className="app">
      <header><div><h1>BCRG Regulatory Reporting Hub</h1><p>Portail national de dépôt, contrôle et validation.</p></div><span>POC DSI Banque Centrale</span></header>
      <section className="cards">
        <div className="card"><small>Déclarations reçues</small><strong>{dashboard.total_submissions ?? 0}</strong></div>
        <div className="card"><small>Validées</small><strong>{dashboard.validated ?? 0}</strong></div>
        <div className="card"><small>Rejetées</small><strong>{dashboard.rejected ?? 0}</strong></div>
        <div className="card"><small>Erreurs</small><strong>{dashboard.errors ?? 0}</strong></div>
        <div className="card"><small>Score moyen</small><strong>{dashboard.avg_quality_score ?? 0}%</strong></div>
      </section>
      <main>
        <section className="panel">
          <h2>Nouvelle déclaration</h2>
          <label>Banque</label><select value={bankId} onChange={(e)=>setBankId(e.target.value)}><option value="">Sélectionner</option>{banks.map(b=><option key={b.id} value={b.id}>{b.code} — {b.name}</option>)}</select>
          <label>Type</label><select value={typeId} onChange={(e)=>setTypeId(e.target.value)}><option value="">Sélectionner</option>{types.map(t=><option key={t.id} value={t.id}>{t.label}</option>)}</select>
          <label>Période</label><input type="date" value={period} onChange={(e)=>setPeriod(e.target.value)} />
          <label>Fichier CSV / Excel</label><input type="file" onChange={(e)=>setFile(e.target.files?.[0] ?? null)} />
          <button onClick={upload}>Déposer et contrôler</button>
        </section>
        <section className="panel large">
          <h2>Déclarations reçues</h2>
          <table><thead><tr><th>Banque</th><th>Reporting</th><th>Période</th><th>Fichier</th><th>Score</th><th>Statut</th><th>Actions</th></tr></thead>
          <tbody>{submissions.map(s=><tr key={s.id}><td>{s.bank_code}</td><td>{s.reporting_type}</td><td>{s.period}</td><td>{s.file_name}</td><td>{s.score_quality}%</td><td><span className={`status ${s.status.toLowerCase()}`}>{s.status}</span></td><td><button className="small" onClick={()=>validate(s.id)}>Valider</button><button className="small danger" onClick={()=>reject(s.id)}>Rejeter</button></td></tr>)}</tbody></table>
        </section>
      </main>
    </div>
  );
}
