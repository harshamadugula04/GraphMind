// src/pages/InsightsPage.jsx
import React, { useState } from 'react';
import { Panel } from '../components/Sidebar';
import { queryAPI } from '../api/client';

export default function InsightsPage({ toast, onInsights }) {
  const [loading, setLoading] = useState(false);
  const [preview, setPreview] = useState(null);

  async function generate() {
    setLoading(true);
    try {
      const { data } = await queryAPI.insights();
      setPreview(data);
      onInsights?.(data);
      toast('Insights generated!', 'success');
    } catch (e) {
      toast('Insights failed: ' + (e.response?.data?.detail || e.message), 'error');
    } finally { setLoading(false); }
  }

  return (
    <Panel>
      <div className="panel-title">Insight Synthesizer</div>
      <p style={{ fontSize:13, color:'var(--text2)', lineHeight:1.6, marginBottom:12 }}>
        Surveys the entire knowledge graph to identify consensus areas, key tensions, and open research questions.
      </p>
      <button className="btn btn-primary btn-full" onClick={generate} disabled={loading}>
        {loading ? '⏳ Synthesising...' : '💡 Generate Insights'}
      </button>

      {preview && (
        <div style={{
          marginTop:12, background:'rgba(159,122,234,0.07)',
          border:'1px solid rgba(159,122,234,0.2)', borderRadius:8, padding:12,
          animation:'fadeUp 0.3s ease',
        }}>
          <div style={{ fontSize:13, fontWeight:600, color:'var(--accent2)', marginBottom:6 }}>
            {preview.title}
          </div>
          <div style={{ fontSize:12, color:'var(--text2)', lineHeight:1.6 }}>
            {preview.summary}
          </div>
          <div style={{ marginTop:8, fontSize:11, color:'var(--text3)' }}>
            Click the panel that appeared on the right to see full details →
          </div>
        </div>
      )}
    </Panel>
  );
}
