import React, { useEffect, useState } from 'react';
import { Package, Plus, Trash2, MapPin, Calendar, Clock, DollarSign, ArrowRight, History, CheckCircle } from 'lucide-react';
import api from '../services/api';
import { useToast } from '../context/ToastContext';

export default function Orders() {
  const showToast = useToast();
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(false);
  const [filter, setFilter] = useState('ALL');
  const [error, setError] = useState('');

  const [showAddForm, setShowAddForm] = useState(false);
  const [customerName, setCustomerName] = useState('');
  const [customerPhone, setCustomerPhone] = useState('');
  const [deliveryAddress, setDeliveryAddress] = useState('');
  const [lat, setLat] = useState('10.035');
  const [lng, setLng] = useState('105.772');
  const [demand, setDemand] = useState('15');
  const [codAmount, setCodAmount] = useState('100000');
  const [paymentMethod, setPaymentMethod] = useState('COD');
  
  const [customTimeFrom, setCustomTimeFrom] = useState('08:00');
  const [customTimeTo, setCustomTimeTo] = useState('12:00');

  const [showHistoryModal, setShowHistoryModal] = useState(false);
  const [selectedOrderId, setSelectedOrderId] = useState(null);
  const [orderHistory, setOrderHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  const handleShowHistory = async (orderId) => {
    setSelectedOrderId(orderId);
    setShowHistoryModal(true);
    setHistoryLoading(true);
    try {
      const res = await api.get(`/nhatkydonhang/?don_hang=${orderId}`);
      setOrderHistory(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setHistoryLoading(false);
    }
  };

  const fetchOrders = async () => {
    setLoading(true);
    setError('');
    try {
      const response = await api.get('/donhang/');
      setOrders(response.data);
    } catch (err) {
      console.error(err);
      setError("Không thể tải danh sách đơn hàng từ Backend.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchOrders();
  }, []);

  const handleDeleteOrder = async (id) => {
    if (!window.confirm(`Bạn có chắc chắn muốn xóa đơn hàng #${id} không?`)) return;
    try {
      await api.delete(`/donhang/${id}/`);
      setOrders(prev => prev.filter(o => o.id !== id));
      showToast(`Đã xóa đơn hàng #${id} thành công.`, "success");
    } catch (err) {
      console.error(err);
      showToast("Lỗi khi xóa đơn hàng.", "error");
    }
  };

  const handleCreateOrder = async (e) => {
    e.preventDefault();
    setError('');

    try {
      const khRes = await api.post('/khachhang/', {
        ho_ten: customerName,
        so_dien_thoai: customerPhone,
        dia_chi: deliveryAddress
      });
      const customerId = khRes.data.id;

      const tomorrow = new Date();
      tomorrow.setDate(tomorrow.getDate() + 1);
      const year = tomorrow.getFullYear();
      const month = String(tomorrow.getMonth() + 1).padStart(2, '0');
      const day = String(tomorrow.getDate()).padStart(2, '0');
      
      const timeFrom = `${year}-${month}-${day}T${customTimeFrom}:00`;
      const timeTo = `${year}-${month}-${day}T${customTimeTo}:00`;

      await api.post('/donhang/', {
        khach_hang: customerId,
        dia_chi_giao: deliveryAddress,
        lat: parseFloat(lat),
        lng: parseFloat(lng),
        khoi_luong: Math.round(parseFloat(demand)) || 1,
        thoi_gian_tu: timeFrom,
        thoi_gian_den: timeTo,
        tien_cod: parseFloat(codAmount),
        hinh_thuc_thanh_toan: paymentMethod,
        thoi_gian_phuc_vu: 180,
        trang_thai: 'CHO_XU_LY'
      });

      showToast("Đã tạo đơn hàng mới thành công!", "success");
      setShowAddForm(false);
      
      setCustomerName('');
      setCustomerPhone('');
      setDeliveryAddress('');
      setLat('10.035');
      setLng('105.772');
      setDemand('15');
      setCodAmount('100000');
      
      fetchOrders();
    } catch (err) {
      console.error(err);
      const errMsg = err.response?.data?.detail || "Gặp lỗi trong quá trình tạo đơn hàng.";
      setError(errMsg);
      showToast(errMsg, "error");
    }
  };

  const filteredOrders = orders.filter(order => {
    if (filter === 'ALL') return true;
    return order.trang_thai === filter;
  });

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <div>
          <h1 style={styles.title}>Quản Lý Đơn Hàng</h1>
          <p style={styles.subtitle}>Hiển thị danh sách và tạo mới các đơn hàng giao nhận chặng cuối.</p>
        </div>

        <button onClick={() => setShowAddForm(!showAddForm)} className="btn-primary" style={styles.addBtn}>
          <Plus size={18} />
          <span>{showAddForm ? "Hủy Form Thêm" : "Thêm Đơn Hàng Mới"}</span>
        </button>
      </div>

      {error && (
        <div style={styles.errorAlert}>
          <span>{error}</span>
        </div>
      )}

      {showAddForm && (
        <div className="glass-panel animated-fade-in" style={styles.formContainer}>
          <h3 style={styles.formTitle}>Nhập Thông Tin Đơn Hàng Mới</h3>
          <form onSubmit={handleCreateOrder} style={styles.form}>
            <div style={styles.formGrid}>
              <div style={styles.formGroup}>
                <label style={styles.label}>Tên khách hàng</label>
                <input
                  type="text"
                  placeholder="Ví dụ: Nguyễn Văn A"
                  value={customerName}
                  onChange={(e) => setCustomerName(e.target.value)}
                  required
                />
              </div>

              <div style={styles.formGroup}>
                <label style={styles.label}>Số điện thoại</label>
                <input
                  type="text"
                  placeholder="Ví dụ: 0912345678"
                  value={customerPhone}
                  onChange={(e) => setCustomerPhone(e.target.value)}
                  required
                />
              </div>

              <div style={styles.formGroup} className="full-width">
                <label style={styles.label}>Địa chỉ giao hàng</label>
                <input
                  type="text"
                  placeholder="Ví dụ: 120 Đường 30 Tháng 4, Hưng Lợi, Ninh Kiều, Cần Thơ"
                  value={deliveryAddress}
                  onChange={(e) => setDeliveryAddress(e.target.value)}
                  required
                />
              </div>

              <div style={styles.formGroup}>
                <label style={styles.label}>Vĩ độ GPS (Latitude)</label>
                <input
                  type="number"
                  step="0.000001"
                  value={lat}
                  onChange={(e) => setLat(e.target.value)}
                  required
                />
              </div>

              <div style={styles.formGroup}>
                <label style={styles.label}>Kinh độ GPS (Longitude)</label>
                <input
                  type="number"
                  step="0.000001"
                  value={lng}
                  onChange={(e) => setLng(e.target.value)}
                  required
                />
              </div>

              <div style={styles.formGroup}>
                <label style={styles.label}>Khối lượng hàng (kg)</label>
                <input
                  type="number"
                  step="0.1"
                  value={demand}
                  onChange={(e) => setDemand(e.target.value)}
                  required
                />
              </div>

              <div style={styles.formGroup}>
                <label style={styles.label}>Số tiền thu hộ COD (VNĐ)</label>
                <input
                  type="number"
                  value={codAmount}
                  onChange={(e) => setCodAmount(e.target.value)}
                  required
                />
              </div>

              <div style={styles.formGroup}>
                <label style={styles.label}>Hình thức thanh toán</label>
                <select value={paymentMethod} onChange={(e) => setPaymentMethod(e.target.value)}>
                  <option value="COD">Thu hộ tiền mặt (COD)</option>
                  <option value="ONLINE">Đã thanh toán trước (Online)</option>
                </select>
              </div>

              <div style={styles.formGroup}>
                <label style={styles.label}>Giờ bắt đầu hẹn giao (Ready Time)</label>
                <input
                  type="time"
                  value={customTimeFrom}
                  onChange={(e) => setCustomTimeFrom(e.target.value)}
                  required
                />
              </div>

              <div style={styles.formGroup}>
                <label style={styles.label}>Hạn chót giao hàng (Due Date)</label>
                <input
                  type="time"
                  value={customTimeTo}
                  onChange={(e) => setCustomTimeTo(e.target.value)}
                  required
                />
              </div>
            </div>

            <button type="submit" className="btn-primary" style={styles.submitBtn}>
              <Plus size={18} />
              <span>Tạo Mới & Đưa Vào Hàng Đợi</span>
            </button>
          </form>
        </div>
      )}

      <div style={styles.filterBar}>
        {[
          { key: 'ALL', label: 'Tất Cả Đơn' },
          { key: 'CHO_XU_LY', label: 'Chờ Xếp Tuyến' },
          { key: 'DA_PHAN_CONG', label: 'Đã Xếp Tuyến' },
          { key: 'DA_GIAO', label: 'Đã Giao Xong' }
        ].map(tab => (
          <button
            key={tab.key}
            onClick={() => setFilter(tab.key)}
            className="btn-secondary"
            style={{
              ...styles.filterTab,
              borderColor: filter === tab.key ? 'var(--color-primary)' : 'var(--border-glass)',
              background: filter === tab.key ? 'rgba(59, 130, 246, 0.1)' : 'transparent',
              color: filter === tab.key ? 'var(--text-primary)' : 'var(--text-secondary)'
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {loading ? (
        <p style={{ textAlign: 'center', color: 'var(--text-secondary)' }}>Đang tải danh sách...</p>
      ) : filteredOrders.length === 0 ? (
        <div className="glass-panel" style={styles.empty}>
          <Package size={48} color="var(--text-secondary)" style={{ marginBottom: '12px' }} />
          <p style={{ color: 'var(--text-secondary)' }}>Không tìm thấy đơn hàng nào ở trạng thái này.</p>
        </div>
      ) : (
        <div style={styles.grid}>
          {filteredOrders.map(order => {
            const timeFromStr = new Date(order.thoi_gian_tu).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
            const timeToStr = new Date(order.thoi_gian_den).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
            const dateStr = new Date(order.thoi_gian_tu).toLocaleDateString('vi-VN');

            let badgeBg = 'rgba(245, 158, 11, 0.15)';
            let badgeColor = 'var(--color-warning)';
            let statusText = 'Chờ xử lý';
            
            if (order.trang_thai === 'DA_PHAN_CONG') {
              badgeBg = 'rgba(59, 130, 246, 0.15)';
              badgeColor = 'var(--color-primary)';
              statusText = 'Đã phân tuyến';
            } else if (order.trang_thai === 'DA_GIAO') {
              badgeBg = 'rgba(16, 185, 129, 0.15)';
              badgeColor = 'var(--color-success)';
              statusText = 'Đã giao';
            }

            return (
              <div key={order.id} className="glass-panel glass-card animated-fade-in" style={styles.orderCard}>
                <div style={styles.orderHeader}>
                  <span style={styles.orderId}>ĐƠN #{order.id}</span>
                  <span style={{ ...styles.statusBadge, background: badgeBg, color: badgeColor }}>
                    {statusText}
                  </span>
                </div>

                <div style={styles.customerName}>
                  {order.khach_hang_name || 'Khách hàng lẻ'}
                </div>
                <div style={styles.customerPhone}>
                  📞 {order.khach_hang_sdt || 'Chưa cung cấp SĐT'}
                </div>

                <div style={styles.metaRow}>
                  <MapPin size={16} color="var(--text-secondary)" />
                  <span style={styles.metaText}>{order.dia_chi_giao}</span>
                </div>

                <div style={styles.coordinateText}>
                  GPS: {order.lat?.toFixed(5)}, {order.lng?.toFixed(5)}
                </div>

                <div style={styles.divider}></div>

                <div style={styles.detailsGrid}>
                  <div style={styles.detailBox}>
                    <Package size={14} color="var(--text-secondary)" />
                    <span style={styles.detailValue}>{order.khoi_luong} kg</span>
                  </div>

                  <div style={styles.detailBox}>
                    <Calendar size={14} color="var(--text-secondary)" />
                    <span style={styles.detailValue}>{dateStr}</span>
                  </div>

                  <div style={styles.detailBox}>
                    <Clock size={14} color="var(--text-secondary)" />
                    <span style={styles.detailValue}>{timeFromStr} - {timeToStr}</span>
                  </div>

                  <div style={styles.detailBox}>
                    <DollarSign size={14} color="var(--text-secondary)" />
                    <span style={styles.detailValue}>{order.tien_cod?.toLocaleString()} đ ({order.hinh_thuc_thanh_toan})</span>
                  </div>
                </div>

                {order.trang_thai === 'DA_GIAO' && (
                  <div style={{
                    marginTop: '10px',
                    padding: '10px',
                    background: 'rgba(16, 185, 129, 0.08)',
                    border: '1px solid rgba(16, 185, 129, 0.25)',
                    borderRadius: '8px',
                    fontSize: '0.78rem',
                    color: 'var(--color-success)',
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    gap: '8px'
                  }}>
                    <div style={{ fontWeight: '600', display: 'flex', alignItems: 'center', gap: '6px', width: '100%' }}>
                      <CheckCircle size={14} />
                      <span>Ảnh Xác Nhận Đã Giao Hàng</span>
                    </div>
                    {order.anh_bang_chung ? (
                      <div style={{
                        display: 'inline-block',
                        background: 'rgba(0,0,0,0.3)',
                        borderRadius: '8px',
                        padding: '3px',
                        border: '1px solid rgba(255, 255, 255, 0.1)',
                        maxWidth: '100%'
                      }}>
                        <img
                          src={order.anh_bang_chung.startsWith('http') ? order.anh_bang_chung : `http://localhost:8000${order.anh_bang_chung.startsWith('/') ? '' : '/'}${order.anh_bang_chung}`}
                          alt="Ảnh xác nhận giao hàng"
                          onError={(e) => {
                            e.target.parentElement.style.display = 'none';
                            if (e.target.parentElement.nextSibling) e.target.parentElement.nextSibling.style.display = 'block';
                          }}
                          style={{ maxWidth: '100%', width: 'auto', height: 'auto', maxHeight: '300px', display: 'block', borderRadius: '6px', cursor: 'pointer' }}
                          onClick={() => window.open(order.anh_bang_chung.startsWith('http') ? order.anh_bang_chung : `http://localhost:8000${order.anh_bang_chung.startsWith('/') ? '' : '/'}${order.anh_bang_chung}`, '_blank')}
                        />
                      </div>
                    ) : null}
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', display: order.anh_bang_chung ? 'none' : 'block' }}>
                      📸 Đã chụp ảnh xác nhận & ký nhận bởi bưu tá giao hàng
                    </span>
                  </div>
                )}

                <div style={{ ...styles.actionRow, display: 'flex', gap: '10px', marginTop: '12px' }}>
                  <button
                    onClick={() => handleShowHistory(order.id)}
                    className="btn-secondary"
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '6px',
                      padding: '8px 12px',
                      fontSize: '0.8rem',
                      flex: 1,
                      cursor: 'pointer',
                      borderRadius: '8px',
                      border: '1px solid var(--border-glass)',
                      background: 'rgba(255, 255, 255, 0.05)',
                      color: 'var(--text-primary)'
                    }}
                  >
                    <History size={14} />
                    <span>Lịch sử</span>
                  </button>
                  <button 
                    onClick={() => handleDeleteOrder(order.id)} 
                    className="btn-danger" 
                    style={{ ...styles.deleteBtn, padding: '8px 12px', flex: 1 }}
                  >
                    <Trash2 size={15} />
                    <span>Xóa đơn</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {showHistoryModal && (
        <div style={styles.modalOverlay} onClick={() => setShowHistoryModal(false)}>
          <div style={styles.modalContent} onClick={e => e.stopPropagation()}>
            <h3 style={styles.modalTitle}>Nhat Ky Hanh Trinh Don Hang #{selectedOrderId}</h3>
            
            {historyLoading ? (
              <p style={{ textAlign: 'center', color: 'var(--text-secondary)' }}>Đang tai lich su...</p>
            ) : orderHistory.length === 0 ? (
              <p style={{ textAlign: 'center', color: 'var(--text-secondary)' }}>Chua ghi nhan nhat ky nao cho don hang nay.</p>
            ) : (
              <div style={styles.timeline}>
                {orderHistory.map((log) => {
                  const logTime = new Date(log.thoi_gian_cap_nhat).toLocaleString('vi-VN');
                  return (
                    <div key={log.id} style={styles.timelineItem}>
                      <div style={styles.timelineDot}></div>
                      <div style={styles.timelineContent}>
                        <div style={styles.timelineHeader}>
                          <span style={styles.timelineTime}>{logTime}</span>
                        </div>
                        <div style={styles.timelineStatus}>
                          Trang thai: <strong style={{ color: 'var(--color-primary)' }}>{log.trang_thai}</strong>
                        </div>
                        {log.ghi_chu && (
                          <div style={styles.timelineNote}>{log.ghi_chu}</div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
            
            <button
              onClick={() => setShowHistoryModal(false)}
              className="btn-primary"
              style={styles.closeModalBtn}
            >
              Dong
            </button>
          </div>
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
  filterBar: {
    display: 'flex',
    gap: '12px',
    flexWrap: 'wrap',
  },
  filterTab: {
    padding: '10px 16px',
    fontSize: '0.85rem',
    borderWidth: '1px',
    borderStyle: 'solid',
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
    gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))',
    gap: '24px',
  },
  orderCard: {
    padding: '20px',
    display: 'flex',
    flexDirection: 'column',
    gap: '10px',
  },
  orderHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  orderId: {
    fontSize: '0.85rem',
    fontWeight: '700',
    color: 'var(--color-cyan)',
    letterSpacing: '0.5px',
  },
  statusBadge: {
    padding: '3px 8px',
    borderRadius: '6px',
    fontSize: '0.75rem',
    fontWeight: '700',
  },
  customerName: {
    fontSize: '1.1rem',
    fontWeight: '700',
    color: 'var(--text-primary)',
    marginTop: '6px',
  },
  customerPhone: {
    fontSize: '0.85rem',
    color: 'var(--text-secondary)',
  },
  metaRow: {
    display: 'flex',
    gap: '8px',
    marginTop: '4px',
  },
  metaText: {
    fontSize: '0.85rem',
    color: 'var(--text-primary)',
    display: '-webkit-box',
    WebkitLineClamp: 2,
    WebkitBoxOrient: 'vertical',
    overflow: 'hidden',
    lineHeight: '1.4',
  },
  coordinateText: {
    fontSize: '0.75rem',
    color: 'var(--text-secondary)',
    fontFamily: 'monospace',
    paddingLeft: '24px',
  },
  divider: {
    height: '1px',
    background: 'var(--border-glass)',
    margin: '8px 0',
  },
  detailsGrid: {
    display: 'grid',
    gridTemplateColumns: '1fr 1fr',
    gap: '12px 8px',
  },
  detailBox: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
  },
  detailValue: {
    fontSize: '0.82rem',
    color: 'var(--text-secondary)',
    fontWeight: '500',
    whiteSpace: 'nowrap',
    overflow: 'hidden',
    textOverflow: 'ellipsis',
  },
  actionRow: {
    display: 'flex',
    justifyContent: 'flex-end',
    marginTop: '12px',
  },
  deleteBtn: {
    padding: '6px 12px',
    fontSize: '0.8rem',
  },
  modalOverlay: {
    position: 'fixed',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(0, 0, 0, 0.6)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 1000,
  },
  modalContent: {
    background: 'rgba(30, 41, 59, 0.95)',
    backdropFilter: 'blur(10px)',
    border: '1px solid var(--border-glass)',
    borderRadius: '16px',
    padding: '24px',
    width: '90%',
    maxWidth: '500px',
    maxHeight: '80vh',
    overflowY: 'auto',
    boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.3)',
  },
  modalTitle: {
    margin: '0 0 20px 0',
    fontSize: '18px',
    fontWeight: 'bold',
    color: 'var(--text-primary)',
    borderBottom: '1px solid var(--border-glass)',
    paddingBottom: '12px',
  },
  timeline: {
    display: 'flex',
    flexDirection: 'column',
    gap: '20px',
    position: 'relative',
    paddingLeft: '20px',
    borderLeft: '2px solid var(--border-glass)',
    margin: '20px 0',
  },
  timelineItem: {
    position: 'relative',
  },
  timelineDot: {
    position: 'absolute',
    left: '-27px',
    top: '4px',
    width: '12px',
    height: '12px',
    borderRadius: '50%',
    backgroundColor: 'var(--color-primary)',
    border: '3px solid rgba(30, 41, 59, 1)',
  },
  timelineContent: {
    background: 'rgba(255, 255, 255, 0.05)',
    borderRadius: '8px',
    padding: '12px',
    border: '1px solid rgba(255, 255, 255, 0.05)',
  },
  timelineHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    fontSize: '12px',
    color: 'var(--text-secondary)',
    marginBottom: '6px',
  },
  timelineTime: {
    fontWeight: '500',
  },
  timelineActor: {
    fontStyle: 'italic',
  },
  timelineStatus: {
    fontSize: '14px',
    color: 'var(--text-primary)',
  },
  timelineNote: {
    fontSize: '13px',
    color: 'var(--text-secondary)',
    marginTop: '6px',
    background: 'rgba(0, 0, 0, 0.2)',
    padding: '6px 10px',
    borderRadius: '4px',
  },
  closeModalBtn: {
    width: '100%',
    padding: '12px',
    borderRadius: '8px',
    border: 'none',
    fontWeight: 'bold',
    cursor: 'pointer',
    marginTop: '10px',
  }
};
