import React, { useEffect, useState } from 'react';
import { BarChart3, Package, Truck, CheckCircle2, DollarSign, Map, Compass, TrendingUp, UserX, AlertTriangle, XCircle } from 'lucide-react';
import api from '../services/api';

export default function Analytics() {
  const [orders, setOrders] = useState([]);
  const [routes, setRoutes] = useState([]);
  const [drivers, setDrivers] = useState([]);
  const [stops, setStops] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const fetchData = async () => {
    setLoading(true);
    setError('');
    try {
      const [ordRes, rtRes, drvRes, stpRes] = await Promise.all([
        api.get('/donhang/'),
        api.get('/lotrinh/'),
        api.get('/taixe/'),
        api.get('/diemdung/')
      ]);
      setOrders(ordRes.data);
      setRoutes(rtRes.data);
      setDrivers(drvRes.data);
      setStops(stpRes.data);
    } catch (err) {
      console.error(err);
      setError("Khong the tai du lieu thong ke tu Backend. Vui long kiem tra lai server.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const totalOrders = orders.length;
  const successOrders = orders.filter(o => o.trang_thai === 'DA_GIAO');
  const successCount = successOrders.length;
  const successRate = totalOrders > 0 ? ((successCount / totalOrders) * 100).toFixed(1) : '0.0';

  const totalCodCollected = successOrders.reduce((sum, o) => sum + (parseFloat(o.tien_cod) || 0), 0);

  const activeVehicles = routes.length;
  const totalDistance = routes.reduce((sum, r) => sum + (parseFloat(r.tong_quang_duong) || 0), 0);
  const avgDistancePerVehicle = activeVehicles > 0 ? (totalDistance / activeVehicles).toFixed(1) : '0.0';

  const clusterNames = {
    1: "Ninh Kieu Center",
    2: "Cai Rang Market Area",
    3: "Binh Thuy Airport Area",
    4: "Can Tho University Area",
    5: "Ba Bo Lake Area",
    6: "Hung Phu Urban Area"
  };

  const clusterCounts = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0 };
  orders.forEach(o => {
    const cId = o.nhom_cum;
    if (cId && clusterCounts[cId] !== undefined) {
      clusterCounts[cId]++;
    }
  });

  const maxClusterCount = Math.max(...Object.values(clusterCounts), 1);

  const activeRouteIds = new Set(
    routes.filter(r => ['DA_DUYET', 'DANG_CHAY', 'TAM_NGHI'].includes(r.trang_thai)).map(r => r.id)
  );
  const activeRouteStops = stops.filter(st => activeRouteIds.has(st.lo_trinh));
  const activeRouteOrderIds = new Set(activeRouteStops.map(st => st.don_hang));

  const deliveringOrdersCount = orders.filter(o => 
    (activeRouteOrderIds.has(o.id) || o.trang_thai === 'DANG_GIAO' || o.trang_thai === 'DA_DEN') &&
    o.trang_thai !== 'DA_GIAO' && o.trang_thai !== 'THAT_BAI'
  ).length;

  const assignedOrdersCount = orders.filter(o => 
    o.trang_thai === 'DA_PHAN_CONG' && !activeRouteOrderIds.has(o.id)
  ).length;

  const statusCounts = {
    CHO_XU_LY: orders.filter(o => o.trang_thai === 'CHO_XU_LY').length,
    DA_PHAN_CONG: assignedOrdersCount,
    DANG_GIAO: deliveringOrdersCount,
    DA_GIAO: successCount,
    THAT_BAI: orders.filter(o => o.trang_thai === 'THAT_BAI').length
  };

  const unassignedRoutes = routes.filter(r => !r.tai_xe && r.trang_thai !== 'TU_CHOI');
  const unassignedRoutesCount = unassignedRoutes.length;
  const unassignedRouteIds = new Set(unassignedRoutes.map(r => r.id));
  const unassignedStops = stops.filter(st => unassignedRouteIds.has(st.lo_trinh));
  const unassignedOrdersCount = new Set(unassignedStops.map(st => st.don_hang)).size;

  const rejectedRoutes = routes.filter(r => r.trang_thai === 'TU_CHOI');
  const rejectedRoutesCount = rejectedRoutes.length;
  const rejectedRouteIds = new Set(rejectedRoutes.map(r => r.id));
  const rejectedStops = stops.filter(st => rejectedRouteIds.has(st.lo_trinh));
  const rejectedOrdersCount = new Set(rejectedStops.map(st => st.don_hang)).size;

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <div>
          <h2 style={styles.title}>Thống Kê & Báo Cáo</h2>
          <p style={styles.subtitle}>Phân tích hiệu quả tối ưu hóa lộ trình và tiến độ giao hàng thời gian thực</p>
        </div>
        <button onClick={fetchData} className="btn-secondary" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <TrendingUp size={16} />
          <span>Tải Lại Số Liệu</span>
        </button>
      </div>

      {error && (
        <div style={styles.errorAlert}>
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <p style={{ textAlign: 'center', color: 'var(--text-secondary)', marginTop: '40px' }}>Đang tải báo cáo thống kê...</p>
      ) : (
        <>
          <div style={styles.kpiGrid}>
            <div className="glass-panel" style={styles.kpiCard}>
              <Package size={24} color="var(--color-primary)" />
              <div style={styles.kpiMeta}>
                <span style={styles.kpiValue}>{totalOrders}</span>
                <span style={styles.kpiLabel}>Tổng Đơn Hàng</span>
              </div>
            </div>

            <div className="glass-panel" style={styles.kpiCard}>
              <CheckCircle2 size={24} color="var(--color-success)" />
              <div style={styles.kpiMeta}>
                <span style={styles.kpiValue}>{successCount} <span style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>({successRate}%)</span></span>
                <span style={styles.kpiLabel}>Giao Thành Công</span>
              </div>
            </div>

            <div className="glass-panel" style={styles.kpiCard}>
              <BarChart3 size={24} color="var(--color-danger)" />
              <div style={styles.kpiMeta}>
                <span style={{ ...styles.kpiValue, color: 'var(--color-danger)' }}>{statusCounts.THAT_BAI}</span>
                <span style={styles.kpiLabel}>Giao Thất Bại</span>
              </div>
            </div>

            <div className="glass-panel" style={styles.kpiCard}>
              <DollarSign size={24} color="#f59e0b" />
              <div style={styles.kpiMeta}>
                <span style={styles.kpiValue}>{totalCodCollected.toLocaleString('vi-VN')} đ</span>
                <span style={styles.kpiLabel}>Tổng Tiền COD Đã Thu</span>
              </div>
            </div>

            <div className="glass-panel" style={styles.kpiCard}>
              <Truck size={24} color="var(--color-cyan)" />
              <div style={styles.kpiMeta}>
                <span style={styles.kpiValue}>{activeVehicles} xe</span>
                <span style={styles.kpiLabel}>Số Xe Đã Huy Động</span>
              </div>
            </div>

            <div className="glass-panel" style={styles.kpiCard}>
              <Map size={24} color="#8b5cf6" />
              <div style={styles.kpiMeta}>
                <span style={styles.kpiValue}>{totalDistance.toFixed(1)} km</span>
                <span style={styles.kpiLabel}>Tổng Cự Ly Lộ Trình</span>
              </div>
            </div>

            <div className="glass-panel" style={styles.kpiCard}>
              <Compass size={24} color="#ec4899" />
              <div style={styles.kpiMeta}>
                <span style={styles.kpiValue}>{avgDistancePerVehicle} km</span>
                <span style={styles.kpiLabel}>Cự Ly TB Mỗi Xe</span>
              </div>
            </div>

            <div className="glass-panel" style={{ ...styles.kpiCard, border: '1px solid rgba(239, 68, 68, 0.3)' }}>
              <div style={styles.kpiMeta}>
                <span style={{ ...styles.kpiValue, color: '#ef4444' }}>
                  {rejectedRoutesCount} <span style={{ fontSize: '0.85rem', fontWeight: 'normal', color: 'var(--text-secondary)' }}>tuyến</span> ({rejectedOrdersCount} <span style={{ fontSize: '0.8rem', fontWeight: 'normal', color: 'var(--text-secondary)' }}>đơn</span>)
                </span>
                <span style={styles.kpiLabel}>Lộ Trình Hủy & Từ Chối</span>
              </div>
            </div>
          </div>

          <div style={styles.chartsGrid}>
            <div className="glass-panel" style={styles.chartPanel}>
              <h3 style={styles.chartTitle}>
                <BarChart3 size={18} color="var(--color-primary)" />
                <span>Mật Độ Đơn Hàng Theo Cụm Địa Lý</span>
              </h3>
              
              <div style={styles.barChartContainer}>
                {Object.keys(clusterCounts).map(key => {
                  const count = clusterCounts[key];
                  const percent = maxClusterCount > 0 ? (count / maxClusterCount) * 100 : 0;
                  return (
                    <div key={key} style={styles.chartRow}>
                      <div style={styles.chartRowLabel}>{clusterNames[key]}</div>
                      <div style={styles.chartBarWrapper}>
                        <div style={{ ...styles.chartBar, width: `${percent}%` }}></div>
                      </div>
                      <div style={styles.chartRowValue}>{count} đơn</div>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="glass-panel" style={styles.chartPanel}>
              <h3 style={styles.chartTitle}>
                <Package size={18} color="var(--color-success)" />
                <span>Trạng Thái Tiến Độ Đơn Hàng</span>
              </h3>

              <div style={styles.statusDistribution}>
                <div style={styles.statusItem}>
                  <div style={styles.statusHeader}>
                    <span>Chờ Xử Lý (Chưa Giao)</span>
                    <strong>{statusCounts.CHO_XU_LY} ({totalOrders > 0 ? ((statusCounts.CHO_XU_LY / totalOrders) * 100).toFixed(1) : 0}%)</strong>
                  </div>
                  <div style={styles.progressTrack}>
                    <div style={{ ...styles.progressBar, width: `${totalOrders > 0 ? (statusCounts.CHO_XU_LY / totalOrders) * 100 : 0}%`, background: 'var(--color-warning)' }}></div>
                  </div>
                </div>

                <div style={styles.statusItem}>
                  <div style={styles.statusHeader}>
                    <span>Đã Xếp Vào Tuyến</span>
                    <strong>{statusCounts.DA_PHAN_CONG} ({totalOrders > 0 ? ((statusCounts.DA_PHAN_CONG / totalOrders) * 100).toFixed(1) : 0}%)</strong>
                  </div>
                  <div style={styles.progressTrack}>
                    <div style={{ ...styles.progressBar, width: `${totalOrders > 0 ? (statusCounts.DA_PHAN_CONG / totalOrders) * 100 : 0}%`, background: 'var(--color-primary)' }}></div>
                  </div>
                </div>

                <div style={styles.statusItem}>
                  <div style={styles.statusHeader}>
                    <span>Đang Giao Hàng</span>
                    <strong>{statusCounts.DANG_GIAO} ({totalOrders > 0 ? ((statusCounts.DANG_GIAO / totalOrders) * 100).toFixed(1) : 0}%)</strong>
                  </div>
                  <div style={styles.progressTrack}>
                    <div style={{ ...styles.progressBar, width: `${totalOrders > 0 ? (statusCounts.DANG_GIAO / totalOrders) * 100 : 0}%`, background: 'var(--color-cyan)' }}></div>
                  </div>
                </div>

                <div style={styles.statusItem}>
                  <div style={styles.statusHeader}>
                    <span>Đã Giao Thành Công</span>
                    <strong>{statusCounts.DA_GIAO} ({totalOrders > 0 ? ((statusCounts.DA_GIAO / totalOrders) * 100).toFixed(1) : 0}%)</strong>
                  </div>
                  <div style={styles.progressTrack}>
                    <div style={{ ...styles.progressBar, width: `${totalOrders > 0 ? (statusCounts.DA_GIAO / totalOrders) * 100 : 0}%`, background: 'var(--color-success)' }}></div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="glass-panel" style={styles.performanceSection}>
            <h3 style={styles.chartTitle}>
              <Truck size={18} color="var(--color-cyan)" />
              <span>Hiệu Suất Hoạt Động Của Tài Xế Theo Tuyến</span>
            </h3>

            <div style={styles.tableWrapper}>
              <table style={styles.table}>
                <thead>
                  <tr>
                    <th>Tài Xế</th>
                    <th>Biển Số Xe</th>
                    <th>Trạng Thái Tuyến</th>
                    <th>Tổng Số Điểm Giao</th>
                    <th>Cự Ly (km)</th>
                    <th>Tiến Độ Giao Hàng</th>
                  </tr>
                </thead>
                <tbody>
                  {routes.map(rt => {
                    const routeStops = stops.filter(st => st.lo_trinh === rt.id);
                    const totalStops = routeStops.length;
                    const deliveredStops = routeStops.filter(st => st.trang_thai === 'DA_GIAO').length;
                    const progressPercent = totalStops > 0 ? (deliveredStops / totalStops) * 100 : 0;

                    let statusLabel = 'Đề xuất';
                    let statusColor = 'var(--text-secondary)';
                    if (rt.trang_thai === 'DA_DUYET') {
                      statusLabel = 'Đã duyệt';
                      statusColor = 'var(--color-primary)';
                    } else if (rt.trang_thai === 'DANG_CHAY' || rt.trang_thai === 'TAM_NGHI') {
                      statusLabel = 'Đang giao';
                      statusColor = 'var(--color-cyan)';
                    } else if (rt.trang_thai === 'TU_CHOI') {
                      statusLabel = 'Bị hủy';
                      statusColor = '#ef4444';
                    } else if (rt.trang_thai === 'HOAN_THANH') {
                      statusLabel = 'Hoàn thành';
                      statusColor = 'var(--color-success)';
                    }

                    return (
                      <tr key={rt.id}>
                        <td><strong style={{ color: 'var(--text-primary)' }}>{rt.tai_xe_name || `Tai xe #${rt.tai_xe}`}</strong></td>
                        <td><code style={styles.code}>{rt.xe_bien_so || 'N/A'}</code></td>
                        <td><span style={{ color: statusColor, fontWeight: '600' }}>{statusLabel}</span></td>
                        <td>{totalStops} điểm giao</td>
                        <td>{parseFloat(rt.tong_quang_duong || 0).toFixed(1)} km</td>
                        <td>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                            <div style={{ ...styles.progressTrack, width: '100px', flexShrink: 0 }}>
                              <div style={{ ...styles.progressBar, width: `${progressPercent}%`, background: 'var(--color-success)' }}></div>
                            </div>
                            <span style={{ fontSize: '0.8rem', fontWeight: 'bold' }}>{deliveredStops}/{totalStops}</span>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                  {routes.length === 0 && (
                    <tr>
                      <td colSpan="6" style={{ textAlign: 'center', color: 'var(--text-secondary)', padding: '20px' }}>
                        Không có lộ trình nào đang hoạt động để thống kê.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>

          <div className="glass-panel" style={{ ...styles.chartPanel, marginTop: '24px' }}>
            <h3 style={styles.chartTitle}>
              <span style={{ color: '#ef4444' }}>Lộ Trình Bị Hủy / Từ Chối ({rejectedRoutesCount} tuyến)</span>
            </h3>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', margin: '-8px 0 12px 0' }}>
              Các tuyến giao hàng bị Hủy đột xuất do tài xế gặp sự cố nghỉ/không thể giao hàng ({rejectedOrdersCount} đơn hoàn kho):
            </p>
            <div style={{ overflowX: 'auto' }}>
              <table style={styles.table}>
                <thead>
                  <tr>
                    <th>Lộ Trình</th>
                    <th>Tài Xế Ban Đầu</th>
                    <th>Đơn Hoàn Kho</th>
                    <th>Trạng Thái</th>
                  </tr>
                </thead>
                <tbody>
                  {rejectedRoutes.map(rt => {
                    const rtStops = stops.filter(st => st.lo_trinh === rt.id);
                    return (
                      <tr key={rt.id}>
                        <td><strong style={{ color: 'var(--text-primary)' }}>Lộ trình #{rt.id}</strong></td>
                        <td>{rt.tai_xe_name || 'Chưa gán'}</td>
                        <td><strong style={{ color: '#ef4444' }}>{rtStops.length} đơn</strong></td>
                        <td><span style={{ color: '#ef4444', fontWeight: 'bold' }}>Hủy / Từ chối</span></td>
                      </tr>
                    );
                  })}
                  {rejectedRoutes.length === 0 && (
                    <tr>
                      <td colSpan="4" style={{ textAlign: 'center', color: 'var(--text-secondary)', padding: '20px' }}>
                        Không có lộ trình nào bị hủy hoặc gặp sự cố từ chối.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </>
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
  errorAlert: {
    background: 'rgba(239, 68, 68, 0.15)',
    border: '1px solid var(--color-danger)',
    borderRadius: '10px',
    padding: '12px 16px',
    color: 'var(--color-danger)',
    fontSize: '0.9rem',
  },
  kpiGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))',
    gap: '20px',
  },
  kpiCard: {
    display: 'flex',
    alignItems: 'center',
    gap: '16px',
    padding: '20px',
  },
  kpiMeta: {
    display: 'flex',
    flexDirection: 'column',
  },
  kpiValue: {
    fontSize: '1.25rem',
    fontWeight: '800',
    color: 'var(--text-primary)',
  },
  kpiLabel: {
    fontSize: '0.75rem',
    color: 'var(--text-secondary)',
    marginTop: '2px',
  },
  chartsGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))',
    gap: '24px',
  },
  chartPanel: {
    padding: '24px',
    display: 'flex',
    flexDirection: 'column',
    gap: '20px',
  },
  chartTitle: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    fontSize: '1.05rem',
    fontWeight: '700',
    color: 'var(--text-primary)',
    borderBottom: '1px solid var(--border-glass)',
    paddingBottom: '12px',
    margin: 0,
  },
  barChartContainer: {
    display: 'flex',
    flexDirection: 'column',
    gap: '16px',
  },
  chartRow: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
  },
  chartRowLabel: {
    fontSize: '0.85rem',
    color: 'var(--text-secondary)',
    width: '160px',
    whiteSpace: 'nowrap',
    overflow: 'hidden',
    textOverflow: 'ellipsis',
  },
  chartBarWrapper: {
    flexGrow: 1,
    height: '10px',
    background: 'rgba(255, 255, 255, 0.05)',
    borderRadius: '6px',
    overflow: 'hidden',
  },
  chartBar: {
    height: '100%',
    background: 'linear-gradient(90deg, var(--color-primary), var(--color-cyan))',
    borderRadius: '6px',
    transition: 'width 0.8s cubic-bezier(0.4, 0, 0.2, 1)',
  },
  chartRowValue: {
    fontSize: '0.85rem',
    color: 'var(--text-primary)',
    fontWeight: 'bold',
    width: '60px',
    textAlign: 'right',
  },
  statusDistribution: {
    display: 'flex',
    flexDirection: 'column',
    gap: '20px',
  },
  statusItem: {
    display: 'flex',
    flexDirection: 'column',
    gap: '8px',
  },
  statusHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    fontSize: '0.85rem',
    color: 'var(--text-secondary)',
  },
  progressTrack: {
    height: '8px',
    background: 'rgba(255, 255, 255, 0.05)',
    borderRadius: '4px',
    overflow: 'hidden',
  },
  progressBar: {
    height: '100%',
    borderRadius: '4px',
    transition: 'width 0.8s ease',
  },
  performanceSection: {
    padding: '24px',
  },
  tableWrapper: {
    overflowX: 'auto',
    marginTop: '16px',
  },
  table: {
    width: '100%',
    borderCollapse: 'collapse',
    textAlign: 'left',
  },
  code: {
    background: 'rgba(255, 255, 255, 0.08)',
    padding: '4px 8px',
    borderRadius: '4px',
    fontSize: '0.85rem',
    fontFamily: 'monospace',
    color: 'var(--color-cyan)',
  },
};
