// src/components/AnswerPanel.jsx
import React from 'react';

export default function AnswerPanel({ result, loading, onClose, onFollowUp }) {
  if (!result && !loading) return null;

  return (
    <div style={{
      position:'absolute',
      top:'50%', left:'50%',
      transform:'translate(-50%, -50%)',
      width: 520,
      maxHeight:'80vh',
      background:'rgba(13,17,23,0.97)',
      border:'1px solid rgba(99,179,237,0.3)',
      borderRadius:14,
      backdropFilter:'blur(24px)',
      overflowY:'auto',
      zIndex:50,
      boxShadow:'0 30px 80px rgba(0,0,0,0.7), 0 0 0 1px rgba(99,179,237,0.1)',
      animation:'fadeUp 0.3s ease',
    }}>
      {/* Header */}
      <div style={{
        padding:'14px 18px',
        borderBottom:'1px solid rgba(99,179,237,0.15)',
        display:'flex', alignItems:'center', justifyContent:'space-between',
        position:'sticky', top:0,
        background:'rgba(13,17,23,0.98)',
        borderRadius:'14px 14px 0 0',
      }}>
        <span style={{ fontSize:11, fontWeight:600, textTransform:'uppercase', letterSpacing:'0.5px', color:'var(--accent)' }}>
          Research Navigator Answer
        </span>
        <button onClick={onClose} style={{ background:'none', border:'none', color:'var(--text3)', cursor:'pointer', fontSize:20, lineHeight:1, padding:'0 4px' }}>×</button>
      </div>

      {/* Loading state */}
      {loading && (
        <div style={{ padding:40, textAlign:'center' }}>
          <div style={{
            width:40, height:40, borderRadius:'50%',
            border:'2px solid rgba(99,179,237,0.2)',
            borderTopColor:'var(--accent)',
            animation:'spin 1s linear infinite',
            margin:'0 auto 16px',
          }} />
          <div style={{ color:'var(--text2)', fontSize:14 }}>Searching knowledge graph...</div>
          <div style={{ color:'var(--text3)', fontSize:12, marginTop:6 }}>Ollama is reasoning over your claims</div>
        </div>
      )}

      {/* Result */}
      {result && !loading && (
        <div style={{ padding:18 }}>
          <div style={{ fontSize:14, lineHeight:1.75, color:'var(--text)', marginBottom:16 }}
            dangerouslySetInnerHTML={{ __html: result.answer.replace(/\[Claim (\d+)\]/g,
              '<span style="color:#63b3ed;font-weight:600">[Claim $1]</span>') }} />

          {/* Confidence bar */}
          <div style={{ display:'flex', alignItems:'center', gap:8, marginBottom:16 }}>
            <span style={{ fontSize:11, color:'var(--text3)', whiteSpace:'nowrap' }}>Confidence</span>
            <div style={{ flex:1, height:4, background:'rgba(255,255,255,0.08)', borderRadius:2, overflow:'hidden' }}>
              <div style={{
                height:'100%',
                width:`${Math.round(result.confidence_score * 100)}%`,
                background: result.confidence_score > 0.7 ? '#68d391' : result.confidence_score > 0.4 ? '#f6ad55' : '#fc8181',
                borderRadius:2, transition:'width 0.5s ease',
              }} />
            </div>
            <span style={{ fontSize:12, fontWeight:600, fontFamily:'var(--mono)',
              color: result.confidence_score > 0.7 ? '#68d391' : result.confidence_score > 0.4 ? '#f6ad55' : '#fc8181' }}>
              {Math.round(result.confidence_score * 100)}%
            </span>
          </div>

          {/* Supporting Claims */}
          {result.supporting_claims?.length > 0 && (
            <>
              <div style={{ fontSize:10, fontWeight:600, textTransform:'uppercase', letterSpacing:'0.8px', color:'var(--text3)', marginBottom:8 }}>
                Supporting Claims ({result.supporting_claims.length})
              </div>
              {result.supporting_claims.slice(0,5).map((c,i) => (
                <div key={c.id||i} style={{
                  background:'rgba(99,179,237,0.06)', border:'1px solid rgba(99,179,237,0.12)',
                  borderRadius:7, padding:'9px 12px', marginBottom:7, fontSize:12, lineHeight:1.6, color:'var(--text2)',
                }}>
                  <span style={{ color:'var(--accent)', fontWeight:600 }}>[Claim {i+1}]</span>
                  {' '}{c.text}
                  <span style={{ display:'inline-block', marginLeft:6, padding:'1px 5px', borderRadius:4, fontSize:10, fontWeight:600, background:'rgba(104,211,145,0.15)', color:'var(--accent3)' }}>
                    {Math.round((c.confidence||0)*100)}%
                  </span>
                </div>
              ))}
            </>
          )}

          {/* Follow-up questions */}
          {result.follow_up_questions?.length > 0 && (
            <>
              <div style={{ fontSize:10, fontWeight:600, textTransform:'uppercase', letterSpacing:'0.8px', color:'var(--text3)', margin:'14px 0 8px' }}>
                Follow-up Questions
              </div>
              {result.follow_up_questions.map((q,i) => (
                <button key={i} onClick={() => onFollowUp?.(q)} style={{
                  display:'block', width:'100%', textAlign:'left',
                  background:'rgba(159,122,234,0.07)', border:'1px solid rgba(159,122,234,0.2)',
                  borderRadius:7, padding:'9px 12px', marginBottom:6, fontSize:12,
                  color:'var(--accent2)', cursor:'pointer', fontFamily:'var(--font)', transition:'background 0.2s',
                }}>
                  → {q}
                </button>
              ))}
            </>
          )}

          <div style={{ marginTop:12, fontSize:11, color:'var(--text3)' }}>
            Processed in {result.processing_time_seconds}s · {result.supporting_claims?.length||0} claims used
          </div>
        </div>
      )}
    </div>
  );
}
