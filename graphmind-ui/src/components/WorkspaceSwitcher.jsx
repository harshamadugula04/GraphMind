// src/components/WorkspaceSwitcher.jsx
import React, { useState, useEffect } from 'react';
import ReactDOM from 'react-dom';
import { workspaceAPI } from '../api/client';

const PRESETS = [
  { name:'AI Safety and Alignment', domain:'AI Safety and Alignment' },
  { name:'Medical Research',        domain:'Medical Research'        },
  { name:'Climate Science',         domain:'Climate Science'         },
  { name:'Economics',               domain:'Economics'               },
  { name:'Neuroscience',            domain:'Neuroscience'            },
  { name:'Quantum Computing',       domain:'Quantum Computing'       },
  { name:'Cybersecurity',           domain:'Cybersecurity'           },
  { name:'Space Exploration',       domain:'Space Exploration'       },
  { name:'Football',                domain:'Football'                },
  { name:'Law and Legal Studies',   domain:'Law and Legal Studies'   },
];

export default function WorkspaceSwitcher({ onSwitch, toast }) {
  const [workspaces, setWorkspaces] = useState([]);
  const [active,     setActive]     = useState(null);
  const [showPanel,  setShowPanel]  = useState(false);
  const [tab,        setTab]        = useState('switch');   // 'switch' | 'create'
  const [loading,    setLoading]    = useState(false);

  // Create form state
  const [newName,   setNewName]   = useState('');
  const [newDomain, setNewDomain] = useState('');

  useEffect(() => { loadWorkspaces(); }, []);

  async function loadWorkspaces() {
    try {
      const { data } = await workspaceAPI.list();
      setWorkspaces(data.workspaces || []);
      const activeWs = (data.workspaces || []).find(w => w.db_name === data.active);
      setActive(activeWs || data.workspaces?.[0] || null);
    } catch (e) {
      console.error('Could not load workspaces:', e);
    }
  }

  async function handleSwitch(db_name) {
    if (db_name === active?.db_name) return;
    setLoading(true);
    try {
      const { data } = await workspaceAPI.switch(db_name);
      await loadWorkspaces();
      setShowPanel(false);
      toast(data.message, 'success');
      setTimeout(() => onSwitch?.(), 300);
    } catch (e) {
      toast('Switch failed: ' + (e.response?.data?.detail || e.message), 'error');
    } finally { setLoading(false); }
  }

  async function handleCreate() {
    if (!newName.trim() || !newDomain.trim()) {
      toast('Name and domain are required', 'error'); return;
    }
    setLoading(true);
    try {
      const { data } = await workspaceAPI.create({
        name: newName.trim(),
        domain: newDomain.trim(),
      });
      await loadWorkspaces();
      setShowPanel(false);
      setNewName(''); setNewDomain('');
      toast(data.message, 'success');
      setTimeout(() => onSwitch?.(), 300);
    } catch (e) {
      toast('Create failed: ' + (e.response?.data?.detail || e.message), 'error');
    } finally { setLoading(false); }
  }

  async function handleDelete(db_name, name, e) {
    e.stopPropagation();
    if (!window.confirm(`Delete workspace "${name}"? All its data will be lost.`)) return;
    setLoading(true);
    try {
      const { data } = await workspaceAPI.delete(db_name);
      await loadWorkspaces();
      toast(data.message, 'success');
      onSwitch?.();
    } catch (e) {
      toast('Delete failed: ' + (e.response?.data?.detail || e.message), 'error');
    } finally { setLoading(false); }
  }

  const modal = showPanel ? ReactDOM.createPortal(
    <>
      {/* Backdrop */}
      <div onClick={() => setShowPanel(false)} style={{
        position:'fixed', inset:0, zIndex:10000,
        background:'rgba(0,0,0,0.75)', backdropFilter:'blur(6px)',
      }} />

      {/* Panel */}
      <div style={{
        position:'fixed', top:'50%', left:'50%',
        transform:'translate(-50%,-50%)',
        zIndex:10001,
        width: Math.min(500, window.innerWidth - 32),
        maxHeight:'85vh', overflowY:'auto',
        background:'rgba(10,14,26,0.99)',
        border:'1px solid rgba(99,179,237,0.25)',
        borderRadius:14,
        boxShadow:'0 40px 100px rgba(0,0,0,0.9)',
        fontFamily:'var(--font)',
      }}>
        {/* Header */}
        <div style={{
          padding:'18px 20px 0',
          display:'flex', alignItems:'center', justifyContent:'space-between',
        }}>
          <div>
            <div style={{ fontSize:15, fontWeight:700, color:'#f1f5f9' }}>Workspaces</div>
            <div style={{ fontSize:12, color:'#64748b', marginTop:2 }}>
              Each workspace is a separate knowledge graph
            </div>
          </div>
          <button onClick={() => setShowPanel(false)} style={{
            background:'rgba(255,255,255,0.07)', border:'1px solid rgba(255,255,255,0.12)',
            color:'#94a3b8', cursor:'pointer', width:30, height:30,
            borderRadius:6, fontSize:18, display:'flex', alignItems:'center', justifyContent:'center',
          }}>×</button>
        </div>

        {/* Tabs */}
        <div style={{ display:'flex', gap:0, padding:'14px 20px 0', borderBottom:'1px solid rgba(99,179,237,0.1)' }}>
          {[['switch','🔀 Switch'], ['create','➕ New Workspace']].map(([id, label]) => (
            <button key={id} onClick={() => setTab(id)} style={{
              padding:'8px 16px', fontSize:12, fontWeight:600, cursor:'pointer',
              fontFamily:'var(--font)', border:'none',
              background:'transparent',
              color: tab === id ? '#60a5fa' : '#64748b',
              borderBottom: tab === id ? '2px solid #60a5fa' : '2px solid transparent',
              marginBottom:-1,
            }}>{label}</button>
          ))}
        </div>

        <div style={{ padding:20 }}>

          {/* ── SWITCH TAB ── */}
          {tab === 'switch' && (
            <>
              <div style={{ fontSize:11, fontWeight:600, textTransform:'uppercase', letterSpacing:'0.8px', color:'#475569', marginBottom:12 }}>
                Your Workspaces
              </div>

              {workspaces.length === 0 && (
                <div style={{ fontSize:13, color:'#64748b', textAlign:'center', padding:'20px 0' }}>
                  No workspaces yet. Create one below.
                </div>
              )}

              {workspaces.map(ws => {
                const isActive = ws.db_name === active?.db_name;
                return (
                  <div
                    key={ws.db_name}
                    onClick={() => !isActive && handleSwitch(ws.db_name)}
                    style={{
                      display:'flex', alignItems:'center', justifyContent:'space-between',
                      padding:'12px 14px', borderRadius:10, marginBottom:8,
                      cursor: isActive ? 'default' : 'pointer',
                      background: isActive ? 'rgba(96,165,250,0.12)' : 'rgba(255,255,255,0.03)',
                      border: isActive ? '1px solid rgba(96,165,250,0.35)' : '1px solid rgba(255,255,255,0.08)',
                      transition:'all 0.2s',
                    }}
                  >
                    <div style={{ flex:1 }}>
                      <div style={{ display:'flex', alignItems:'center', gap:8 }}>
                        <span style={{ fontSize:13, fontWeight:600, color: isActive ? '#60a5fa' : '#e2e8f0' }}>
                          {ws.name}
                        </span>
                        {isActive && (
                          <span style={{
                            fontSize:10, fontWeight:700, padding:'2px 7px', borderRadius:10,
                            background:'rgba(96,165,250,0.2)', color:'#60a5fa',
                            textTransform:'uppercase', letterSpacing:'0.5px',
                          }}>Active</span>
                        )}
                      </div>
                      <div style={{ fontSize:11, color:'#64748b', marginTop:3 }}>
                        Domain: {ws.domain}
                      </div>
                    </div>

                    <div style={{ display:'flex', gap:6, alignItems:'center' }}>
                      {!isActive && (
                        <button onClick={() => handleSwitch(ws.db_name)} disabled={loading} style={{
                          padding:'5px 12px', borderRadius:6, fontSize:11, fontWeight:600,
                          background:'rgba(96,165,250,0.15)', border:'1px solid rgba(96,165,250,0.3)',
                          color:'#60a5fa', cursor:'pointer', fontFamily:'var(--font)',
                        }}>
                          {loading ? '...' : 'Switch'}
                        </button>
                      )}
                      {ws.db_name !== 'neo4j' && (
                        <button
                          onClick={(e) => handleDelete(ws.db_name, ws.name, e)}
                          disabled={loading}
                          style={{
                            padding:'5px 10px', borderRadius:6, fontSize:11,
                            background:'rgba(248,113,113,0.1)', border:'1px solid rgba(248,113,113,0.25)',
                            color:'#f87171', cursor:'pointer', fontFamily:'var(--font)',
                          }}>
                          🗑
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}

              <button
                onClick={() => setTab('create')}
                style={{
                  width:'100%', marginTop:8, padding:'10px', borderRadius:8,
                  background:'rgba(96,165,250,0.08)', border:'1px dashed rgba(96,165,250,0.3)',
                  color:'#60a5fa', fontSize:13, fontWeight:600, cursor:'pointer',
                  fontFamily:'var(--font)',
                }}>
                ➕ Create New Workspace
              </button>
            </>
          )}

          {/* ── CREATE TAB ── */}
          {tab === 'create' && (
            <>
              <div style={{ fontSize:11, fontWeight:600, textTransform:'uppercase', letterSpacing:'0.8px', color:'#475569', marginBottom:12 }}>
                Quick Presets
              </div>
              <div style={{ display:'flex', flexWrap:'wrap', gap:6, marginBottom:18 }}>
                {PRESETS.map(p => (
                  <button key={p.name} onClick={() => { setNewName(p.name); setNewDomain(p.domain); }} style={{
                    padding:'5px 10px', borderRadius:6, fontSize:11, fontWeight:500,
                    cursor:'pointer', fontFamily:'var(--font)', transition:'all 0.15s',
                    background: newName === p.name ? 'rgba(99,179,237,0.2)' : 'rgba(255,255,255,0.04)',
                    border: newName === p.name ? '1px solid rgba(99,179,237,0.5)' : '1px solid rgba(255,255,255,0.08)',
                    color: newName === p.name ? '#93c5fd' : '#94a3b8',
                  }}>{p.name}</button>
                ))}
              </div>

              <div style={{ fontSize:11, fontWeight:600, textTransform:'uppercase', letterSpacing:'0.8px', color:'#475569', marginBottom:8 }}>
                Workspace Name
              </div>
              <input type="text" value={newName} onChange={e => setNewName(e.target.value)}
                placeholder="e.g. Football Research"
                style={{ marginBottom:14 }} />

              <div style={{ fontSize:11, fontWeight:600, textTransform:'uppercase', letterSpacing:'0.8px', color:'#475569', marginBottom:8 }}>
                Research Domain
              </div>
              <input type="text" value={newDomain} onChange={e => setNewDomain(e.target.value)}
                placeholder="e.g. Football"
                onKeyDown={e => e.key === 'Enter' && handleCreate()}
                style={{ marginBottom:18 }} />

              <div style={{
                background:'rgba(52,211,153,0.06)', border:'1px solid rgba(52,211,153,0.2)',
                borderRadius:8, padding:'10px 14px', marginBottom:18, fontSize:12, color:'#64748b', lineHeight:1.6,
              }}>
                ✓ Creates a new empty Neo4j database<br/>
                ✓ Your existing workspaces are untouched<br/>
                ✓ Switch between workspaces anytime
              </div>

              <div style={{ display:'flex', gap:10 }}>
                <button onClick={handleCreate} disabled={loading || !newName.trim() || !newDomain.trim()} style={{
                  flex:1, padding:'11px', borderRadius:8, border:'none',
                  background: (loading || !newName.trim() || !newDomain.trim()) ? 'rgba(99,179,237,0.25)' : '#3b82f6',
                  color: (loading || !newName.trim() || !newDomain.trim()) ? '#64748b' : '#000',
                  fontSize:13, fontWeight:700, cursor:'pointer', fontFamily:'var(--font)',
                }}>
                  {loading ? '⏳ Creating...' : '✓ Create Workspace'}
                </button>
                <button onClick={() => setTab('switch')} style={{
                  padding:'11px 16px', borderRadius:8, cursor:'pointer',
                  background:'rgba(255,255,255,0.04)', border:'1px solid rgba(255,255,255,0.1)',
                  color:'#94a3b8', fontSize:13, fontFamily:'var(--font)',
                }}>Back</button>
              </div>
            </>
          )}
        </div>
      </div>
    </>,
    document.body
  ) : null;

  return (
    <>
      <button
        onClick={() => { loadWorkspaces(); setShowPanel(true); }}
        style={{
          display:'flex', alignItems:'center', gap:6,
          background:'rgba(99,179,237,0.08)', border:'1px solid rgba(99,179,237,0.2)',
          borderRadius:20, padding:'5px 14px', color:'#93c5fd',
          fontSize:11, fontWeight:600, cursor:'pointer',
          transition:'all 0.2s', fontFamily:'var(--font)',
          whiteSpace:'nowrap',
        }}
      >
        🗂 {active ? (active.name.length > 18 ? active.name.slice(0,18)+'…' : active.name) : 'Workspaces'} ▼
      </button>
      {modal}
    </>
  );
}
