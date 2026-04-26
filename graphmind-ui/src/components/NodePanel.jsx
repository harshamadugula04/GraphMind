// src/components/NodePanel.jsx
import React, { useEffect, useState } from 'react';
import { relatedAPI } from '../api/client';

const TYPE_CONFIG = {
  claim_active:    { color:'#60a5fa', icon:'📄', label:'Active Claim'    },
  claim_disputed:  { color:'#f87171', icon:'⚔️',  label:'Disputed Claim'  },
  claim_superseded:{ color:'#4b5563', icon:'📦', label:'Superseded Claim' },
  topic:           { color:'#a78bfa', icon:'🏷️',  label:'Topic'           },
  entity:          { color:'#34d399', icon:'🔷', label:'Entity'           },
};

export default function NodePanel({ node, onClose }) {
  const [related, setRelated] = useState([]);
  const [loading, setLoading] = useState(false);

  const typeKey = node.type === 'claim' ? 'claim_' + (node.status || 'active') : node.type;
  const config  = TYPE_CONFIG[typeKey] || TYPE_CONFIG['claim_active'];

  useEffect(() => {
    if (node.type !== 'claim' || !node.id) return;
    setLoading(true);
    setRelated([]);
    // Use the dedicated related endpoint which searches by shared topics/entities
    relatedAPI.get(node.id)
      .then(({ data }) => {
        const arr = Array.isArray(data) ? data : [];
        setRelated(arr.slice(0, 5));
      })
      .catch(err => console.error('Related claims error:', err))
      .finally(() => setLoading(false));
  }, [node.id]);

  return (
    <div onClick={e => e.stopPropagation()} style={{
      width:460, maxHeight:'78vh',
      cursor:'default', userSelect:'none',
      background:'rgba(10,14,26,0.98)',
      border:`1px solid ${config.color}40`,
      borderRadius:14,
      backdropFilter:'blur(24px)',
      overflowY:'auto',
      boxShadow:`0 30px 80px rgba(0,0,0,0.85)`,
      animation:'fadeUp 0.25s ease',
    }}>
      {/* Header */}
      <div style={{
        padding:'14px 18px',
        borderBottom:`1px solid ${config.color}20`,
        display:'flex', alignItems:'center', justifyContent:'space-between',
        background:'rgba(10,14,26,0.99)',
        borderRadius:'14px 14px 0 0',
        position:'sticky', top:0, zIndex:1,
      }}>
        <div style={{ display:'flex', alignItems:'center', gap:10 }}>
          <div style={{
            width:32, height:32, borderRadius:8,
            background:`${config.color}18`, border:`1px solid ${config.color}35`,
            display:'flex', alignItems:'center', justifyContent:'center', fontSize:16,
          }}>{config.icon}</div>
          <div>
            <div style={{ fontSize:11, fontWeight:600, textTransform:'uppercase', letterSpacing:'0.5px', color:config.color }}>
              {config.label}
            </div>
            {node.claim_type && (
              <div style={{ fontSize:10, color:'#4a5568', marginTop:1 }}>Type: {node.claim_type}</div>
            )}
          </div>
        </div>
        <button onClick={onClose} style={{
          background:'rgba(255,255,255,0.06)', border:'1px solid rgba(255,255,255,0.1)',
          color:'#94a3b8', cursor:'pointer', fontSize:16, width:28, height:28,
          borderRadius:6, display:'flex', alignItems:'center', justifyContent:'center',
        }}>×</button>
      </div>

      <div style={{ padding:18 }}>
        {/* Main text */}
        <div style={{
          fontSize:14, lineHeight:1.75, color:'#e2e8f0',
          background:'rgba(255,255,255,0.03)', border:'1px solid rgba(255,255,255,0.06)',
          borderRadius:8, padding:12, marginBottom:14,
        }}>
          {node.label || node.name}
        </div>

        {/* Confidence */}
        {node.confidence != null && (
          <div style={{ marginBottom:14 }}>
            <div style={{ display:'flex', justifyContent:'space-between', fontSize:12, color:'#94a3b8', marginBottom:5 }}>
              <span>Confidence Score</span>
              <span style={{
                fontFamily:'monospace', fontWeight:600,
                color: node.confidence > 0.7 ? '#34d399' : node.confidence > 0.4 ? '#fbbf24' : '#f87171',
              }}>{Math.round(node.confidence * 100)}%</span>
            </div>
            <div style={{ height:6, background:'rgba(255,255,255,0.08)', borderRadius:3, overflow:'hidden' }}>
              <div style={{
                height:'100%', borderRadius:3, transition:'width 0.8s ease',
                width:`${Math.round(node.confidence * 100)}%`,
                background: node.confidence > 0.7 ? '#34d399' : node.confidence > 0.4 ? '#fbbf24' : '#f87171',
              }} />
            </div>
          </div>
        )}

        {/* Status info */}
        {node.status === 'disputed' && (
          <div style={{ background:'rgba(248,113,113,0.08)', border:'1px solid rgba(248,113,113,0.25)', borderRadius:8, padding:'10px 12px', marginBottom:14, fontSize:13, color:'#f87171' }}>
            ⚔️ This claim is <b>disputed</b> — another claim contradicts it. See related claims below.
          </div>
        )}
        {node.type === 'topic' && (
          <div style={{ background:'rgba(167,139,250,0.08)', border:'1px solid rgba(167,139,250,0.2)', borderRadius:8, padding:'10px 12px', marginBottom:14, fontSize:13, color:'#a78bfa' }}>
            🏷️ Research topic — blue claim nodes connected to it belong to this area.
          </div>
        )}
        {node.type === 'entity' && (
          <div style={{ background:'rgba(52,211,153,0.08)', border:'1px solid rgba(52,211,153,0.2)', borderRadius:8, padding:'10px 12px', marginBottom:14, fontSize:13, color:'#34d399' }}>
            🔷 Named entity — claims connected to it explicitly mention this concept.
          </div>
        )}

        {/* Related claims — uses find_related_claims by shared topics/entities */}
        {node.type === 'claim' && (
          <>
            <div style={{ fontSize:10, fontWeight:600, textTransform:'uppercase', letterSpacing:'0.8px', color:'#4a5568', marginBottom:8 }}>
              Related Claims {loading ? '(searching…)' : `(${related.length})`}
            </div>
            {loading && (
              <div style={{ display:'flex', justifyContent:'center', padding:16 }}>
                <div style={{ width:22, height:22, borderRadius:'50%', border:'2px solid rgba(99,179,237,0.2)', borderTopColor:'#63b3ed', animation:'spin 1s linear infinite' }} />
              </div>
            )}
            {!loading && related.length === 0 && (
              <div style={{ fontSize:12, color:'#4a5568', padding:'6px 0', lineHeight:1.6 }}>
                No related claims found via shared topics or entities.
              </div>
            )}
            {!loading && related.map((c, i) => (
              <div key={c.id||i} style={{
                background:'rgba(96,165,250,0.05)', border:'1px solid rgba(96,165,250,0.12)',
                borderRadius:7, padding:'9px 11px', marginBottom:6, fontSize:12, color:'#94a3b8', lineHeight:1.55,
              }}>
                <span style={{
                  display:'inline-block', marginRight:6, padding:'1px 5px', borderRadius:4,
                  fontSize:10, fontWeight:600,
                  background: c.status === 'disputed' ? 'rgba(248,113,113,0.15)' : 'rgba(96,165,250,0.12)',
                  color: c.status === 'disputed' ? '#f87171' : '#60a5fa',
                }}>
                  {c.status === 'disputed' ? '⚔ disputed' : '● active'}
                </span>
                {(c.text||'').slice(0,110)}{(c.text||'').length>110?'…':''}
                <span style={{ marginLeft:6, padding:'1px 5px', borderRadius:4, fontSize:10, fontWeight:600, background:'rgba(52,211,153,0.12)', color:'#34d399' }}>
                  {Math.round((c.confidence||0)*100)}%
                </span>
              </div>
            ))}
          </>
        )}

        <div style={{ marginTop:16 }}>
          <button onClick={onClose} style={{
            width:'100%', padding:'10px', borderRadius:8, border:'none',
            background:'#3b82f6', color:'#000', fontSize:13, fontWeight:700,
            cursor:'pointer', fontFamily:'var(--font)',
          }}>Close</button>
        </div>
      </div>
    </div>
  );
}
