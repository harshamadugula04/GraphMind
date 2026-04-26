// src/pages/HealthPage.jsx
import React, { useState, useEffect } from 'react';
import { Panel } from '../components/Sidebar';
import { healthAPI } from '../api/client';

function MetricBar({ label, val, max, inverted }) {
  const pct = Math.min(100, Math.round((val / Math.max(max, 1)) * 100));
  const color = inverted
    ? (pct < 10 ? '#68d391' : pct < 30 ? '#f6ad55' : '#fc8181')
    : (pct > 60 ? '#68d391' : pct > 30 ? '#f6ad55' : '#fc8181');
  return (
    <div style={{ marginBottom:12 }}>
      <div style={{ display:'flex', justifyContent:'space-between', fontSize:12, color:'var(--text2)', marginBottom:4 }}>
        <span>{label}</span><span style={{ color:'var(--text)' }}>{val}</span>
      </div>
      <div style={{ height:4, background:'rgba(255,255,255,0.08)', borderRadius:2, overflow:'hidden' }}>
        <div style={{ height:'100%', width:`${pct}%`, background:color, borderRadius:2, transition:'width 1s ease' }} />
      </div>
    </div>
  );
}

export default function HealthPage({ toast }) {
  const [health,  setHealth]  = useState(null);
  const [loading, setLoading] = useState(false);

  async function load() {
    setLoading(true);
    try {
      const { data } = await healthAPI.get();
      setHealth(data);
    } catch (e) { toast('Health check failed', 'error'); }
    finally { setLoading(false); }
  }

  async function maintain() {
    toast('Running maintenance...', 'info');
    try {
      const { data } = await healthAPI.maintain();
      toast(`Done — pruned: ${data.orphans_pruned}, merged: ${data.duplicates_merged}`, 'success');
      load();
    } catch (e) { toast('Maintenance failed', 'error'); }
  }

  useEffect(() => { load(); }, []);

  const score = health ? Math.round(health.health_score * 100) : 0;
  const circ  = 2 * Math.PI * 34;

  return (
    <Panel>
      <div className="panel-title">Graph Health</div>

      {/* Score ring */}
      <div style={{ width:80, height:80, margin:'8px auto 16px', position:'relative', display:'flex', alignItems:'center', justifyContent:'center' }}>
        <svg viewBox="0 0 80 80" style={{ position:'absolute', inset:0, transform:'rotate(-90deg)' }}>
          <circle cx="40" cy="40" r="34" fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="4"/>
          <circle cx="40" cy="40" r="34" fill="none"
            stroke={score > 70 ? '#68d391' : score > 40 ? '#f6ad55' : '#fc8181'}
            strokeWidth="4" strokeLinecap="round"
            strokeDasharray={circ}
            strokeDashoffset={circ * (1 - score / 100)}
            style={{ transition:'stroke-dashoffset 1s ease' }}
          />
        </svg>
        <span style={{ fontFamily:'var(--mono)', fontSize:18, fontWeight:700, color:'var(--accent3)' }}>
          {score}%
        </span>
      </div>

      {health && <>
        <MetricBar label="Active Claims"   val={health.active_claims}   max={health.total_claims} />
        <MetricBar label="Avg Confidence"  val={Math.round(health.avg_confidence*100)+'%'} max={100} />
        <MetricBar label="Topics"          val={health.total_topics}    max={50} />
        <MetricBar label="Entities"        val={health.total_entities}  max={100} />
        <MetricBar label="Relationships"   val={health.total_relationships} max={200} />
        <MetricBar label="Orphan Claims"   val={health.orphan_claims}   max={health.total_claims} inverted />
      </>}

      <div style={{ display:'flex', gap:8, marginTop:8 }}>
        <button className="btn btn-secondary btn-full" onClick={load} disabled={loading}>
          {loading ? '...' : '↻ Refresh'}
        </button>
        <button className="btn btn-danger btn-full" onClick={maintain}>🌿 Maintain</button>
      </div>
    </Panel>
  );
}
