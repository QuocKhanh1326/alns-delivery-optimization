import React, { useEffect, useState } from 'react';
import { Truck, Plus, Trash2, Phone, Shield, Cpu, Activity, UserPlus } from 'lucide-react';
import api from '../services/api';

export default function Fleet() {
  const [drivers, setDrivers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const [showAddForm, setShowAddForm] = useState(false);
  const [driverName, setDriverName] = useState('');
  const [phone, setPhone] = useState('');
  const [licensePlate, setLicensePlate] = useState('');
  const [vehicleCapacity, setVehicleCapacity] = useState('100');
  const [username, setUsername] = useState('');

  const fetchDrivers = async () => {
    setLoading(true);
    setError('');
    try {
      const response = await api.get('/taixe/');
      setDrivers(response.data);
    } catch (err) {
      console.error(err);
      setError("Không thể tải danh sách tài xế từ Backend.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDrivers();
  }, []);

  const handleDeleteDriver = async (id) => {
    if (!window.confirm(`Bạn có chắc chắn muốn xóa tài xế này khỏi hệ thống?`)) return;
    try {
      await api.delete(`/taixe/${id}/`);
      setDrivers(prev => prev.filter(d => d.id !== id));
      alert("Đã xóa tài xế thành công.");
    } catch (err) {
      console.error(err);
      alert("Lỗi khi xóa tài xế. Vui lòng thử lại.");
    }
  };

  const handleCreateDriver = async (e) => {
    e.preventDefault();
    setError('');

    try {
      const xeRes = await api.post('/xe/', {
        bien_so_xe: licensePlate,
        loai_xe: 'XE_MAY',
        tai_trong_toi_da: parseFloat(vehicleCapacity),
        trang_thai: 'HOAT_DONG'
      });
      const xeId = xeRes.data.id;

      const userRes = await api.post('/nguoidung/', {
        username: username,
        password: 'password123',
        ho_ten: driverName,
        vai_tro: 'TAI_XE'
      });
      const userId = userRes.data.id;

      await api.post('/taixe/', {
        nguoi_dung: userId,
        ho_ten: driverName,
        so_dien_thoai: phone,
        xe: xeId,
        trang_thai: 'TRUC_TUYEN',
        lat: 10.0299,
        lng: 105.7684
      });

      alert("Đã thêm tài xế và phương tiện mới thành công!");
      setShowAddForm(false);
      
      setDriverName('');
      setPhone('');
      setLicensePlate('');
      setVehicleCapacity('100');
      setUsername('');

      fetchDrivers();
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || "Gặp lỗi trong quá trình khởi tạo tài xế mới.");
    }
  };

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <div>
          <h1 style={styles.title}>Quản Lý Đội Xe & Tài Xế</h1>
          <p style={styles.subtitle}>Danh sách các phương tiện vận tải và tài xế giao nhận trực thuộc hệ thống.</p>
        </div>

        <button onClick={() => setShowAddForm(!showAddForm)} className="btn-primary" style={styles.addBtn}>
          <UserPlus size={18} />
          <span>{showAddForm ? "Hủy Form Thêm" : "Thêm Tài Xế Mới"}</span>
        </button>
      </div>

      {error && (
        <div style={styles.errorAlert}>
          <span>{error}</span>
        </div>
      )}

      {showAddForm && (
        <div className="glass-panel animated-fade-in" style={styles.formContainer}>
          <h3 style={styles.formTitle}>Đăng Ký Tài Xế & Phương Tiện Mới</h3>
          <form onSubmit={handleCreateDriver} style={styles.form}>
            <div style={styles.formGrid}>
              <div style={styles.formGroup}>
                <label style={styles.label}>Tên tài xế</label>
                <input
                  type="text"
                  placeholder="Ví dụ: Nguyễn Văn Tài"
                  value={driverName}
                  onChange={(e) => setDriverName(e.target.value)}
                  required
                />
              </div>

              <div style={styles.formGroup}>
                <label style={styles.label}>Số điện thoại</label>
                <input
                  type="text"
                  placeholder="Ví dụ: 0912345678"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  required
                />
              </div>

              <div style={styles.formGroup}>
                <label style={styles.label}>Tên đăng nhập hệ thống</label>
                <input
                  type="text"
                  placeholder="Ví dụ: driver_new"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  required
                />
              </div>

              <div style={styles.formGroup}>
                <label style={styles.label}>Biển số xe máy</label>
                <input
                  type="text"
                  placeholder="Ví dụ: 65A-99999"
                  value={licensePlate}
                  onChange={(e) => setLicensePlate(e.target.value)}
                  required
                />
              </div>

              <div style={styles.formGroup}>
                <label style={styles.label}>Tải trọng tối đa của xe (kg)</label>
                <input
                  type="number"
                  value={vehicleCapacity}
                  onChange={(e) => setVehicleCapacity(e.target.value)}
                  required
                />
              </div>
            </div>

            <button type="submit" className="btn-primary" style={styles.submitBtn}>
              <Plus size={18} />
              <span>Đăng ký Tài Xế</span>
            </button>
          </form>
        </div>
      )}

      {loading ? (
        <p style={{ textAlign: 'center', color: 'var(--text-secondary)' }}>Đang tải danh sách tài xế...</p>
      ) : drivers.length === 0 ? (
        <div className="glass-panel" style={styles.empty}>
          <Truck size={48} color="var(--text-secondary)" style={{ marginBottom: '12px' }} />
          <p style={{ color: 'var(--text-secondary)' }}>Chưa có tài xế nào trong hệ thống.</p>
        </div>
      ) : (
        <div style={styles.grid}>
          {drivers.map(drv => {
            const isOnline = drv.trang_thai === 'TRUC_TUYEN';
            const statusColor = isOnline ? 'var(--color-success)' : 'var(--color-danger)';
            const statusLabel = isOnline ? 'Đang Hoạt Động (Trực Tuyến)' : 'Ngoại Tuyến';

            return (
              <div key={drv.id} className="glass-panel glass-card animated-fade-in" style={styles.card}>
                <div style={styles.cardHeader}>
                  <div style={styles.avatarBg}>
                    <span style={styles.avatarText}>{drv.ho_ten?.charAt(0)}</span>
                  </div>
                  <div style={styles.meta}>
                    <h3 style={styles.name}>{drv.ho_ten}</h3>
                    <span style={styles.usernameText}>Tài khoản: @{drv.nguoi_dung_name || 'Chưa liên kết'}</span>
                  </div>
                </div>

                <div style={styles.divider}></div>

                <div style={styles.details}>
                  <div style={styles.detailRow}>
                    <Phone size={16} color="var(--text-secondary)" />
                    <span style={styles.detailText}>SĐT: {drv.so_dien_thoai}</span>
                  </div>

                  <div style={styles.detailRow}>
                    <Truck size={16} color="var(--text-secondary)" />
                    <span style={styles.detailText}>
                      Xe: <strong>{drv.xe_bien_so || 'Chưa liên kết'}</strong> (Max: 100 kg)
                    </span>
                  </div>

                  <div style={styles.detailRow}>
                    <Activity size={16} color="var(--text-secondary)" />
                    <span style={styles.detailText}>
                      Tình trạng đi làm: 
                      <select
                        value={drv.tinh_trang_lam_viec || 'DANG_LAM_VIEC'}
                        onChange={async (e) => {
                          const newWorkStatus = e.target.value;
                          try {
                            await api.patch(`/taixe/${drv.id}/`, { tinh_trang_lam_viec: newWorkStatus });
                            setDrivers(prev => prev.map(d => d.id === drv.id ? { ...d, tinh_trang_lam_viec: newWorkStatus } : d));
                          } catch (err) {
                            console.error(err);
                            alert("Lỗi khi cập nhật tình trạng làm việc.");
                          }
                        }}
                        style={{
                          marginLeft: '8px',
                          background: 'var(--bg-secondary)',
                          color: drv.tinh_trang_lam_viec === 'NGHI_PHEP' ? 'var(--color-warning)' : drv.tinh_trang_lam_viec === 'TAM_NGUNG' ? 'var(--text-secondary)' : 'var(--color-success)',
                          border: '1px solid var(--border-glass)',
                          borderRadius: '6px',
                          padding: '2px 6px',
                          fontSize: '0.8rem',
                          cursor: 'pointer'
                        }}
                      >
                        <option value="DANG_LAM_VIEC">🟢 Đang đi làm</option>
                        <option value="NGHI_PHEP">🟡 Nghỉ phép</option>
                        <option value="TAM_NGUNG">⚪ Tạm ngừng</option>
                      </select>
                    </span>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', flexWrap: 'nowrap', whiteSpace: 'nowrap', gap: '8px' }}>
                    <span style={styles.detailText}>
                      Ca làm việc: <strong>{drv.gio_bat_dau_ca || '07:30:00'} - {drv.gio_ket_thuc_ca || '17:30:00'}</strong>
                    </span>
                    <select
                      value={
                        (drv.gio_ket_thuc_ca && drv.gio_ket_thuc_ca <= '12:30:00') ? 'CA_SANG' :
                        (drv.gio_bat_dau_ca && drv.gio_bat_dau_ca >= '12:30:00') ? 'CA_CHIEU' : 'CA_FULL'
                      }
                      onChange={async (e) => {
                        const shiftType = e.target.value;
                        let gio_bat_dau = '07:30:00';
                        let gio_ket_thuc = '17:30:00';
                        if (shiftType === 'CA_SANG') {
                          gio_bat_dau = '07:00:00';
                          gio_ket_thuc = '12:00:00';
                        } else if (shiftType === 'CA_CHIEU') {
                          gio_bat_dau = '13:00:00';
                          gio_ket_thuc = '18:00:00';
                        }
                        try {
                          await api.patch(`/taixe/${drv.id}/`, {
                            gio_bat_dau_ca: gio_bat_dau,
                            gio_ket_thuc_ca: gio_ket_thuc
                          });
                          setDrivers(prev => prev.map(d => d.id === drv.id ? { 
                            ...d, 
                            gio_bat_dau_ca: gio_bat_dau, 
                            gio_ket_thuc_ca: gio_ket_thuc 
                          } : d));
                        } catch (err) {
                          console.error(err);
                          alert("Lỗi khi cập nhật ca làm việc.");
                        }
                      }}
                      style={{
                        background: 'var(--bg-secondary)',
                        color: 'var(--text-primary)',
                        border: '1px solid var(--border-glass)',
                        borderRadius: '6px',
                        padding: '2px 6px',
                        fontSize: '0.8rem',
                        cursor: 'pointer'
                      }}
                    >
                      <option value="CA_FULL">Ca Cả Ngày</option>
                      <option value="CA_SANG">Ca Sáng</option>
                      <option value="CA_CHIEU">Ca Chiều</option>
                    </select>
                  </div>
                </div>

                <div style={styles.actionRow}>
                  <button 
                    onClick={() => handleDeleteDriver(drv.id)} 
                    className="btn-danger" 
                    style={styles.deleteBtn}
                  >
                    <Trash2 size={15} />
                    <span>Xóa tài xế</span>
                  </button>
                </div>

              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

const styles = {
  container: {
    padding: '24px 24px 24px 300px',
    minHeight: '100vh',
    display: 'flex',
    flexDirection: 'column',
    gap: '24px',
  },
  header: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    borderBottom: '1px solid var(--border-glass)',
    paddingBottom: '16px',
  },
  title: {
    fontSize: '1.5rem',
    fontWeight: '800',
    color: 'var(--text-primary)',
  },
  subtitle: {
    fontSize: '0.85rem',
    color: 'var(--text-secondary)',
    marginTop: '4px',
  },
  addBtn: {
    padding: '12px 20px',
  },
  errorAlert: {
    background: 'rgba(239, 68, 68, 0.1)',
    border: '1px solid rgba(239, 68, 68, 0.2)',
    borderRadius: '8px',
    padding: '12px 16px',
    color: 'var(--color-danger)',
    fontSize: '0.9rem',
  },
  formContainer: {
    padding: '28px',
  },
  formTitle: {
    fontSize: '1.1rem',
    fontWeight: '700',
    marginBottom: '20px',
  },
  form: {
    display: 'flex',
    flexDirection: 'column',
    gap: '24px',
  },
  formGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
    gap: '20px',
  },
  formGroup: {
    display: 'flex',
    flexDirection: 'column',
    gap: '6px',
  },
  label: {
    fontSize: '0.82rem',
    color: 'var(--text-secondary)',
    fontWeight: '600',
  },
  submitBtn: {
    alignSelf: 'flex-start',
    padding: '12px 28px',
    fontWeight: '600',
  },
  empty: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    padding: '60px 20px',
    textAlign: 'center',
  },
  grid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))',
    gap: '24px',
  },
  card: {
    padding: '20px',
    display: 'flex',
    flexDirection: 'column',
    gap: '12px',
  },
  cardHeader: {
    display: 'flex',
    alignItems: 'center',
    gap: '16px',
  },
  avatarBg: {
    width: '48px',
    height: '48px',
    borderRadius: '12px',
    background: 'linear-gradient(135deg, var(--color-primary), var(--color-cyan))',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    boxShadow: '0 4px 10px rgba(59, 130, 246, 0.2)',
  },
  avatarText: {
    fontSize: '1.3rem',
    fontWeight: '700',
    color: 'white',
  },
  meta: {
    display: 'flex',
    flexDirection: 'column',
  },
  name: {
    fontSize: '1.05rem',
    fontWeight: '700',
    color: 'var(--text-primary)',
  },
  usernameText: {
    fontSize: '0.78rem',
    color: 'var(--text-secondary)',
    marginTop: '2px',
  },
  divider: {
    height: '1px',
    background: 'var(--border-glass)',
  },
  details: {
    display: 'flex',
    flexDirection: 'column',
    gap: '10px',
  },
  detailRow: {
    display: 'flex',
    alignItems: 'center',
    gap: '10px',
  },
  detailText: {
    fontSize: '0.85rem',
    color: 'var(--text-secondary)',
  },
  actionRow: {
    display: 'flex',
    justifyContent: 'flex-end',
    marginTop: '8px',
  },
  deleteBtn: {
    padding: '6px 12px',
    fontSize: '0.8rem',
  }
};
