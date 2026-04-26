// src/App.jsx
import React, { useState, useEffect, useCallback, useRef } from 'react';
import './styles/global.css';

import Header        from './components/Header';
import Graph3D       from './components/Graph3D';
import AnswerPanel   from './components/AnswerPanel';
import InsightsPanel from './components/InsightsPanel';
import NodePanel     from './components/NodePanel';
import Toast         from './components/Toast';

import GraphPage    from './pages/GraphPage';
import IngestPage   from './pages/IngestPage';
import AskPage      from './pages/AskPage';
import HealthPage   from './pages/HealthPage';
import InsightsPage from './pages/InsightsPage';

import { graphAPI, debugAPI } from './api/client';
import { useToast } from './hooks/useToast';

export default function App() {
  const [activeTab,     setActiveTab]     = useState('graph');
  const [graphData,     setGraphData]     = useState({ nodes:[], edges:[] });
  const [stats,         setStats]         = useState({ claims:0, topics:0, entities:0, rels:0 });
  const [systemOk,      setSystemOk]      = useState(false);
  const [answer,        setAnswer]        = useState(null);
  const [answerLoading, setAnswerLoading] = useState(false);
  const [insights,      setInsights]      = useState(null);
  const [selectedNode,  setSelectedNode]  = useState(null);
  const [appLoading,    setAppLoading]    = useState(true);
  const { toasts, toast } = useToast();

  // Keep the FULL unfiltered graph data here — never overwrite this on filter
  const fullGraphRef = useRef({ nodes:[], edges:[] });

  const loadGraph = useCallback(async (limit = 80) => {
    try {
      const { data } = await graphAPI.getGraph(limit);
      // Store full data in ref AND display state
      fullGraphRef.current = data;
      setGraphData(data);
      setStats({
        claims:   data.nodes.filter(n => n.type === 'claim').length,
        topics:   data.nodes.filter(n => n.type === 'topic').length,
        entities: data.nodes.filter(n => n.type === 'entity').length,
        rels:     data.edges.length,
      });
    } catch { toast('Could not load graph', 'error'); }
  }, [toast]);

  // Filter always operates on fullGraphRef, never on the displayed graphData
  const handleFilter = useCallback(({ topic, status }) => {
    const full = fullGraphRef.current;
    if (!topic && status === 'all') {
      // No filter — restore full graph
      setGraphData(full);
      return;
    }
    const nodes = full.nodes.filter(n => {
      const matchKw     = !topic || n.label?.toLowerCase().includes(topic.toLowerCase());
      const matchStatus = status === 'all' || n.status === status || n.type !== 'claim';
      return matchKw && matchStatus;
    });
    const ids = new Set(nodes.map(n => n.id));
    setGraphData({ nodes, edges: full.edges.filter(e => ids.has(e.from) && ids.has(e.to)) });
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const { data } = await debugAPI.status();
        setSystemOk(data.neo4j.connected && data.ollama.connected);
      } catch {}
      await loadGraph();
      setAppLoading(false);
    })();
  }, []);

  function handleTab(tab) {
    setActiveTab(tab);
    setSelectedNode(null);
    if (tab !== 'ask') { setAnswer(null); setAnswerLoading(false); }
    if (tab !== 'insights') setInsights(null);
  }

  if (appLoading) return (
    <div style={{ width:'100%', height:'100%', display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', gap:20, background:'#060910' }}>
      <div style={{ width:60, height:60, borderRadius:'50%', border:'2px solid rgba(99,179,237,0.2)', borderTopColor:'#63b3ed', animation:'spin 1s linear infinite' }} />
      <div style={{ fontFamily:'monospace', fontSize:13, color:'#94a3b8', letterSpacing:1 }}>Initialising GraphMind...</div>
    </div>
  );

  return (
    <div style={{ width:'100%', height:'100%', overflow:'hidden', background:'#060910' }}>

      {/* LAYER 0: 3D Graph — always alive */}
      <div style={{ position:'fixed', top:60, left:320, right:0, bottom:36, zIndex:0 }}>
        <Graph3D
          data={graphData}
          onNodeClick={(n) => {
            setSelectedNode(n);
            setAnswer(null);
            setInsights(null);
          }}
        />
      </div>

      {/* LAYER 1: Header */}
      <div style={{ position:'fixed', top:0, left:0, right:0, height:60, zIndex:30 }}>
        <Header
          activeTab={activeTab} onTab={handleTab}
          stats={stats} systemOk={systemOk}
          toast={toast} onDomainChange={() => loadGraph()}
        />
      </div>

      {/* LAYER 2: Sidebar */}
      <div style={{
        position:'fixed', top:60, left:0, width:320, bottom:36, zIndex:20,
        background:'rgba(13,17,23,0.95)',
        borderRight:'1px solid rgba(99,179,237,0.18)',
        backdropFilter:'blur(16px)', overflowY:'auto',
      }}>
        {activeTab === 'graph'    && <GraphPage    onRefresh={loadGraph} onFilter={handleFilter} />}
        {activeTab === 'ingest'   && <IngestPage   toast={toast} onRefresh={loadGraph} />}
        {activeTab === 'ask'      && <AskPage      toast={toast}
          onAnswer={d  => { setAnswer(d);  setAnswerLoading(false); }}
          onLoading={v => { setAnswerLoading(v); if(v) setAnswer(null); }} />}
        {activeTab === 'health'   && <HealthPage   toast={toast} />}
        {activeTab === 'insights' && <InsightsPage toast={toast} onInsights={setInsights} />}
      </div>

      {/* LAYER 3: Floating panels — pointerEvents:none wrapper so canvas still gets mouse */}
      {selectedNode && (
        <div style={{ position:'fixed', top:60, left:320, right:0, bottom:36, zIndex:50, display:'flex', alignItems:'center', justifyContent:'center', pointerEvents:'none' }}>
          <div style={{ pointerEvents:'auto' }}>
            <NodePanel node={selectedNode} onClose={() => setSelectedNode(null)} />
          </div>
        </div>
      )}

      {(answer || answerLoading) && !selectedNode && (
        <div style={{ position:'fixed', top:60, left:320, right:0, bottom:36, zIndex:50, display:'flex', alignItems:'center', justifyContent:'center', pointerEvents:'none' }}>
          <div style={{ pointerEvents:'auto' }}>
            <AnswerPanel
              result={answer} loading={answerLoading}
              onClose={() => { setAnswer(null); setAnswerLoading(false); }}
              onFollowUp={() => handleTab('ask')}
            />
          </div>
        </div>
      )}

      {insights && !selectedNode && (
        <div style={{ position:'fixed', top:60, left:320, right:0, bottom:36, zIndex:50, pointerEvents:'none' }}>
          <div style={{ pointerEvents:'auto' }}>
            <InsightsPanel data={insights} onClose={() => setInsights(null)} onQuestion={() => handleTab('ask')} />
          </div>
        </div>
      )}

      {/* LAYER 4: Legend */}
      {activeTab === 'graph' && !selectedNode && (
        <div style={{
          position:'fixed', bottom:46, right:16, zIndex:25,
          background:'rgba(10,14,26,0.93)', border:'1px solid rgba(99,179,237,0.18)',
          borderRadius:10, padding:'12px 16px', backdropFilter:'blur(16px)',
          fontSize:12, pointerEvents:'none',
        }}>
          <div style={{ fontSize:10, fontWeight:600, textTransform:'uppercase', letterSpacing:'0.8px', color:'#4a5568', marginBottom:8 }}>Hover or click any node</div>
          {[
            { color:'#60a5fa', label:'Claim (active)',   desc:'Research finding'  },
            { color:'#f87171', label:'Claim (disputed)', desc:'Contradicted claim' },
            { color:'#a78bfa', label:'Topic',            desc:'Research theme'     },
            { color:'#34d399', label:'Entity',           desc:'Named concept/tool' },
          ].map(n => (
            <div key={n.label} style={{ display:'flex', alignItems:'center', gap:8, marginBottom:5 }}>
              <div style={{ width:9, height:9, borderRadius:'50%', background:n.color, flexShrink:0, boxShadow:`0 0 5px ${n.color}` }} />
              <span style={{ color:'#e2e8f0', fontWeight:500 }}>{n.label}</span>
              <span style={{ color:'#4a5568', fontSize:11 }}>— {n.desc}</span>
            </div>
          ))}
          <div style={{ marginTop:8, paddingTop:8, borderTop:'1px solid rgba(99,179,237,0.1)', fontSize:11, color:'#4a5568', lineHeight:1.7 }}>
            🖱 Drag to rotate · Scroll to zoom
          </div>
        </div>
      )}

      {/* LAYER 5: Footer */}
      <div style={{
        position:'fixed', bottom:0, left:0, right:0, height:36, zIndex:30,
        background:'rgba(10,14,26,0.96)', borderTop:'1px solid rgba(99,179,237,0.12)',
        backdropFilter:'blur(16px)', display:'flex', alignItems:'center',
        justifyContent:'space-between', padding:'0 16px', fontSize:11, color:'#4a5568',
      }}>
        <span>GraphMind v1.0 — AI Safety & Alignment</span>
        <span style={{ color: systemOk ? '#34d399' : '#f87171' }}>
          {systemOk ? '● All systems operational' : '● System offline'}
        </span>
        <span style={{ fontFamily:'monospace' }}>localhost:8000</span>
      </div>

      <Toast toasts={toasts} />
    </div>
  );
}
