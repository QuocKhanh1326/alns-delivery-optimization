import React, { createContext, useContext, useState, useCallback } from 'react';
import { CheckCircle, AlertCircle, Info, X } from 'lucide-react';

const ToastContext = createContext(null);

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const showToast = useCallback((message, type = 'success', duration = 3500) => {
    const id = Date.now() + Math.random();
    setToasts(prev => [...prev, { id, message, type }]);

    setTimeout(() => {
      setToasts(prev => prev.filter(t => t.id !== id));
    }, duration);
  }, []);

  const removeToast = useCallback((id) => {
    setToasts(prev => prev.filter(t => t.id !== id));
  }, []);

  return (
    <ToastContext.Provider value={{ showToast }}>
      {children}
      <div style={{
        position: 'fixed',
        top: '20px',
        right: '24px',
        zIndex: 99999,
        display: 'flex',
        flexDirection: 'column',
        gap: '12px',
        maxWidth: '380px',
        pointerEvents: 'none'
      }}>
        {toasts.map(toast => {
          let bg = 'rgba(16, 185, 129, 0.15)';
          let border = '1px solid rgba(16, 185, 129, 0.4)';
          let color = '#10b981';
          let Icon = CheckCircle;

          if (toast.type === 'error') {
            bg = 'rgba(239, 68, 68, 0.15)';
            border = '1px solid rgba(239, 68, 68, 0.4)';
            color = '#ef4444';
            Icon = AlertCircle;
          } else if (toast.type === 'warning' || toast.type === 'info') {
            bg = 'rgba(59, 130, 246, 0.15)';
            border = '1px solid rgba(59, 130, 246, 0.4)';
            color = '#3b82f6';
            Icon = Info;
          }

          return (
            <div
              key={toast.id}
              className="toast-anim"
              style={{
                background: '#1e293b',
                backgroundImage: `linear-gradient(to right, ${bg}, rgba(30, 41, 59, 0.95))`,
                border: border,
                borderRadius: '12px',
                padding: '14px 18px',
                color: '#f8fafc',
                boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.5), 0 8px 10px -6px rgba(0, 0, 0, 0.3)',
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                backdropFilter: 'blur(12px)',
                pointerEvents: 'auto',
                fontSize: '0.9rem',
                fontWeight: 500
              }}
            >
              <Icon size={22} color={color} style={{ flexShrink: 0 }} />
              <div style={{ flexGrow: 1, lineHeight: 1.4, color: '#f8fafc' }}>
                {toast.message}
              </div>
              <button
                onClick={() => removeToast(toast.id)}
                style={{
                  background: 'none',
                  border: 'none',
                  color: 'var(--text-secondary)',
                  cursor: 'pointer',
                  padding: '2px',
                  display: 'flex',
                  alignItems: 'center'
                }}
              >
                <X size={16} />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error('useToast must be used within a ToastProvider');
  }
  return context.showToast;
}
