// src/components/Toast.jsx
import React from 'react';

const colors = {
  success: { bg: 'rgba(104,211,145,0.1)', border: 'rgba(104,211,145,0.3)', color: '#68d391' },
  error:   { bg: 'rgba(252,129,129,0.1)', border: 'rgba(252,129,129,0.3)', color: '#fc8181' },
  info:    { bg: 'rgba(99,179,237,0.1)',  border: 'rgba(99,179,237,0.3)',  color: '#63b3ed' },
};

export default function Toast({ toasts }) {
  return (
    <div style={{ position:'fixed', bottom:70, left:360, zIndex:500, display:'flex', flexDirection:'column', gap:8 }}>
      {toasts.map(t => {
        const c = colors[t.type] || colors.info;
        return (
          <div key={t.id} style={{
            padding:'10px 16px', borderRadius:8, fontSize:13, fontWeight:500,
            backdropFilter:'blur(16px)', border:`1px solid ${c.border}`,
            background: c.bg, color: c.color, maxWidth:380,
            animation:'toastIn 0.3s ease',
          }}>
            {t.msg}
          </div>
        );
      })}
    </div>
  );
}
