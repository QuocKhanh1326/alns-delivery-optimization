import React, { useState } from 'react';
import { Search, Package, MapPin, Clock, DollarSign, AlertCircle, Compass, Truck, CheckCircle } from 'lucide-react';
import api from '../services/api';

export default function CustomerTrack() {
  const [orderIdInput, setOrderIdInput] = useState('');
  const [searchMode, setSearchMode] = useState('ID');
  const [searchResults, setSearchResults] = useState([]);
  const [orderData, setOrderData] = useState(null);
  const [routeData, setRouteData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!orderIdInput.trim()) return;
    setLoading(true);
    setError('');
    setOrderData(null);
    setRouteData(null);
    setSearchResults([]);

    try {
      if (searchMode === 'ID') {
        const ordRes = await api.get(`/donhang/${orderIdInput.trim()}/`);
        const order = ordRes.data;
        setOrderData(order);

        if (order.trang_thai !== 'CHO_XU_LY') {
          const stpRes = await api.get(`/diemdung/?don_hang=${order.id}`);
          if (stpRes.data && stpRes.data.length > 0) {
            const stop = stpRes.data[0];
            const rtRes = await api.get(`/lotrinh/${stop.lo_trinh}/`);
            const route = rtRes.data;
            setRouteData(route);
          }
        }
      } else {
        const ordsRes = await api.get(`/donhang/?so_dien_thoai=${orderIdInput.trim()}`);
        const ordersList = ordsRes.data;
        if (ordersList.length === 0) {
          setError("Không tìm thấy đơn hàng nào liên kết với số điện thoại này.");
        } else if (ordersList.length === 1) {
          const order = ordersList[0];
          setOrderData(order);
          if (order.trang_thai !== 'CHO_XU_LY') {
            const stpRes = await api.get(`/diemdung/?don_hang=${order.id}`);
            if (stpRes.data && stpRes.data.length > 0) {
              const stop = stpRes.data[0];
              const rtRes = await api.get(`/lotrinh/${stop.lo_trinh}/`);
              setRouteData(rtRes.data);
            }
          }
        } else {
          setSearchResults(ordersList);
        }
      }
    } catch (err) {
      console.error(err);
      setError(
        searchMode === 'ID'
          ? "Không tìm thấy mã đơn hàng này trong hệ thống. Vui lòng kiểm tra lại mã số."
          : "Có lỗi xảy ra khi tra cứu số điện thoại. Vui lòng thử lại."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleSelectOrder = async (order) => {
    setLoading(true);
    setError('');
    setOrderData(order);
    setRouteData(null);
    try {
      if (order.trang_thai !== 'CHO_XU_LY') {
        const stpRes = await api.get(`/diemdung/?don_hang=${order.id}`);
        if (stpRes.data && stpRes.data.length > 0) {
          const stop = stpRes.data[0];
          const rtRes = await api.get(`/lotrinh/${stop.lo_trinh}/`);
          setRouteData(rtRes.data);
        }
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const getStatusText = (status) => {
    switch (status) {
      case 'CHO_XU_LY': return 'Chờ tiếp nhận';
      case 'DA_PHAN_CONG': return 'Đã lên lịch giao';
      case 'DANG_GIAO': return 'Đang đi giao';
      case 'DA_GIAO': return 'Đã giao thành công';
      case 'THAT_BAI': return 'Giao hàng thất bại';
      default: return status;
    }
  };

  return (
    <div style={styles.container}>
      <div className="glass-panel" style={styles.searchPanel}>
        <div style={styles.logoRow}>
          <Compass size={32} color="var(--color-primary)" />
          <h2 style={styles.logoText}>TRA CỨU HÀNH TRÌNH ĐƠN HÀNG</h2>
        </div>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '20px' }}>
          Nhập mã bưu kiện hoặc số điện thoại để tra cứu thông tin chi tiết và tiến độ giao nhận bưu kiện.
        </p>

        <div style={{ display: 'flex', gap: '12px', marginBottom: '20px', borderBottom: '1px solid rgba(255,255,255,0.05)', width: '100%', maxWidth: '480px', justifyContent: 'center' }}>
          <button
            type="button"
            onClick={() => { setSearchMode('ID'); setOrderData(null); setSearchResults([]); setOrderIdInput(''); setError(''); }}
            style={{
              background: 'none',
              border: 'none',
              borderBottom: `2.5px solid ${searchMode === 'ID' ? 'var(--color-primary)' : 'transparent'}`,
              padding: '8px 16px',
              fontSize: '0.88rem',
              fontWeight: '750',
              color: searchMode === 'ID' ? 'var(--text-primary)' : 'var(--text-secondary)',
              cursor: 'pointer',
              borderRadius: 0,
              transition: 'all 0.2s'
            }}
          >
            📦 Tra cứu theo Mã đơn
          </button>
          <button
            type="button"
            onClick={() => { setSearchMode('PHONE'); setOrderData(null); setSearchResults([]); setOrderIdInput(''); setError(''); }}
            style={{
              background: 'none',
              border: 'none',
              borderBottom: `2.5px solid ${searchMode === 'PHONE' ? 'var(--color-primary)' : 'transparent'}`,
              padding: '8px 16px',
              fontSize: '0.88rem',
              fontWeight: '750',
              color: searchMode === 'PHONE' ? 'var(--text-primary)' : 'var(--text-secondary)',
              cursor: 'pointer',
              borderRadius: 0,
              transition: 'all 0.2s'
            }}
          >
            📞 Tra cứu theo Số điện thoại
          </button>
        </div>

        <form onSubmit={handleSearch} style={styles.searchForm}>
          <input
            type={searchMode === 'ID' ? "text" : "tel"}
            placeholder={searchMode === 'ID' ? "Nhập mã đơn hàng (Ví dụ: 257, 258...)" : "Nhập số điện thoại khách hàng..."}
            value={orderIdInput}
            onChange={(e) => setOrderIdInput(e.target.value)}
            style={styles.searchInput}
            required
          />
          <button type="submit" className="btn-primary" style={styles.searchBtn} disabled={loading}>
            <Search size={18} />
            <span>{loading ? "Đang tìm..." : "Tra Cứu"}</span>
          </button>
        </form>

        {error && (
          <div style={styles.errorBox}>
            <AlertCircle size={18} />
            <span>{error}</span>
          </div>
        )}
      </div>

      {searchResults.length > 0 && !orderData && (
        <div style={styles.resultContainer}>
          <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <h3 style={{ fontSize: '1rem', fontWeight: '800', color: 'var(--text-primary)', borderBottom: '1px solid var(--border-glass)', paddingBottom: '12px', marginBottom: '4px' }}>
              📦 TÌM THẤY {searchResults.length} BƯU KIỆN CỦA BẠN
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {searchResults.map(ord => {
                const badgeBg = ord.trang_thai === 'DA_GIAO' ? 'rgba(16, 185, 129, 0.15)' :
                                ord.trang_thai === 'DANG_GIAO' ? 'rgba(6, 182, 212, 0.15)' : 'rgba(245, 158, 11, 0.15)';
                const badgeColor = ord.trang_thai === 'DA_GIAO' ? 'var(--color-success)' :
                                   ord.trang_thai === 'DANG_GIAO' ? 'var(--color-cyan)' : 'var(--color-warning)';
                return (
                  <div
                    key={ord.id}
                    onClick={() => handleSelectOrder(ord)}
                    style={{
                      background: 'rgba(255,255,255,0.02)',
                      border: '1px solid var(--border-glass)',
                      borderRadius: '10px',
                      padding: '16px',
                      cursor: 'pointer',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      transition: 'all 0.2s',
                    }}
                    onMouseEnter={(e) => { e.currentTarget.style.borderColor = 'var(--color-primary)'; e.currentTarget.style.background = 'rgba(255,255,255,0.05)'; }}
                    onMouseLeave={(e) => { e.currentTarget.style.borderColor = 'var(--border-glass)'; e.currentTarget.style.background = 'rgba(255,255,255,0.02)'; }}
                  >
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', textAlign: 'left' }}>
                      <span style={{ fontWeight: 'bold', color: 'var(--text-primary)', fontSize: '0.9rem' }}>Bưu kiện #{ord.id}</span>
                      <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>Địa chỉ: {ord.dia_chi_giao}</span>
                    </div>
                    <span style={{ ...styles.statusBadge, backgroundColor: badgeBg, color: badgeColor, textTransform: 'uppercase' }}>
                      {getStatusText(ord.trang_thai)}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {orderData && (
        <div style={styles.resultContainer}>
          <div className="glass-panel" style={styles.detailCard}>
            <div style={styles.cardHeader}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                {searchResults.length > 0 && (
                  <button
                    onClick={() => setOrderData(null)}
                    style={{
                      background: 'rgba(255, 255, 255, 0.08)',
                      border: '1px solid var(--border-glass)',
                      borderRadius: '6px',
                      padding: '4px 10px',
                      fontSize: '0.75rem',
                      color: 'var(--text-primary)',
                      cursor: 'pointer',
                    }}
                  >
                    ⬅ Danh sách
                  </button>
                )}
                <span style={styles.orderId}>BƯU KIỆN #{orderData.id}</span>
              </div>
              <span style={{
                ...styles.statusBadge,
                backgroundColor: orderData.trang_thai === 'DA_GIAO' ? 'rgba(16, 185, 129, 0.15)' :
                  orderData.trang_thai === 'DANG_GIAO' ? 'rgba(6, 182, 212, 0.15)' : 'rgba(245, 158, 11, 0.15)',
                color: orderData.trang_thai === 'DA_GIAO' ? 'var(--color-success)' :
                  orderData.trang_thai === 'DANG_GIAO' ? 'var(--color-cyan)' : 'var(--color-warning)'
              }}>
                {getStatusText(orderData.trang_thai)}
              </span>
            </div>

            <div style={styles.timelineContainer}>
              <div style={styles.timelineStep}>
                <div style={{ ...styles.timelineDot, backgroundColor: 'var(--color-success)' }}></div>
                <div style={styles.timelineStepContent}>
                  <strong style={{ color: 'var(--text-primary)' }}>Chờ tiếp nhận</strong>
                  <span style={styles.timelineDesc}>Đơn hàng đã được bưu cục khai báo thành công</span>
                </div>
              </div>

              <div style={styles.timelineStep}>
                <div style={{
                  ...styles.timelineDot,
                  backgroundColor: (orderData.trang_thai !== 'CHO_XU_LY') ? 'var(--color-success)' : 'var(--border-glass)'
                }}></div>
                <div style={styles.timelineStepContent}>
                  <strong style={{ color: orderData.trang_thai !== 'CHO_XU_LY' ? 'var(--text-primary)' : 'var(--text-secondary)' }}>Đã lên lịch giao</strong>
                  <span style={styles.timelineDesc}>Đơn hàng đã lập lộ trình và phân công cho tài xế</span>
                </div>
              </div>

              <div style={styles.timelineStep}>
                <div style={{
                  ...styles.timelineDot,
                  backgroundColor: (orderData.trang_thai === 'DANG_GIAO' || orderData.trang_thai === 'DA_GIAO') ? 'var(--color-success)' : 'var(--border-glass)'
                }}></div>
                <div style={styles.timelineStepContent}>
                  <strong style={{ color: (orderData.trang_thai === 'DANG_GIAO' || orderData.trang_thai === 'DA_GIAO') ? 'var(--text-primary)' : 'var(--text-secondary)' }}>Đăng đi giao</strong>
                  <span style={styles.timelineDesc}>Tài xế đang chở bưu kiện di chuyển đi giao</span>
                </div>
              </div>

              <div style={styles.timelineStep}>
                <div style={{
                  ...styles.timelineDot,
                  backgroundColor: orderData.trang_thai === 'DA_GIAO' ? 'var(--color-success)' : 'var(--border-glass)'
                }}></div>
                <div style={styles.timelineStepContent}>
                  <strong style={{ color: orderData.trang_thai === 'DA_GIAO' ? 'var(--text-primary)' : 'var(--text-secondary)' }}>Đã giao thành công</strong>
                  <span style={styles.timelineDesc}>Khách hàng đã nhận hàng và ký nhận thành công</span>
                </div>
              </div>
            </div>

            <div style={styles.divider}></div>

            <div style={styles.infoList}>
              <div style={styles.infoItem}>
                <MapPin size={18} color="var(--text-secondary)" />
                <div style={styles.infoMeta}>
                  <span style={styles.infoLabel}>Địa Chỉ Nhận Hàng</span>
                  <span style={styles.infoVal}>{orderData.dia_chi_giao}</span>
                </div>
              </div>

              <div style={styles.infoItem}>
                <Clock size={18} color="var(--text-secondary)" />
                <div style={styles.infoMeta}>
                  <span style={styles.infoLabel}>Hạn Giao Hàng Dự Kiến</span>
                  <span style={styles.infoVal}>
                    Trong ngày hôm nay trước {new Date(orderData.thoi_gian_den).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })}
                  </span>
                </div>
              </div>

              <div style={styles.infoItem}>
                <DollarSign size={18} color="var(--text-secondary)" />
                <div style={styles.infoMeta}>
                  <span style={styles.infoLabel}>Tiền COD Cần Thu</span>
                  <span style={styles.infoVal}>{parseFloat(orderData.tien_cod || 0).toLocaleString('vi-VN')} VNĐ ({orderData.hinh_thuc_thanh_toan})</span>
                </div>
              </div>

              {routeData && (
                <div style={{ ...styles.infoItem, ...styles.driverBox }}>
                  <Truck size={18} color="var(--color-primary)" />
                  <div style={styles.infoMeta}>
                    <span style={styles.infoLabel}>Bưu Tá Phụ Trách Giao Hàng</span>
                    <span style={styles.infoVal}><strong style={{ color: 'var(--text-primary)' }}>{routeData.tai_xe_name}</strong></span>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '2px' }}>Số điện thoại: <strong>{routeData.tai_xe_sdt || 'N/A'}</strong></span>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Biển số xe: {routeData.xe_bien_so || 'N/A'}</span>
                  </div>
                </div>
              )}

              {orderData.trang_thai === 'DA_GIAO' && (
                <div style={{
                  marginTop: '16px',
                  padding: '14px',
                  background: 'rgba(16, 185, 129, 0.08)',
                  border: '1px solid rgba(16, 185, 129, 0.25)',
                  borderRadius: '12px',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  gap: '12px'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--color-success)', fontWeight: '600', fontSize: '0.88rem', width: '100%' }}>
                    <CheckCircle size={18} />
                    <span>Ảnh Xác Nhận Đã Giao Hàng</span>
                  </div>

                  {orderData.anh_bang_chung ? (
                    <div style={{
                      display: 'inline-block',
                      background: 'rgba(0,0,0,0.3)',
                      borderRadius: '10px',
                      padding: '4px',
                      border: '1px solid rgba(255, 255, 255, 0.1)',
                      boxShadow: '0 4px 15px rgba(0,0,0,0.3)',
                      maxWidth: '100%'
                    }}>
                      <img
                        src={orderData.anh_bang_chung.startsWith('http') ? orderData.anh_bang_chung : `http://localhost:8000${orderData.anh_bang_chung.startsWith('/') ? '' : '/'}${orderData.anh_bang_chung}`}
                        alt="Ảnh bằng chứng giao hàng"
                        onError={(e) => {
                          e.target.parentElement.style.display = 'none';
                          if (e.target.parentElement.nextSibling) e.target.parentElement.nextSibling.style.display = 'flex';
                        }}
                        style={{
                          maxWidth: '100%',
                          width: 'auto',
                          height: 'auto',
                          maxHeight: '400px',
                          display: 'block',
                          borderRadius: '8px',
                          cursor: 'pointer'
                        }}
                        onClick={() => window.open(orderData.anh_bang_chung.startsWith('http') ? orderData.anh_bang_chung : `http://localhost:8000${orderData.anh_bang_chung.startsWith('/') ? '' : '/'}${orderData.anh_bang_chung}`, '_blank')}
                      />
                    </div>
                  ) : null}
                  <div style={{
                    padding: '14px',
                    background: 'rgba(15, 23, 42, 0.6)',
                    borderRadius: '8px',
                    border: '1px stroke rgba(255, 255, 255, 0.05)',
                    fontSize: '0.8rem',
                    color: 'var(--text-secondary)',
                    display: orderData.anh_bang_chung ? 'none' : 'flex',
                    alignItems: 'center',
                    gap: '8px'
                  }}>
                    <span>📸 Đã chụp ảnh ký nhận & chứng minh giao thành công bởi bưu tá <strong>{routeData?.tai_xe_name || 'Phan Van Luc'}</strong></span>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

const styles = {
  container: {
    padding: '40px 20px',
    maxWidth: '700px',
    margin: '0 auto',
    minHeight: '100vh',
    display: 'flex',
    flexDirection: 'column',
    gap: '24px',
  },
  searchPanel: {
    padding: '30px',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    textAlign: 'center',
    width: '100%',
  },
  logoRow: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
    marginBottom: '10px',
  },
  logoText: {
    fontSize: '1.25rem',
    fontWeight: '800',
    letterSpacing: '1px',
    color: 'var(--text-primary)',
    margin: 0,
  },
  searchForm: {
    display: 'flex',
    gap: '12px',
    width: '100%',
    maxWidth: '480px',
  },
  searchInput: {
    flexGrow: 1,
    padding: '12px 16px',
    borderRadius: '10px',
    border: '1px solid var(--border-glass)',
    background: 'rgba(15, 23, 42, 0.6)',
    color: 'var(--text-primary)',
    fontSize: '0.95rem',
    outline: 'none',
  },
  searchBtn: {
    padding: '0 24px',
    borderRadius: '10px',
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    height: '47px',
  },
  errorBox: {
    marginTop: '16px',
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    background: 'rgba(239, 68, 68, 0.15)',
    border: '1px solid var(--color-danger)',
    color: 'var(--color-danger)',
    borderRadius: '8px',
    padding: '10px 16px',
    fontSize: '0.85rem',
  },
  resultContainer: {
    width: '100%',
  },
  detailCard: {
    padding: '24px',
    display: 'flex',
    flexDirection: 'column',
    gap: '20px',
  },
  cardHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    borderBottom: '1px solid var(--border-glass)',
    paddingBottom: '16px',
  },
  orderId: {
    fontSize: '1rem',
    fontWeight: '800',
    color: 'var(--color-cyan)',
  },
  statusBadge: {
    padding: '4px 10px',
    borderRadius: '8px',
    fontSize: '0.8rem',
    fontWeight: '700',
  },
  timelineContainer: {
    display: 'flex',
    flexDirection: 'column',
    gap: '24px',
    paddingLeft: '12px',
    borderLeft: '2px dashed var(--border-glass)',
    margin: '10px 0 10px 12px',
  },
  timelineStep: {
    display: 'flex',
    gap: '16px',
    position: 'relative',
  },
  timelineDot: {
    position: 'absolute',
    left: '-19px',
    top: '5px',
    width: '12px',
    height: '12px',
    borderRadius: '50%',
    border: '2px solid rgba(15, 23, 42, 1)',
  },
  timelineStepContent: {
    display: 'flex',
    flexDirection: 'column',
    gap: '4px',
  },
  timelineDesc: {
    fontSize: '0.8rem',
    color: 'var(--text-secondary)',
  },
  divider: {
    height: '1px',
    background: 'var(--border-glass)',
  },
  infoList: {
    display: 'flex',
    flexDirection: 'column',
    gap: '16px',
  },
  infoItem: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
  },
  infoMeta: {
    display: 'flex',
    flexDirection: 'column',
  },
  infoLabel: {
    fontSize: '0.75rem',
    color: 'var(--text-secondary)',
  },
  infoVal: {
    fontSize: '0.9rem',
    color: 'var(--text-primary)',
    marginTop: '2px',
  },
  driverBox: {
    background: 'rgba(255, 255, 255, 0.03)',
    border: '1px solid var(--border-glass)',
    borderRadius: '8px',
    padding: '12px',
    marginTop: '6px',
  }
};
