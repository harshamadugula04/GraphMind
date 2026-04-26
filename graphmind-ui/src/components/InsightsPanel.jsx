// src/components/InsightsPanel.jsx
import React from 'react';

export default function InsightsPanel({ data, onClose, onQuestion }) {
  if (!data) return null;
  return (
    <div style={{
      position:'absolute', top:70, left:330, right:20,
      maxHeight:'calc(100vh - 150px)',
      background:'rgba(13,17,23,0.96)', border:'1px solid rgba(99,179,237,0.2)',
      borderRadius:12, backdropFilter:'blur(20px)',
      overflowY:'auto', zIndex:50,
      boxShadow:'0 20px 60px rgba(0,0,0,0.5)',
      animation:'slideIn 0.3s ease',
    }}>
      <div style={{
        padding:'12px 20px', borderBottom:'1px solid rgba(99,179,237,0.15)',
        display:'flex', alignItems:'center', justifyContent:'space-between',
      }}>
        <span style={{ fontSize:11, fontWeight:600, textTransform:'uppercase', letterSpacing:'0.5px', color:'var(--accent)' }}>
          Knowledge Graph Insights
        </span>
        <button onClick={onClose} style={{ background:'none', border:'none', color:'var(--text3)', cursor:'pointer', fontSize:18 }}>×</button>
      </div>

      <div style={{ padding:'16px 20px', borderBottom:'1px solid rgba(99,179,237,0.1)' }}>
        <div style={{ fontSize:17, fontWeight:700, marginBottom:6 }}>{data.title}</div>
        <div style={{ fontSize:13, color:'var(--text2)', lineHeight:1.7 }}>{data.summary}</div>
      </div>

      <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr 1fr', gap:16, padding:20 }}>
        <Card title="⚡ Key Tensions" color="var(--danger)" items={data.key_tensions} />
        <Card title="✓ Consensus Areas" color="var(--accent3)" items={data.consensus_areas} />
        <Card title="? Open Questions" color="var(--accent2)" items={data.open_questions} onClick={onQuestion} />
      </div>
    </div>
  );
}

function Card({ title, color, items, onClick }) {
  return (
    <div style={{
      background:'rgba(255,255,255,0.02)', border:'1px solid rgba(99,179,237,0.12)',
      borderRadius:10, padding:14,
    }}>
      <div style={{ fontSize:11, fontWeight:600, textTransform:'uppercase', letterSpacing:'0.8px', color, marginBottom:10 }}>
        {title}
      </div>
      {(items||[]).map((item,i) => (
        <div key={i} onClick={() => onClick?.(item)}
          style={{
            fontSize:13, color:'var(--text2)', lineHeight:1.6, marginBottom:7,
            paddingLeft:12, position:'relative',
            cursor: onClick ? 'pointer' : 'default',
          }}>
          <span style={{ position:'absolute', left:0, top:7, width:4, height:4, borderRadius:'50%', background:color, display:'block' }} />
          {item}
        </div>
      ))}
    </div>
  );
}
