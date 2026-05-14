import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { api, clearAuth, getUser, setAuth } from './api/client';
import './style.css';

function Login({ onLogin }) {
  const [email, setEmail] = useState('admin@techkraft.com');
  const [password, setPassword] = useState('Password123!');
  const [error, setError] = useState('');
  async function submit(e) {
    e.preventDefault(); setError('');
    try { const data = await api('/auth/login', { method:'POST', body: JSON.stringify({ email, password }) }); setAuth(data.access_token, data.user); onLogin(data.user); }
    catch (err) { setError(err.message); }
  }
  return <main className="login"><form className="card" onSubmit={submit}><h1>TechKraft Reviews</h1><p>Demo users: admin@techkraft.com / reviewer@techkraft.com<br/>Password: Password123!</p><label>Email<input value={email} onChange={e=>setEmail(e.target.value)} /></label><label>Password<input type="password" value={password} onChange={e=>setPassword(e.target.value)} /></label>{error && <div className="error">{error}</div>}<button>Login</button></form></main>;
}

function CandidateList({ onSelect }) {
  const [filters, setFilters] = useState({ status:'', role_applied:'', skill:'', keyword:'', offset:0, limit:5 });
  const [data, setData] = useState({ total:0, items:[] });
  const [error, setError] = useState('');
  async function load(next = filters) {
    setError('');
    const params = new URLSearchParams(Object.entries(next).filter(([,v]) => v !== '' && v !== null));
    try { setData(await api(`/candidates?${params}`)); setFilters(next); } catch(e) { setError(e.message); }
  }
  useEffect(()=>{ load(); }, []);
  const update = (key, value) => setFilters(f => ({...f, [key]: value, offset:0}));
  return <section className="card"><h2>Candidates</h2><div className="filters"><input placeholder="keyword" value={filters.keyword} onChange={e=>update('keyword', e.target.value)} /><select value={filters.status} onChange={e=>update('status', e.target.value)}><option value="">All status</option><option>new</option><option>reviewed</option><option>hired</option><option>rejected</option></select><input placeholder="role" value={filters.role_applied} onChange={e=>update('role_applied', e.target.value)} /><input placeholder="skill" value={filters.skill} onChange={e=>update('skill', e.target.value)} /><button onClick={()=>load()}>Search</button></div>{error && <div className="error">{error}</div>}<table><thead><tr><th>Name</th><th>Role</th><th>Status</th><th>Skills</th></tr></thead><tbody>{data.items.map(c => <tr key={c.id} onClick={()=>onSelect(c.id)}><td>{c.name}<br/><small>{c.email}</small></td><td>{c.role_applied}</td><td><span className="pill">{c.status}</span></td><td>{c.skills.join(', ')}</td></tr>)}</tbody></table><div className="pager"><button disabled={filters.offset===0} onClick={()=>load({...filters, offset: Math.max(0, filters.offset-filters.limit)})}>Prev</button><span>{filters.offset + 1}-{Math.min(filters.offset+filters.limit, data.total)} of {data.total}</span><button disabled={filters.offset+filters.limit>=data.total} onClick={()=>load({...filters, offset: filters.offset+filters.limit})}>Next</button></div></section>;
}

function Detail({ id, user }) {
  const [candidate, setCandidate] = useState(null);
  const [score, setScore] = useState({ category:'Technical', score:3, note:'' });
  const [summaryState, setSummaryState] = useState({ loading:false, error:'' });
  const [notes, setNotes] = useState('');
  async function load() { const data = await api(`/candidates/${id}`); setCandidate(data); setNotes(data.internal_notes || ''); }
  useEffect(()=>{ if(id) load(); }, [id]);
  if (!candidate) return <section className="card"><p>Select a candidate.</p></section>;
  async function submitScore(e) { e.preventDefault(); await api(`/candidates/${id}/scores`, { method:'POST', body: JSON.stringify(score) }); setScore({...score, note:''}); await load(); }
  async function generateSummary() { setSummaryState({loading:true,error:''}); try { const data = await api(`/candidates/${id}/summary`, { method:'POST' }); setCandidate(c => ({...c, ai_summary:data.summary})); } catch(e) { setSummaryState({loading:false,error:e.message}); return; } setSummaryState({loading:false,error:''}); }
  async function saveNotes() { const data = await api(`/candidates/${id}`, { method:'PATCH', body: JSON.stringify({ internal_notes: notes }) }); setCandidate(data); }
  return <section className="card"><h2>{candidate.name}</h2><p><b>{candidate.role_applied}</b> · {candidate.email}</p><p>Skills: {candidate.skills.join(', ')}</p><h3>Scores</h3>{candidate.scores.length===0 ? <p>No visible scores yet.</p> : candidate.scores.map(s => <div className="score" key={s.id}><b>{s.category}</b>: {s.score}/5 <small>by {s.reviewer_email || s.reviewer_id}</small><p>{s.note}</p></div>)}<form className="scoreForm" onSubmit={submitScore}><h3>Add score</h3><input value={score.category} onChange={e=>setScore({...score, category:e.target.value})} /><select value={score.score} onChange={e=>setScore({...score, score:Number(e.target.value)})}>{[1,2,3,4,5].map(n=><option key={n}>{n}</option>)}</select><textarea placeholder="Optional note" value={score.note} onChange={e=>setScore({...score, note:e.target.value})}/><button>Submit score</button></form><h3>AI Summary</h3><button onClick={generateSummary} disabled={summaryState.loading}>{summaryState.loading ? 'Generating summary...' : 'Generate mock AI summary'}</button>{summaryState.error && <div className="error">{summaryState.error}</div>}<p className="summary">{summaryState.loading ? 'Mock LLM call in progress. This intentionally waits 2 seconds.' : candidate.ai_summary || 'No summary generated yet.'}</p>{user?.role==='admin' && <div className="admin"><h3>Admin internal notes</h3><textarea value={notes} onChange={e=>setNotes(e.target.value)} /><button onClick={saveNotes}>Save notes</button></div>}</section>;
}

function App() {
  const [user, setUser] = useState(getUser());
  const [selected, setSelected] = useState(null);
  if (!user) return <Login onLogin={setUser} />;
  return <main><header><h1>Candidate Review Dashboard</h1><div>{user.email} ({user.role}) <button onClick={()=>{clearAuth(); setUser(null);}}>Logout</button></div></header><div className="grid"><CandidateList onSelect={setSelected}/><Detail id={selected} user={user}/></div></main>;
}

createRoot(document.getElementById('root')).render(<App/>);
