import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { Map, Package, Truck, LogIn, LogOut, Navigation, BarChart3 } from 'lucide-react';
import api from '../services/api';

export default function Navbar() {
  const navigate = useNavigate();
  const userJson = sessionStorage.getItem('user');
  const user = userJson ? JSON.parse(userJson) : null;

  const handleLogout = async () => {
    try {
      sessionStorage.removeItem('user');
      navigate('/login');
    } catch (err) {
      console.error("Lỗi đăng xuất:", err);
    }
  };

  return (
    <aside className="glass-panel" style={styles.sidebar}>
      <div style={styles.logoContainer}>
        <Navigation size={28} color="var(--color-primary)" style={styles.logoIcon} />
        <h2 style={styles.logoText}>VRP CẦN THƠ</h2>
      </div>

      <nav style={styles.nav}>
        <NavLink 
          to="/dashboard" 
          style={({ isActive }) => ({
            ...styles.navLink,
            color: isActive ? 'var(--text-primary)' : 'var(--text-secondary)',
            background: isActive ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
            borderColor: isActive ? 'var(--color-primary)' : 'transparent',
          })}
        >
          <Map size={20} />
          <span>Bản đồ Giám sát</span>
        </NavLink>

        <NavLink 
          to="/orders" 
          style={({ isActive }) => ({
            ...styles.navLink,
            color: isActive ? 'var(--text-primary)' : 'var(--text-secondary)',
            background: isActive ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
            borderColor: isActive ? 'var(--color-primary)' : 'transparent',
          })}
        >
          <Package size={20} />
          <span>Quản lý Đơn hàng</span>
        </NavLink>

        <NavLink 
          to="/fleet" 
          style={({ isActive }) => ({
            ...styles.navLink,
            color: isActive ? 'var(--text-primary)' : 'var(--text-secondary)',
            background: isActive ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
            borderColor: isActive ? 'var(--color-primary)' : 'transparent',
          })}
        >
          <Truck size={20} />
          <span>Quản lý Đội xe</span>
        </NavLink>

        <NavLink 
          to="/analytics" 
          style={({ isActive }) => ({
            ...styles.navLink,
            color: isActive ? 'var(--text-primary)' : 'var(--text-secondary)',
            background: isActive ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
            borderColor: isActive ? 'var(--color-primary)' : 'transparent',
          })}
        >
          <BarChart3 size={20} />
          <span>Thống kê & Báo cáo</span>
        </NavLink>
      </nav>

      <div style={styles.footer}>
        {user ? (
          <div style={styles.userInfo}>
            <div style={styles.userMeta}>
              <span style={styles.userName}>{user.ho_ten}</span>
              <span style={styles.userRole}>{user.vai_tro === 'ADMIN' ? 'Điều phối viên' : 'Tài xế'}</span>
            </div>
            <button onClick={handleLogout} className="btn-secondary" style={styles.logoutBtn}>
              <LogOut size={16} />
              <span>Đăng xuất</span>
            </button>
          </div>
        ) : (
          <NavLink 
            to="/login" 
            style={({ isActive }) => ({
              ...styles.navLink,
              color: isActive ? 'var(--text-primary)' : 'var(--text-secondary)',
              background: isActive ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
              borderColor: isActive ? 'var(--color-primary)' : 'transparent',
              justifyContent: 'center',
            })}
          >
            <LogIn size={20} />
            <span>Đăng nhập</span>
          </NavLink>
        )}
      </div>
    </aside>
  );
}

const styles = {
  sidebar: {
    width: '260px',
    height: '96vh',
    position: 'fixed',
    top: '2vh',
    left: '20px',
    display: 'flex',
    flexDirection: 'column',
    padding: '24px 16px',
    zIndex: 100,
  },
  logoContainer: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
    paddingBottom: '24px',
    borderBottom: '1px solid var(--border-glass)',
    marginBottom: '24px',
  },
  logoIcon: {
    filter: 'drop-shadow(0 0 8px rgba(59, 130, 246, 0.5))',
  },
  logoText: {
    fontSize: '1.25rem',
    fontWeight: '700',
    letterSpacing: '1px',
    background: 'linear-gradient(135deg, var(--text-primary), var(--text-secondary))',
    WebkitBackgroundClip: 'text',
    WebkitTextFillColor: 'transparent',
  },
  nav: {
    display: 'flex',
    flexDirection: 'column',
    gap: '8px',
    flexGrow: 1,
  },
  navLink: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
    padding: '12px 16px',
    textDecoration: 'none',
    borderRadius: '10px',
    fontSize: '0.95rem',
    fontWeight: '500',
    borderLeft: '3px solid transparent',
    transition: 'all 0.2s ease',
  },
  footer: {
    borderTop: '1px solid var(--border-glass)',
    paddingTop: '20px',
    marginTop: 'auto',
  },
  userInfo: {
    display: 'flex',
    flexDirection: 'column',
    gap: '12px',
  },
  userMeta: {
    display: 'flex',
    flexDirection: 'column',
    paddingLeft: '8px',
  },
  userName: {
    fontSize: '0.95rem',
    fontWeight: '600',
    color: 'var(--text-primary)',
  },
  userRole: {
    fontSize: '0.8rem',
    color: 'var(--text-secondary)',
    marginTop: '2px',
  },
  logoutBtn: {
    width: '100%',
    padding: '10px',
    fontSize: '0.9rem',
  }
};
