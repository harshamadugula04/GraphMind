// src/components/Sidebar.jsx
import React from 'react';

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
