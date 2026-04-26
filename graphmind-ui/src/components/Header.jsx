// src/components/Header.jsx
import React from 'react';
import WorkspaceSwitcher from './WorkspaceSwitcher';

const tabs = [
  { id:'graph',    label:'🌐 Graph'    },
  { id:'ingest',   label:'📥 Ingest'   },
  { id:'ask',      label:'🔍 Ask'      },
  { id:'health',   label:'📊 Health'   },
  { id:'insights', label:'💡 Insights' },
];

export default function Header({ activeTab, onTab, stats, systemOk, toast, onDomainChange }) {
  return (
    <header style={{
      width:'100%', height:60,
      display:'flex', alignItems:'center', justifyContent:'space-between',
      padding:'0 20px',
      background:'rgba(8,12,24,0.97)',
      borderBottom:'1px solid rgba(99,179,237,0.12)',
      backdropFilter:'blur(20px)',
      gap:12,
    }}>
      {/* Logo */}
      <div style={{ display:'flex', alignItems:'center', gap:10, flexShrink:0 }}>
        <div style={{
          width:32, height:32, borderRadius:8,
          background:'linear-gradient(135deg,#3b82f6,#8b5cf6)',
          display:'flex', alignItems:'center', justifyContent:'center', fontSize:16,
        }}>🧠</div>
        <div>
          <div style={{ fontSize:16, fontWeight:700, letterSpacing:'-0.5px', color:'#f1f5f9' }}>GraphMind</div>
          <div style={{ fontSize:9, color:'#475569', textTransform:'uppercase', letterSpacing:'0.8px' }}>
            Self-Evolving Knowledge Graph
          </div>
        </div>
      </div>

      {/* Workspace switcher */}
      <WorkspaceSwitcher toast={toast} onSwitch={onDomainChange} />

      {/* Stats */}
      <div style={{ display:'flex', gap:20, flexShrink:0 }}>
        {[
          { val: stats.claims,   lbl:'Claims'    },
          { val: stats.topics,   lbl:'Topics'    },
          { val: stats.entities, lbl:'Entities'  },
          { val: stats.rels,     lbl:'Relations' },
        ].map(s => (
          <div key={s.lbl} style={{ textAlign:'center' }}>
            <div style={{ fontSize:18, fontWeight:700, color:'#60a5fa', fontFamily:'monospace', lineHeight:1 }}>{s.val}</div>
            <div style={{ fontSize:9, color:'#475569', textTransform:'uppercase', letterSpacing:'0.5px', marginTop:2 }}>{s.lbl}</div>
          </div>
        ))}
      </div>

      {/* Tabs */}
      <div style={{ display:'flex', gap:3, flexShrink:0 }}>
        {tabs.map(t => (
          <button key={t.id} onClick={() => onTab(t.id)} style={{
            padding:'6px 12px', borderRadius:6, fontSize:12, fontWeight:500,
            cursor:'pointer', transition:'all 0.2s', letterSpacing:'0.2px',
            background: activeTab === t.id ? '#3b82f6' : 'transparent',
            border: activeTab === t.id ? '1px solid #3b82f6' : '1px solid rgba(99,179,237,0.15)',
            color: activeTab === t.id ? '#000' : '#94a3b8',
            fontFamily:'var(--font)',
          }}>{t.label}</button>
        ))}
      </div>

      {/* Status dot */}
      <div style={{
        width:8, height:8, borderRadius:'50%', flexShrink:0,
        background: systemOk ? '#10b981' : '#ef4444',
        boxShadow: `0 0 8px ${systemOk ? '#10b981' : '#ef4444'}`,
        animation:'pulse 2s ease-in-out infinite',
      }} title={systemOk ? 'All systems operational' : 'System issue'} />
    </header>
  );
}
