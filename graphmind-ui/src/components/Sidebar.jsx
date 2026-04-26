// src/components/Sidebar.jsx
import React from 'react';

export default function Sidebar({ children }) {
  return (
    <aside style={{
      gridArea: 'sidebar',
      width: 320,
      background: 'rgba(13,17,23,0.94)',
      borderRight: '1px solid rgba(99,179,237,0.18)',
      backdropFilter: 'blur(16px)',
      overflowY: 'auto',
      display: 'flex',
      flexDirection: 'column',
      zIndex: 10,
    }}>
      {children}
    </aside>
  );
}

export function Panel({ children, style }) {
  return (
    <div style={{
      padding: 16,
      borderBottom: '1px solid rgba(99,179,237,0.12)',
      ...style,
    }}>
      {children}
    </div>
  );
}
