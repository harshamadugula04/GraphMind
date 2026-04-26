// src/pages/AskPage.jsx
import React, { useState } from 'react';
import { Panel } from '../components/Sidebar';
import { queryAPI } from '../api/client';

const SUGGESTIONS = [
  'What are the main risks of reinforcement learning from human feedback?',
  'How does mesa-optimisation threaten AI alignment?',
  'What is the current consensus on corrigibility?',
];

export default function AskPage({ toast, onAnswer, onLoading }) {
  const [question,  setQuestion]  = useState('');
  const [maxClaims, setMaxClaims] = useState(10);
  const [disputed,  setDisputed]  = useState(false);
  const [loading,   setLoading]   = useState(false);

  async function handleAsk(q = question) {
    const qTrimmed = (q || '').trim();
    if (!qTrimmed) { toast('Please enter a question', 'error'); return; }
    setLoading(true);
    onLoading?.(true);
    try {
      const { data } = await queryAPI.ask({
        question: qTrimmed,
        max_claims: maxClaims,
        include_disputed: disputed,
      });
      onAnswer?.(data);
    } catch (e) {
      toast('Query failed: ' + (e.response?.data?.detail || e.message), 'error');
      onAnswer?.(null);
    } finally {
      setLoading(false);
      onLoading?.(false);
    }
  }

  return (
    <>
      <Panel>
        <div className="panel-title">Research Navigator</div>
        <div className="form-group">
          <textarea value={question} onChange={e => setQuestion(e.target.value)}
            style={{ minHeight:120 }}
            placeholder="Ask anything about AI Safety...&#10;&#10;e.g. What are the main criticisms of RLHF?&#10;e.g. How does mesa-optimisation cause alignment failures?"
            onKeyDown={e => { if (e.key === 'Enter' && e.ctrlKey) handleAsk(); }}
          />
        </div>
        <div style={{ fontSize:11, color:'var(--text3)', marginBottom:8 }}>Ctrl+Enter to search</div>
        <div className="form-row">
          <div className="form-group">
            <label className="form-label">Max claims: {maxClaims}</label>
            <input type="range" min={3} max={30} value={maxClaims}
              onChange={e => setMaxClaims(+e.target.value)} style={{ width:'100%' }} />
          </div>
          <div className="form-group">
            <label className="form-label">Disputed</label>
            <select value={disputed} onChange={e => setDisputed(e.target.value === 'true')}>
              <option value="false">Exclude</option>
              <option value="true">Include</option>
            </select>
          </div>
        </div>
        <button className="btn btn-primary btn-full" onClick={() => handleAsk()} disabled={loading}>
          {loading ? '⏳ Searching... (Ollama is thinking)' : '🔍 Search Knowledge Graph'}
        </button>
        {loading && (
          <div style={{ marginTop:10, fontSize:12, color:'var(--text3)', textAlign:'center', lineHeight:1.5 }}>
            This may take 1-2 minutes as Ollama<br/>reasons over your knowledge graph locally.
          </div>
        )}
      </Panel>

      <Panel>
        <div className="panel-title">Suggested Questions</div>
        {SUGGESTIONS.map((s, i) => (
          <button key={i} className="btn btn-secondary btn-full"
            style={{ marginBottom:6, fontSize:11, padding:'8px 10px', justifyContent:'flex-start', textAlign:'left' }}
            disabled={loading}
            onClick={() => { setQuestion(s); handleAsk(s); }}>
            → {s}
          </button>
        ))}
      </Panel>
    </>
  );
}
