// src/pages/GraphPage.jsx
import React, { useState } from 'react';
import { Panel } from '../components/Sidebar';

export default function GraphPage({ onRefresh, onFilter }) {
  const [topic,  setTopic]  = useState('');
  const [status, setStatus] = useState('all');
  const [limit,  setLimit]  = useState(80);

  function applyFilter(overrideTopic, overrideStatus) {
    const t = overrideTopic  !== undefined ? overrideTopic  : topic;
    const s = overrideStatus !== undefined ? overrideStatus : status;
    onFilter?.({ topic: t, status: s, limit });
  }

  function handleTopicChange(val) {
    setTopic(val);
    // If cleared completely, immediately restore full graph
    if (val === '') {
      onFilter?.({ topic: '', status, limit });
    }
  }

  function handleStatusChange(val) {
    setStatus(val);
    applyFilter(topic, val);
  }

  return (
    <>
      <Panel>
        <div className="panel-title">Graph Controls</div>
        <div className="form-group">
          <label className="form-label">Filter by keyword</label>
          <input
            type="text"
            value={topic}
            onChange={e => handleTopicChange(e.target.value)}
            placeholder="e.g. alignment, rlhf..."
            onKeyDown={e => { if (e.key === 'Enter') applyFilter(); }}
          />
        </div>
        <div className="form-group">
          <label className="form-label">Claim status</label>
          <select value={status} onChange={e => handleStatusChange(e.target.value)}>
            <option value="all">All claims</option>
            <option value="active">Active only</option>
            <option value="disputed">Disputed only</option>
          </select>
        </div>
        <div className="form-group">
          <label className="form-label">Max nodes: {limit}</label>
          <input type="range" min={10} max={300} value={limit}
            onChange={e => setLimit(+e.target.value)}
            style={{ width:'100%', marginTop:4 }} />
        </div>
        <div style={{ display:'flex', gap:8, marginTop:8 }}>
          <button className="btn btn-secondary btn-full" onClick={() => applyFilter()}>Filter</button>
          <button className="btn btn-secondary btn-full" onClick={() => {
            setTopic('');
            setStatus('all');
            onFilter?.({ topic: '', status: 'all', limit });
          }}>✕ Clear</button>
        </div>
        <button className="btn btn-secondary btn-full" style={{ marginTop:6 }} onClick={() => onRefresh?.(limit)}>↻ Refresh</button>
      </Panel>

      <Panel>
        <div className="panel-title">Physics</div>
        <div className="form-group">
          <label className="form-label">Repulsion</label>
          <input type="range" min={20} max={200} defaultValue={100} style={{ width:'100%' }} />
        </div>
        <div className="form-group">
          <label className="form-label">Attraction</label>
          <input type="range" min={1} max={10} defaultValue={3} style={{ width:'100%' }} />
        </div>
      </Panel>

      <Panel>
        <div className="panel-title">Legend</div>
        {[
          { color:'#60a5fa', label:'Active claim',   desc:'Research finding'  },
          { color:'#f87171', label:'Disputed claim', desc:'Contradicted'       },
          { color:'#a78bfa', label:'Topic',          desc:'Research theme'     },
          { color:'#34d399', label:'Entity',         desc:'Named concept/tool' },
        ].map(n => (
          <div key={n.label} style={{ display:'flex', alignItems:'center', gap:8, marginBottom:6 }}>
            <div style={{ width:10, height:10, borderRadius:'50%', background:n.color, flexShrink:0 }} />
            <span style={{ color:'var(--text)', fontSize:12 }}>{n.label}</span>
            <span style={{ color:'var(--text3)', fontSize:11 }}>— {n.desc}</span>
          </div>
        ))}
        <div style={{ marginTop:10 }} className="panel-title">Edges</div>
        {[
          { color:'#34d399', label:'Supports'    },
          { color:'#f87171', label:'Contradicts' },
          { color:'#fbbf24', label:'Belongs to'  },
          { color:'#818cf8', label:'Mentions'    },
        ].map(e => (
          <div key={e.label} style={{ display:'flex', alignItems:'center', gap:8, marginBottom:5 }}>
            <div style={{ width:18, height:2, background:e.color, borderRadius:1, flexShrink:0 }} />
            <span style={{ color:'var(--text2)', fontSize:12 }}>{e.label}</span>
          </div>
        ))}
      </Panel>
    </>
  );
}
