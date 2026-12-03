import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import Navbar from './components/Navbar';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import Orders from './pages/Orders';
import Fleet from './pages/Fleet';
import Analytics from './pages/Analytics';
import CustomerTrack from './pages/CustomerTrack';
import { ToastProvider } from './context/ToastContext';

function AppContent() {
  const location = useLocation();
  const isNavbarHidden = location.pathname === '/login' || location.pathname === '/track';

  return (
    <div style={{ display: 'flex', minHeight: '100vh', width: '100vw', backgroundColor: 'var(--bg-primary)' }}>
      {!isNavbarHidden && <Navbar />}
      
      <main style={{ flexGrow: 1, minWidth: 0 }}>
        <Routes>
          <Route path="/" element={<Navigate to="/login" replace />} />
          <Route path="/login" element={<Login />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/orders" element={<Orders />} />
          <Route path="/fleet" element={<Fleet />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/track" element={<CustomerTrack />} />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </main>
    </div>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <Router>
        <AppContent />
      </Router>
    </ToastProvider>
  );
}
