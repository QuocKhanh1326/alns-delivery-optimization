import React, { useEffect, useState, useRef, useCallback } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Polyline, useMap, useMapEvents } from 'react-leaflet';
import L from 'leaflet';
import { Package, Truck, Play, CheckCircle, Clock, Navigation, AlertTriangle, History, UserX, XCircle, FileText, BarChart2 } from 'lucide-react';
import api from '../services/api';
import { useToast } from '../context/ToastContext';

const DEFAULT_CENTER = [10.0299, 105.7684];

const createSvgIcon = (color, type) => {
  let svgHtml = '';
  if (type === 'depot') {
    svgHtml = `
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="${color}" width="36" height="36" style="filter: drop-shadow(0 2px 6px rgba(0,0,0,0.5))">
        <path d="M12 2L2 12h3v8h14v-8h3L12 2zm1 16h-2v-6h2v6zm-1-8a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3z" stroke="white" stroke-width="1"/>
      </svg>
    `;
  } else if (type === 'driver') {
    svgHtml = `
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 26" width="44" height="32" style="filter: drop-shadow(0 3px 5px rgba(0,0,0,0.5))">
        <line x1="1" y1="7" x2="6" y2="7" stroke="#ef4444" stroke-width="2" stroke-linecap="round"/>
        <line x1="2.5" y1="11" x2="8" y2="11" stroke="#ef4444" stroke-width="2" stroke-linecap="round"/>
        <rect x="8" y="3" width="10" height="8" rx="1.5" fill="#f59e0b" stroke="#d97706" stroke-width="0.8"/>
        <path d="M8 3h10v2.5H8z" fill="#fbbf24"/>
        <path d="M8 11h12c1 0 1.5.8 1.5 1.5H8V11z" fill="#1e293b"/>
        <path d="M10 13.5h7c2 0 3.5 1.5 4 3.5h3.5c1 0 1.5.8 1 2l-1.5 2.5h-4" fill="none" stroke="#dc2626" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M10 13.5l2 7h9l2.5-4h-5.5" fill="#dc2626"/>
        <path d="M22 8l-2.5 6M20 7h4" fill="none" stroke="#dc2626" stroke-width="2.2" stroke-linecap="round"/>
        <circle cx="11" cy="20" r="3.5" fill="#0f172a" stroke="white" stroke-width="1.2"/>
        <circle cx="11" cy="20" r="1.2" fill="#cbd5e1"/>
        <circle cx="24.5" cy="20" r="3.5" fill="#0f172a" stroke="white" stroke-width="1.2"/>
        <circle cx="24.5" cy="20" r="1.2" fill="#cbd5e1"/>
      </svg>
    `;
  } else {
    svgHtml = `
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="${color}" width="22" height="22" style="filter: drop-shadow(0 2px 4px rgba(0,0,0,0.4))">
        <circle cx="12" cy="12" r="9" stroke="white" stroke-width="2"/>
        <circle cx="12" cy="12" r="3.5" fill="white"/>
      </svg>
    `;
  }

  return L.divIcon({
    html: svgHtml,
    className: type === 'driver' ? 'custom-leaflet-icon driver-moving-icon' : 'custom-leaflet-icon',
    iconSize: type === 'depot' ? [36, 36] : type === 'driver' ? [30, 30] : [22, 22],
    iconAnchor: type === 'depot' ? [18, 36] : type === 'driver' ? [15, 15] : [11, 11],
    popupAnchor: [0, -10]
  });
};

function MapDragDetector({ onDrag }) {
  useMapEvents({ dragstart: () => onDrag() });
  return null;
}

function MapFollowControl({ followMode, onActivate, visible }) {
  const map = useMap();
  const btnRef = useRef(null);
  const onActivateRef = useRef(onActivate);
  onActivateRef.current = onActivate;

  useEffect(() => {
    const FollowControl = L.Control.extend({
      options: { position: 'topleft' },
      onAdd() {
        const container = L.DomUtil.create(
          'div',
          'leaflet-bar leaflet-control leaflet-follow-control'
        );
        const btn = L.DomUtil.create('a', '', container);
        btn.href = '#';
        btn.title = 'Về vị trí xe';
        btn.setAttribute('role', 'button');
        btn.setAttribute('aria-label', 'Về vị trí xe');
        btn.style.cssText = [
          'display:flex',
          'align-items:center',
          'justify-content:center',
          'width:30px',
          'height:30px',
          'cursor:pointer',
          'transition:color 0.2s,background 0.2s',
        ].join(';');
        btn.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="16" height="16" fill="currentColor">
          <path d="M12 8c-2.21 0-4 1.79-4 4s1.79 4 4 4 4-1.79 4-4-1.79-4-4-4zm8.94 3A8.994 8.994 0 0 0 13 3.06V1h-2v2.06A8.994 8.994 0 0 0 3.06 11H1v2h2.06A8.994 8.994 0 0 0 11 20.94V23h2v-2.06A8.994 8.994 0 0 0 20.94 13H23v-2h-2.06zM12 19c-3.87 0-7-3.13-7-7s3.13-7 7-7 7 3.13 7 7-3.13 7-7 7z"/>
        </svg>`;
        L.DomEvent.on(btn, 'click', (e) => {
          L.DomEvent.preventDefault(e);
          L.DomEvent.stopPropagation(e);
          onActivateRef.current();
        });
        btnRef.current = btn;
        return container;
      },
      onRemove() {}
    });

    const ctrl = new FollowControl();
    ctrl.addTo(map);
    return () => { ctrl.remove(); };
  }, [map]);

  useEffect(() => {
    if (!btnRef.current) return;
    const btn = btnRef.current;
    const container = btn.parentElement;
    if (!visible) {
      container.style.display = 'none';
      return;
    }
    container.style.display = '';
    btn.style.color = followMode ? '#22c55e' : '#555';
    btn.style.background = followMode ? 'rgba(34,197,94,0.12)' : '';
  }, [followMode, visible]);

  return null;
}

function AnimatedDriverMarker({ driverId, position, popup, icon, followDriver }) {
  const map = useMap();
  const markerRef = useRef(null);
  const animFrameRef = useRef(null);
  const prevLatRef = useRef(null);
  const prevLngRef = useRef(null);

  const lat = position ? position[0] : null;
  const lng = position ? position[1] : null;

  useEffect(() => {
    if (lat == null || lng == null) return;

    if (!markerRef.current) {
      markerRef.current = L.marker([lat, lng], { icon, zIndexOffset: 1000 }).addTo(map);
      if (popup) markerRef.current.bindPopup(popup);
      prevLatRef.current = lat;
      prevLngRef.current = lng;
      return;
    }

    const toLat = lat;
    const toLng = lng;

    const currentLatLng = markerRef.current.getLatLng();
    const fromLat = currentLatLng.lat;
    const fromLng = currentLatLng.lng;

    if (Math.abs(fromLat - toLat) < 0.000001 && Math.abs(fromLng - toLng) < 0.000001) return;

    const dLat = Math.abs(toLat - fromLat);
    const dLng = Math.abs(toLng - fromLng);
    if (dLat > 0.03 || dLng > 0.03) {
      markerRef.current.setLatLng([toLat, toLng]);
      if (followDriver) {
        map.panTo([toLat, toLng], { animate: false });
      }
      return;
    }

    const duration = 100;
    const startTime = performance.now();

    if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);

    const animate = (now) => {
      const elapsed = now - startTime;
      const t = Math.min(elapsed / duration, 1);
      const ease = t < 0.5 ? 2 * t * t : -1 + (4 - 2 * t) * t;

      const curLat = fromLat + (toLat - fromLat) * ease;
      const curLng = fromLng + (toLng - fromLng) * ease;
      markerRef.current.setLatLng([curLat, curLng]);

      if (t < 1) {
        animFrameRef.current = requestAnimationFrame(animate);
      } else {
        prevLatRef.current = toLat;
        prevLngRef.current = toLng;
        if (followDriver) {
          map.panTo([toLat, toLng], { animate: true, duration: 0.3, easeLinearity: 0.5 });
        }
      }
    };
    animFrameRef.current = requestAnimationFrame(animate);

    return () => { if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current); };
  }, [lat, lng, followDriver]);

  useEffect(() => {
    return () => {
      if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
      if (markerRef.current) {
        map.removeLayer(markerRef.current);
        markerRef.current = null;
      }
    };
  }, [map]);

  return null;
}

export default function Dashboard() {
  const showToast = useToast();
  const [orders, setOrders] = useState([]);

  const [depots, setDepots] = useState([]);
  const [routes, setRoutes] = useState([]);
  const [drivers, setDrivers] = useState([]);
  const [stops, setStops] = useState([]);
  const [loading, setLoading] = useState(false);
  const [optimizing, setOptimizing] = useState(false);
  const [error, setError] = useState('');
  const [selectedRouteId, setSelectedRouteId] = useState(null);

  const [statusFilter, setStatusFilter] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');
  const [expandedEmergencyRouteId, setExpandedEmergencyRouteId] = useState(null);
  const [selectedDriverMap, setSelectedDriverMap] = useState({});
  const [followDriverId, setFollowDriverId] = useState(null);
  const [followMode, setFollowMode] = useState(false);
  const followModeRef = useRef(false);

  const [liveDriverPositions, setLiveDriverPositions] = useState({});
  const wsRef = useRef(null);

  const [showHistoryPath, setShowHistoryPath] = useState(false);
  const [historyDriverId, setHistoryDriverId] = useState('');
  const [historyDate, setHistoryDate] = useState(new Date().toISOString().split('T')[0]);
  const [historyPathPoints, setHistoryPathPoints] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  const [showStatsModal, setShowStatsModal] = useState(false);
  const [statsModalTab, setStatsModalTab] = useState('UNASSIGNED');

  const [streetPaths, setStreetPaths] = useState({});

  useEffect(() => {
    if (!selectedRouteId || routes.length === 0 || stops.length === 0 || orders.length === 0 || depots.length === 0) {
      return;
    }

    const fetchStreetPath = async () => {
      if (streetPaths[selectedRouteId]) return;

      const rt = routes.find(r => r.id === selectedRouteId);
      if (!rt) return;

      const routeStops = stops
        .filter(st => st.lo_trinh === rt.id)
        .sort((a, b) => a.thu_tu_giao - b.thu_tu_giao);

      if (routeStops.length === 0) return;

      const depotObj = depots.find(d => d.id === rt.kho_hang);
      if (!depotObj) return;

      const coords = [
        [depotObj.lng, depotObj.lat],
        ...routeStops.map(st => {
          const ord = orders.find(o => o.id === st.don_hang);
          return ord ? [ord.lng, ord.lat] : null;
        }).filter(c => c !== null),
        [depotObj.lng, depotObj.lat]
      ];

      if (coords.length < 2) return;

      try {
        const coordString = coords.map(c => `${c[0]},${c[1]}`).join(';');
        const url = `https://router.project-osrm.org/route/v1/driving/${coordString}?overview=full&geometries=geojson`;
        const response = await fetch(url);
        const data = await response.json();
        if (data.routes && data.routes[0]) {
          const points = data.routes[0].geometry.coordinates.map(pt => [pt[1], pt[0]]);
          setStreetPaths(prev => ({
            ...prev,
            [selectedRouteId]: points
          }));
        }
      } catch (err) {
        console.error(`OSRM error for Route #${selectedRouteId}:`, err);
      }
    };

    fetchStreetPath();
  }, [selectedRouteId, routes, stops, orders, depots]);

  const handleFetchHistoryPath = async () => {
    if (!historyDriverId) {
      alert("Vui lòng chọn tài xế cần tra cứu.");
      return;
    }
    setHistoryLoading(true);
    setHistoryPathPoints([]);
    try {
      const res = await api.get(`/nhatkygps/?tai_xe=${historyDriverId}&ngay=${historyDate}`);
      const sortedLogs = res.data.sort((a, b) => new Date(a.thoi_gian_ghi) - new Date(b.thoi_gian_ghi));
      const points = sortedLogs.map(log => [log.lat, log.lng]).filter(pt => pt[0] && pt[1]);

      if (points.length < 2) {
        alert(`Không tìm thấy hành trình di chuyển GPS nào của tài xế này trong ngày ${historyDate}. (Tài xế chưa chạy di chuyển chặng nào trong ngày).`);
      } else {
        try {
          const samplePoints = points.length > 25 ? points.filter((_, idx) => idx % Math.ceil(points.length / 25) === 0 || idx === points.length - 1) : points;
          const coordStr = samplePoints.map(p => `${p[1]},${p[0]}`).join(';');
          const osrmUrl = `https://router.project-osrm.org/route/v1/driving/${coordStr}?overview=full&geometries=geojson`;
          const osrmRes = await fetch(osrmUrl);
          const osrmData = await osrmRes.json();

          if (osrmData.routes && osrmData.routes[0]) {
            const smoothPoints = osrmData.routes[0].geometry.coordinates.map(pt => [pt[1], pt[0]]);
            setHistoryPathPoints(smoothPoints);
          } else {
            setHistoryPathPoints(points);
          }
        } catch (e) {
          setHistoryPathPoints(points);
        }
        showToast(`Đã vẽ thành công vệt đường nhật ký GPS ngày ${historyDate}!`, "success");
      }

    } catch (err) {
      console.error(err);
      alert("Lỗi khi tải lịch sử hành trình GPS.");
    } finally {
      setHistoryLoading(false);
    }
  };

  const handleClearHistoryPath = () => {
    setHistoryPathPoints([]);
    setHistoryDriverId('');
    setShowHistoryPath(false);
  };

  const routeColors = [
    '#3b82f6',
    '#10b981',
    '#f59e0b',
    '#ec4899',
    '#8b5cf6',
    '#06b6d4',
    '#f97316',
    '#14b8a6',
    '#6366f1',
    '#84cc16',
    '#ef4444',
    '#db2777',
    '#a855f7',
    '#eab308',
    '#059669',
    '#0284c7',
    '#f43f5e',
    '#4ade80',
    '#fb923c',
    '#c084fc'
  ];

  const fetchData = async () => {
    setLoading(true);
    setError('');
    try {
      const [ordRes, depRes, rtRes, drvRes, stpRes] = await Promise.all([
        api.get('/donhang/'),
        api.get('/khohang/'),
        api.get('/lotrinh/'),
        api.get('/taixe/'),
        api.get('/diemdung/')
      ]);
      setOrders(ordRes.data);
      setDepots(depRes.data);
      setRoutes(rtRes.data);
      setDrivers(drvRes.data);
      setStops(stpRes.data);
    } catch (err) {
      console.error(err);
      setError("Không thể nạp dữ liệu từ Backend REST API. Vui lòng kiểm tra lại server.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    let socket = null;
    let reconnectTimer = null;

    const connectWs = () => {
      const wsUrl = 'ws://localhost:8000/ws/gps/';
      socket = new WebSocket(wsUrl);
      wsRef.current = socket;

      socket.onopen = () => {
        console.log("[WS] Theo dõi GPS kết nối thành công.");
      };

      socket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'gps_update' && data.tai_xe_id) {
            setLiveDriverPositions(prev => {
              const isFirstUpdate = !prev[data.tai_xe_id];
              if (isFirstUpdate && !followModeRef.current) {
                followModeRef.current = true;
                setFollowMode(true);
              }
              return { ...prev, [data.tai_xe_id]: [data.lat, data.lng] };
            });
          }
        } catch (err) {
          console.error("Lỗi đọc gói tin WebSocket:", err);
        }
      };

      socket.onerror = (err) => {
        console.error("[WS] Lỗi kết nối WebSocket:", err);
      };

      socket.onclose = () => {
        console.log("[WS] Kênh đóng, kết nối lại sau 1.5 giây...");
        reconnectTimer = setTimeout(connectWs, 1500);
      };
    };

    connectWs();

    return () => {
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (wsRef.current) {
        wsRef.current.onclose = null;
        wsRef.current.close();
      }
    };
  }, []);

  const handleOptimize = async () => {
    setOptimizing(true);
    setError('');
    try {
      const response = await api.post('/optimize/', {
        vehicle_speed: 25.0,
        default_capacity: 28
      }, { timeout: 300000 });
      
      const toastType = response.data.routes_created > 0 ? "success" : "info";
      showToast(response.data.message || "Tối ưu hóa phân tuyến thành công!", toastType);
      await fetchData();
    } catch (err) {
      console.error("ALNS Optimize Error:", err);
      const msg = err.response?.data?.detail || err.message || "Gặp lỗi trong quá trình chạy giải thuật tối ưu.";
      setError(msg);
      showToast(msg, "error");
    } finally {
      setOptimizing(false);
    }
  };

  const handleApproveRoute = async (routeId) => {
    const routeObj = routes.find(r => r.id === routeId);
    if (routeObj && !routeObj.tai_xe) {
      showToast("Không thể duyệt lộ trình này! Vui lòng chỉ định/phân công tài xế trước khi duyệt lộ trình.", "error");
      return;
    }
    try {
      await api.patch(`/lotrinh/${routeId}/`, { trang_thai: 'DA_DUYET' });
      showToast("Đã duyệt lộ trình thành công!", "success");
      fetchData();
    } catch (err) {
      console.error(err);
      showToast("Gặp lỗi khi duyệt lộ trình.", "error");
    }
  };

  const handleApproveAllRoutes = async () => {
    const assignableRoutes = routes.filter(r => r.trang_thai === 'DE_XUAT' && r.tai_xe);
    if (assignableRoutes.length === 0) {
      showToast("Không có lộ trình đề xuất nào đã gán tài xế để duyệt.", "info");
      return;
    }
    if (!window.confirm(`Bạn có chắc chắn muốn DUYỆT HÀNG LOẠT tất cả ${assignableRoutes.length} lộ trình đã phân công tài xế không?`)) {
      return;
    }
    try {
      await api.post('/lotrinh/approve_all/');
      showToast(`Đã duyệt hàng loạt thành công tất cả ${assignableRoutes.length} lộ trình!`, "success");
      fetchData();
    } catch (err) {
      console.error(err);
      showToast("Lỗi khi duyệt hàng loạt lộ trình.", "error");
    }
  };

  const handleAssignDriver = async (routeId, driverId) => {
    if (!driverId) return;
    const selectedDriverObj = drivers.find(d => String(d.id) === String(driverId));
    const driverName = selectedDriverObj?.ho_ten || 'Tài xế này';

    if (!window.confirm(`Bạn có chắc chắn muốn phân công tài xế "${driverName}" thực hiện Lộ trình #${routeId} không?`)) {
      return;
    }

    try {
      await api.patch(`/lotrinh/${routeId}/`, {
        tai_xe: driverId,
        xe: selectedDriverObj?.xe || null
      });
      showToast(`Đã gán thành công tài xế ${driverName} vào Lộ trình #${routeId}!`, "success");
      
      setSelectedDriverMap(prev => ({ ...prev, [routeId]: '' }));
      fetchData();
    } catch (err) {
      console.error(err);
      showToast("Gặp lỗi khi gán tài xế vào lộ trình.", "error");
    }
  };

  const handleRejectRoute = async (routeId) => {
    if (!window.confirm("Bạn có chắc chắn muốn Từ chối Lộ trình này? Tất cả đơn hàng trên lộ trình sẽ được giải phóng trả về trạng thái Chờ xử lý.")) {
      return;
    }
    try {
      const rejectedStops = stops.filter(st => st.lo_trinh === routeId);
      const rejectedOrderIds = new Set(rejectedStops.map(st => st.don_hang));

      await api.patch(`/lotrinh/${routeId}/`, { trang_thai: 'TU_CHOI' });

      setRoutes(prev => prev.filter(r => r.id !== routeId));
      setStops(prev => prev.filter(st => st.lo_trinh !== routeId));
      setOrders(prev => prev.map(ord => {
        if (rejectedOrderIds.has(ord.id)) {
          return { ...ord, trang_thai: 'CHO_XU_LY' };
        }
        return ord;
      }));
      setSelectedRouteId(null);

      showToast("Đã từ chối lộ trình! Các đơn hàng đã được trả về hàng chờ xử lý.", "warning");
      fetchData();
    } catch (err) {
      console.error(err);
      showToast("Gặp lỗi khi từ chối lộ trình.", "error");
    }
  };

  const totalOrdersCount = orders.length;
  const pendingOrdersCount = orders.filter(o => o.trang_thai === 'CHO_XU_LY').length;
  const activeRoutesCount = routes.filter(r => r.trang_thai === 'DANG_CHAY').length;
  const completedOrdersCount = orders.filter(o => o.trang_thai === 'DA_GIAO').length;
  const failedOrdersCount = orders.filter(o => o.trang_thai === 'THAT_BAI').length;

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

  const filteredRoutes = routes.filter(rt => {
    if (statusFilter === 'DANG_CHAY') {
      if (!['DA_DUYET', 'DANG_CHAY', 'TAM_NGHI'].includes(rt.trang_thai)) {
        return false;
      }
    } else if (statusFilter !== 'ALL' && rt.trang_thai !== statusFilter) {
      return false;
    }
    if (searchQuery) {
      const q = searchQuery.toLowerCase().trim();
      const driverName = (rt.tai_xe_name || '').toLowerCase();
      const plate = (rt.xe_bien_so || '').toLowerCase();

      const routeStops = stops.filter(st => st.lo_trinh === rt.id);
      const matchesOrder = routeStops.some(st => {
        const orderObj = orders.find(o => o.id === st.don_hang);
        if (!orderObj) return false;
        const orderIdStr = String(orderObj.id);
        const orderCodeStr = (orderObj.ma_don_hang || '').toLowerCase();
        const orderNameStr = (orderObj.ten_nguoi_nhan || orderObj.dia_chi_giao || '').toLowerCase();
        return orderIdStr.includes(q) || orderCodeStr.includes(q) || orderNameStr.includes(q);
      });

      if (!driverName.includes(q) && !plate.includes(q) && !matchesOrder) {
        return false;
      }
    }
    return true;
  });

  let mapCenter = DEFAULT_CENTER;
  if (selectedRouteId) {
    const routeStops = stops.filter(st => st.lo_trinh === selectedRouteId);
    const activeOrders = orders.filter(o => routeStops.some(st => st.don_hang === o.id));
    if (activeOrders.length > 0) {
      const avgLat = activeOrders.reduce((sum, o) => sum + o.lat, 0) / activeOrders.length;
      const avgLng = activeOrders.reduce((sum, o) => sum + o.lng, 0) / activeOrders.length;
      mapCenter = [avgLat, avgLng];
    }
  }

  return (
    <div style={styles.container}>
      <div style={styles.kpiRow}>
        <div className="glass-panel" style={styles.kpiCard}>
          <Package size={24} color="var(--color-primary)" />
          <div style={styles.kpiMeta}>
            <span style={styles.kpiValue}>{totalOrdersCount}</span>
            <span style={styles.kpiLabel}>Tổng Đơn Hàng</span>
          </div>
        </div>

        <div className="glass-panel" style={styles.kpiCard}>
          <Clock size={24} color="var(--color-warning)" />
          <div style={styles.kpiMeta}>
            <span style={styles.kpiValue}>{pendingOrdersCount}</span>
            <span style={styles.kpiLabel}>Chờ Xử Lý</span>
          </div>
        </div>

        <div className="glass-panel" style={styles.kpiCard}>
          <Truck size={24} color="var(--color-cyan)" />
          <div style={styles.kpiMeta}>
            <span style={styles.kpiValue}>{routes.length}</span>
            <span style={styles.kpiLabel}>Số Lộ Trình</span>
          </div>
        </div>

        <div className="glass-panel" style={styles.kpiCard}>
          <CheckCircle size={24} color="var(--color-success)" />
          <div style={styles.kpiMeta}>
            <span style={styles.kpiValue}>{completedOrdersCount}</span>
            <span style={styles.kpiLabel}>Đã Giao Xong</span>
          </div>
        </div>
      </div>

      <div style={styles.actionRow}>
        <button
          onClick={handleOptimize}
          className="btn-primary"
          disabled={optimizing}
          style={styles.optimizeBtn}
        >
          <Play size={18} fill="white" />
          <span>{optimizing ? "Đang Tối Ưu Hóa..." : "Chạy Tối Ưu Lộ Trình"}</span>
        </button>

        <button
          onClick={() => {
            if (showHistoryPath) {
              handleClearHistoryPath();
            } else {
              setShowHistoryPath(true);
            }
          }}
          className="btn-secondary"
          style={{
            ...styles.optimizeBtn,
            background: showHistoryPath ? 'rgba(16, 185, 129, 0.15)' : 'transparent',
            borderColor: showHistoryPath ? 'var(--color-success)' : 'var(--border-glass)',
            color: showHistoryPath ? 'var(--color-success)' : 'var(--text-primary)',
          }}
        >
          <History size={18} />
          <span>{showHistoryPath ? "Đóng Tra Cứu" : "Tra Cứu Lịch Sử GPS"}</span>
        </button>
      </div>

      {showHistoryPath && (
        <div className="glass-panel animated-fade-in" style={{
          padding: '16px',
          display: 'flex',
          gap: '20px',
          alignItems: 'center',
          background: 'rgba(30, 41, 59, 0.75)',
          border: '1px solid rgba(16, 185, 129, 0.25)',
          borderRadius: '12px',
          marginBottom: '16px',
          flexWrap: 'wrap'
        }}>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
            <label style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Chọn tài xế</label>
            <select
              value={historyDriverId}
              onChange={(e) => setHistoryDriverId(e.target.value)}
              style={{
                background: 'rgba(15, 23, 42, 0.6)',
                border: '1px solid var(--border-glass)',
                borderRadius: '6px',
                padding: '6px 12px',
                color: 'var(--text-primary)',
                outline: 'none',
                minWidth: '180px'
              }}
            >
              <option value="">-- Chọn tài xế --</option>
              {drivers.map(drv => (
                <option key={drv.id} value={drv.id}>{drv.ho_ten}</option>
              ))}
            </select>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
            <label style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Chọn ngày</label>
            <input
              type="date"
              value={historyDate}
              onChange={(e) => setHistoryDate(e.target.value)}
              style={{
                background: 'rgba(15, 23, 42, 0.6)',
                border: '1px solid var(--border-glass)',
                borderRadius: '6px',
                padding: '6px 12px',
                color: 'var(--text-primary)',
                outline: 'none'
              }}
            />
          </div>

          <button
            onClick={handleFetchHistoryPath}
            disabled={historyLoading}
            className="btn-primary"
            style={{
              padding: '8px 16px',
              fontSize: '0.85rem',
              background: '#10b981',
              border: 'none',
              borderRadius: '6px',
              color: 'white',
              cursor: 'pointer',
              alignSelf: 'flex-end',
              height: '35px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '6px'
            }}
          >
            <span>{historyLoading ? "Đang tải..." : "Vẽ Hành Trình"}</span>
          </button>

          {historyPathPoints.length > 0 && (
            <button
              onClick={() => setHistoryPathPoints([])}
              className="btn-secondary"
              style={{
                padding: '8px 16px',
                fontSize: '0.85rem',
                borderRadius: '6px',
                cursor: 'pointer',
                alignSelf: 'flex-end',
                height: '35px'
              }}
            >
              Xóa đường vẽ
            </button>
          )}
        </div>
      )}

      {error && (
        <div style={styles.errorAlert}>
          <AlertTriangle size={20} color="var(--color-danger)" />
          <span>{error}</span>
        </div>
      )}

      <div style={styles.mainGrid}>
        <div className="glass-panel" style={styles.mapContainer}>
          <MapContainer
            center={DEFAULT_CENTER}
            zoom={13}
            style={{ width: '100%', height: '100%' }}
          >
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />

            <MapDragDetector onDrag={() => {
              followModeRef.current = false;
              setFollowMode(false);
            }} />

            {(() => {
              const selRoute = routes.find(r => r.id === selectedRouteId);
              const selDriverId = selRoute?.tai_xe;
              const hasLive = selDriverId && Boolean(liveDriverPositions[selDriverId]);
              return (
                <MapFollowControl
                  followMode={followMode}
                  visible={Boolean(hasLive)}
                  onActivate={() => {
                    followModeRef.current = true;
                    setFollowMode(true);
                  }}
                />
              );
            })()}

            {depots.map(dep => {
              const pos = [dep.lat, dep.lng];
              return (
                <Marker key={`depot-${dep.id}`} position={pos} icon={createSvgIcon('#f59e0b', 'depot')}>
                  <Popup>
                    <div style={styles.popup}>
                      <strong style={{ color: 'var(--color-warning)' }}>🏢 BƯU CỤC TRUNG TÂM</strong>
                      <p style={{ marginTop: '5px' }}>{dep.ten_kho}</p>
                      <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{dep.dia_chi}</p>
                    </div>
                  </Popup>
                </Marker>
              );
            })}

            {orders.map(order => {
              const isStopInSelectedRoute = !selectedRouteId || stops.some(st => st.lo_trinh === selectedRouteId && st.don_hang === order.id);
              if (!isStopInSelectedRoute) return null;
              if (order.lat == null || order.lng == null) return null;

              const pos = [order.lat, order.lng];

              let markerColor = 'var(--color-warning)';
              if (order.trang_thai === 'DA_PHAN_CONG') markerColor = 'var(--color-primary)';
              if (order.trang_thai === 'DA_GIAO') markerColor = 'var(--color-success)';

              const readyStr = new Date(order.thoi_gian_tu).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
              const dueStr = new Date(order.thoi_gian_den).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });

              return (
                <Marker key={`order-${order.id}`} position={pos} icon={createSvgIcon(markerColor, 'order')}>
                  <Popup>
                    <div style={styles.popup}>
                      <strong style={{ color: markerColor }}>📦 ĐƠN HÀNG #{order.id}</strong>
                      <p style={{ fontWeight: 600, marginTop: '4px' }}>Khách hàng: {order.khach_hang_name || 'Khách lẻ'}</p>
                      <p style={{ fontSize: '0.85rem' }}>Khối lượng: <strong>{order.khoi_luong} kg</strong></p>
                      <p style={{ fontSize: '0.85rem' }}>Khung giờ giao: {readyStr} - {dueStr}</p>
                      <p style={{ fontSize: '0.85rem' }}>Trạng thái: <strong>{
                        order.trang_thai === 'CHO_XU_LY' ? 'Chờ xếp tuyến' :
                          order.trang_thai === 'DA_PHAN_CONG' ? 'Đã xếp tuyến' : 'Đã giao thành công'
                      }</strong></p>
                    </div>
                  </Popup>
                </Marker>
              );
            })}

            {drivers.map(drv => {
              const activeRoute = routes.find(r => r.id === selectedRouteId);
              const isDriverOfSelectedRoute = selectedRouteId ? (activeRoute && activeRoute.tai_xe === drv.id) : true;
              if (!isDriverOfSelectedRoute) return null;

              const assignedRoute = routes.find(r => r.tai_xe === drv.id);

              let currentPos = null;
              if (liveDriverPositions[drv.id]) {
                currentPos = liveDriverPositions[drv.id];
              } else if (assignedRoute) {
                const routeStops = stops.filter(st => st.lo_trinh === assignedRoute.id);
                const lastDeliveredStop = [...routeStops].reverse().find(st => st.trang_thai === 'DA_GIAO' || st.trang_thai === 'DA_DEN' || st.trang_thai === 'THAT_BAI');
                if (lastDeliveredStop) {
                  const lastOrder = orders.find(o => o.id === lastDeliveredStop.don_hang);
                  if (lastOrder && lastOrder.lat != null && lastOrder.lng != null) {
                    currentPos = [lastOrder.lat, lastOrder.lng];
                  }
                }
              }

              if (!currentPos && drv.lat != null && drv.lng != null) {
                currentPos = [drv.lat, drv.lng];
              }

              if (!currentPos && activeRoute && activeRoute.kho_hang) {
                const depotObj = depots.find(d => d.id === activeRoute.kho_hang) || depots[0];
                if (depotObj) currentPos = [depotObj.lat, depotObj.lng];
              }
              if (!currentPos) return null;

              const routeStops = assignedRoute ? stops.filter(st => st.lo_trinh === assignedRoute.id) : [];
              const totalStopsCount = routeStops.length;
              const completedStopsCount = routeStops.filter(st => st.trang_thai === 'DA_GIAO').length;
              const isLive = Boolean(liveDriverPositions[drv.id]);

              const isAutoFollow = isLive && Boolean(selectedRouteId)
                && (assignedRoute?.id === selectedRouteId)
                && followMode;

              return (
                <AnimatedDriverMarker
                  key={`driver-${drv.id}`}
                  driverId={drv.id}
                  position={currentPos}
                  icon={createSvgIcon('var(--color-danger)', 'driver')}
                  followDriver={isAutoFollow}
                />
              );
            })}

            {routes.map((rt, idx) => {
              if (selectedRouteId && rt.id !== selectedRouteId) return null;
              const routeStops = stops
                .filter(st => st.lo_trinh === rt.id)
                .sort((a, b) => a.thu_tu_giao - b.thu_tu_giao);

              if (routeStops.length === 0) return null;

              const depotObj = depots.find(d => d.id === rt.kho_hang);
              if (!depotObj) return null;

              const depotPos = [depotObj.lat, depotObj.lng];

              const getOrderCoords = (orderId) => {
                const order = orders.find(o => o.id === orderId);
                return order && order.lat !== null && order.lng !== null ? [order.lat, order.lng] : null;
              };

              const straightPositions = [
                depotPos,
                ...routeStops.map(st => getOrderCoords(st.don_hang)).filter(pos => pos !== null),
                depotPos
              ];

              const isSelected = selectedRouteId === rt.id;
              const positions = (isSelected && streetPaths[rt.id]) ? streetPaths[rt.id] : straightPositions;
              const color = routeColors[idx % routeColors.length];

              return (
                <React.Fragment key={`route-group-${rt.id}`}>
                  <Polyline
                    positions={positions}
                    color="#000000"
                    weight={isSelected ? 8 : 5}
                    opacity={isSelected ? 0.6 : 0.25}
                  />
                  <Polyline
                    positions={positions}
                    color={color}
                    weight={isSelected ? 5 : 3}
                    opacity={isSelected ? 1.0 : 0.7}
                  />
                </React.Fragment>
              );
            })}

            {showHistoryPath && historyPathPoints.length > 0 && (
              <>
                <Polyline
                  positions={historyPathPoints}
                  color="#10b981"
                  weight={5}
                  opacity={0.9}
                />
                <Marker position={historyPathPoints[0]} icon={createSvgIcon('#10b981', 'depot')}>
                  <Popup>
                    <div style={styles.popup}>
                      <strong style={{ color: '#10b981' }}>🟢 BAT DAU HANH TRINH</strong>
                      <p style={{ fontSize: '0.8rem', marginTop: '4px' }}>Diem ghi nhan GPS dau tien</p>
                    </div>
                  </Popup>
                </Marker>
                <Marker position={historyPathPoints[historyPathPoints.length - 1]} icon={createSvgIcon('#ef4444', 'driver')}>
                  <Popup>
                    <div style={styles.popup}>
                      <strong style={{ color: '#ef4444' }}>🔴 VI TRI CUOI CUNG</strong>
                      <p style={{ fontSize: '0.8rem', marginTop: '4px' }}>Diem ghi nhan GPS cuoi cung</p>
                    </div>
                  </Popup>
                </Marker>
              </>
            )}
          </MapContainer>
        </div>

        <div className="glass-panel" style={styles.routesList}>
          <h3 style={styles.panelTitle}>Danh Sách Lộ Trình Tối Ưu</h3>

          <div style={styles.filterControls}>
            <div style={styles.tabRow}>
              <button
                onClick={() => { setStatusFilter('ALL'); setSelectedRouteId(null); }}
                style={{
                  ...styles.tabBtn,
                  borderBottomColor: statusFilter === 'ALL' ? 'var(--color-primary)' : 'transparent',
                  color: statusFilter === 'ALL' ? 'var(--text-primary)' : 'var(--text-secondary)'
                }}
              >
                Tất cả
              </button>
              <button
                onClick={() => { setStatusFilter('DE_XUAT'); setSelectedRouteId(null); }}
                style={{
                  ...styles.tabBtn,
                  borderBottomColor: statusFilter === 'DE_XUAT' ? 'var(--color-primary)' : 'transparent',
                  color: statusFilter === 'DE_XUAT' ? 'var(--text-primary)' : 'var(--text-secondary)'
                }}
              >
                Đề xuất
              </button>
              <button
                onClick={() => { setStatusFilter('DANG_CHAY'); setSelectedRouteId(null); }}
                style={{
                  ...styles.tabBtn,
                  borderBottomColor: statusFilter === 'DANG_CHAY' ? 'var(--color-primary)' : 'transparent',
                  color: statusFilter === 'DANG_CHAY' ? 'var(--text-primary)' : 'var(--text-secondary)'
                }}
              >
                Đang giao
              </button>
              <button
                onClick={() => { setStatusFilter('HOAN_THANH'); setSelectedRouteId(null); }}
                style={{
                  ...styles.tabBtn,
                  borderBottomColor: statusFilter === 'HOAN_THANH' ? 'var(--color-primary)' : 'transparent',
                  color: statusFilter === 'HOAN_THANH' ? 'var(--text-primary)' : 'var(--text-secondary)'
                }}
              >
                Hoàn thành
              </button>
            </div>

            <input
              type="text"
              placeholder="🔍 Tìm tài xế, biển số, mã đơn..."
              value={searchQuery}
              onChange={(e) => { setSearchQuery(e.target.value); setSelectedRouteId(null); }}
              style={styles.searchInput}
            />
          </div>

          {statusFilter === 'DE_XUAT' && (
            <div style={{ marginTop: '10px', marginBottom: '8px' }}>
              <button
                onClick={handleApproveAllRoutes}
                className="btn-success"
                style={{
                  width: '100%',
                  padding: '9px 16px',
                  fontSize: '0.85rem',
                  background: 'var(--color-success)',
                  border: 'none',
                  borderRadius: '8px',
                  color: 'white',
                  fontWeight: 'bold',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '8px',
                  boxShadow: '0 4px 12px rgba(16, 185, 129, 0.3)'
                }}
              >
                <span>Duyệt Tất Cả Lộ Trình ({routes.filter(r => r.trang_thai === 'DE_XUAT' && r.tai_xe).length})</span>
              </button>
            </div>
          )}

          {selectedRouteId && (
            <div style={{
              fontSize: '0.8rem',
              color: 'var(--color-cyan)',
              marginBottom: '12px',
              cursor: 'pointer',
              display: 'inline-block',
              fontWeight: '600'
            }} onClick={() => setSelectedRouteId(null)}>
              🔍 Đang lọc Tuyến #{selectedRouteId} (Click để hiển thị tất cả)
            </div>
          )}
          <div style={styles.routesScroll}>
            {filteredRoutes.length === 0 ? (
              <div style={styles.emptyContainer}>
                <Truck size={36} color="var(--text-secondary)" style={{ marginBottom: '10px' }} />
                <p style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                  {routes.length === 0 ? "Chưa có lộ trình nào được tạo." : "Không tìm thấy lộ trình phù hợp."}
                </p>
                <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
                  {routes.length === 0 ? "Nhấn nút 'Chạy Tối Ưu Lộ Trình' phía trên để phân tuyến xe." : "Vui lòng thử lại với từ khóa hoặc tab bộ lọc khác."}
                </p>
              </div>
            ) : (
              filteredRoutes.map((rt, idx) => {
                const color = routeColors[idx % routeColors.length];
                const routeStops = stops.filter(st => st.lo_trinh === rt.id).sort((a, b) => a.thu_tu_giao - b.thu_tu_giao);

                const completedStopsCount = routeStops.filter(st => st.trang_thai === 'DA_GIAO').length;
                const totalStopsCount = routeStops.length;

                let startHour = 7;
                let startMin = 0;
                if (rt.tai_xe) {
                  const dr = drivers.find(d => d.id === (rt.tai_xe.id || rt.tai_xe));
                  if (dr && dr.gio_bat_dau_ca) {
                    const parts = dr.gio_bat_dau_ca.split(':');
                    startHour = parseInt(parts[0], 10);
                    startMin = parseInt(parts[1], 10);
                  }
                }
                const routeStartDate = new Date();
                routeStartDate.setHours(startHour, startMin, 0, 0);
                let end = new Date(routeStartDate.getTime() + (rt.tong_thoi_gian || 0) * 1000);

                if (routeStops.length > 0) {
                  const lastStop = routeStops[routeStops.length - 1];
                  const lastOrder = orders.find(o => o.id === (lastStop.don_hang?.id || lastStop.don_hang));
                  if (lastOrder && lastOrder.thoi_gian_tu) {
                    const lastReadyDate = new Date(lastOrder.thoi_gian_tu);
                    const lastFinishTime = new Date(routeStartDate.getFullYear(), routeStartDate.getMonth(), routeStartDate.getDate(), lastReadyDate.getHours(), lastReadyDate.getMinutes() + 15);
                    if (lastFinishTime > end) {
                      end = lastFinishTime;
                    }
                  }
                }

                const routeEndTime = rt.trang_thai === 'HOAN_THANH'
                  ? 'Đã hoàn thành'
                  : end.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });

                const isSelected = selectedRouteId === rt.id;
                return (
                  <div
                    key={rt.id}
                    onClick={(e) => {
                      if (e.target.tagName === 'BUTTON') return;
                      const newId = isSelected ? null : rt.id;
                      setSelectedRouteId(newId);
                      if (newId) {
                        followModeRef.current = true;
                        setFollowMode(true);
                      }
                    }}
                    style={{
                      ...styles.routeCard,
                      borderLeftColor: color,
                      cursor: 'pointer',
                      transform: isSelected ? 'scale(1.02)' : 'none',
                      boxShadow: isSelected ? `0 0 15px ${color}40` : 'none',
                      borderColor: isSelected ? color : 'var(--border-glass)',
                      transition: 'all 0.2s ease',
                    }}
                  >
                    <div style={styles.routeHeader}>
                      <div style={{ display: 'flex', alignItems: 'center' }}>
                        <span style={{ ...styles.routeIndicator, backgroundColor: color }}>
                          Tuyến #{rt.id}
                        </span>
                        <span style={{
                          ...styles.statusBadge,
                          backgroundColor:
                            rt.trang_thai === 'DE_XUAT' ? 'rgba(239, 68, 68, 0.15)' :
                              rt.trang_thai === 'DA_DUYET' ? 'rgba(59, 130, 246, 0.15)' :
                                rt.trang_thai === 'DANG_CHAY' ? 'rgba(16, 185, 129, 0.15)' :
                                  rt.trang_thai === 'TAM_NGHI' ? 'rgba(245, 158, 11, 0.15)' :
                                    rt.trang_thai === 'TU_CHOI' ? 'rgba(239, 68, 68, 0.25)' : 'rgba(255, 255, 255, 0.1)',
                          color:
                            rt.trang_thai === 'DE_XUAT' ? 'var(--color-danger)' :
                              rt.trang_thai === 'DA_DUYET' ? 'var(--color-primary)' :
                                rt.trang_thai === 'DANG_CHAY' ? 'var(--color-success)' :
                                  rt.trang_thai === 'TAM_NGHI' ? 'var(--color-warning)' :
                                    rt.trang_thai === 'TU_CHOI' ? '#ef4444' : 'var(--text-secondary)',
                          border: `1px solid ${rt.trang_thai === 'DE_XUAT' ? 'rgba(239, 68, 68, 0.3)' :
                            rt.trang_thai === 'DA_DUYET' ? 'rgba(59, 130, 246, 0.3)' :
                              rt.trang_thai === 'DANG_CHAY' ? 'rgba(16, 185, 129, 0.3)' :
                                rt.trang_thai === 'TAM_NGHI' ? 'rgba(245, 158, 11, 0.3)' :
                                  rt.trang_thai === 'TU_CHOI' ? 'rgba(239, 68, 68, 0.5)' : 'rgba(255, 255, 255, 0.2)'
                            }`
                        }}>
                          {
                            rt.trang_thai === 'DE_XUAT' ? 'Đề xuất' :
                              rt.trang_thai === 'DA_DUYET' ? 'Đã duyệt' :
                                rt.trang_thai === 'DANG_CHAY' ? 'Đang giao' :
                                  rt.trang_thai === 'TAM_NGHI' ? '☕ Tạm nghỉ' :
                                    rt.trang_thai === 'TU_CHOI' ? 'Bị hủy' : 'Hoàn thành'
                          }
                        </span>
                      </div>
                      <span style={styles.routeDistance}>{rt.tong_quang_duong} km</span>
                    </div>

                    <div style={styles.routeInfo}>
                      {!isSelected ? (
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.85rem' }}>
                          <span>Tài xế: <strong style={{ color: rt.tai_xe_name ? 'var(--text-primary)' : 'var(--color-warning)' }}>{rt.tai_xe_name || '⚠️ Chưa gán'}</strong></span>
                          <span style={{ color: 'var(--text-secondary)' }}>Tiến độ: <strong>{completedStopsCount}/{totalStopsCount} đơn</strong></span>
                        </div>
                      ) : (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.88rem' }}>
                          <p>Tài xế: <strong style={{ color: rt.tai_xe_name ? 'var(--text-primary)' : 'var(--color-warning)' }}>{rt.tai_xe_name || '⚠️ Chưa chỉ định'}</strong></p>
                          <p>Biển số xe: <strong style={{ color: rt.xe_bien_so ? 'var(--text-primary)' : 'var(--text-secondary)' }}>{rt.xe_bien_so || 'Chưa chỉ định'}</strong></p>
                          <p>Tiến độ giao hàng: <strong style={{ color: 'var(--text-primary)' }}>{completedStopsCount} / {totalStopsCount} đơn</strong></p>
                          <p>Dự kiến xong chuyến: <strong style={{ color: 'var(--text-primary)' }}>{routeEndTime}</strong></p>
                        </div>
                      )}
                    </div>

                    {isSelected && rt.trang_thai === 'DE_XUAT' && (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginTop: '10px' }}>
                        {!rt.tai_xe && (
                          <div 
                            onClick={(e) => e.stopPropagation()}
                            style={{
                              display: 'flex',
                              flexDirection: 'column',
                              gap: '6px',
                              background: 'rgba(245, 158, 11, 0.08)',
                              border: '1px solid rgba(245, 158, 11, 0.3)',
                              borderRadius: '8px',
                              padding: '10px 12px',
                              width: '100%',
                              boxSizing: 'border-box'
                            }}
                          >
                            <span style={{ fontSize: '0.82rem', color: 'var(--color-warning)', fontWeight: 500 }}>
                              Phân công tài xế thủ công:
                            </span>
                            <select
                              onClick={(e) => e.stopPropagation()}
                              onPointerDown={(e) => {
                                e.target.value = "";
                              }}
                              onChange={(e) => {
                                e.stopPropagation();
                                const val = e.target.value;
                                if (!val) return;
                                setSelectedDriverMap(prev => ({ ...prev, [rt.id]: val }));
                                handleAssignDriver(rt.id, val);
                              }}
                              value={selectedDriverMap[rt.id] || ""}
                              style={{
                                background: 'var(--bg-primary)',
                                color: 'var(--text-primary)',
                                border: '1px solid rgba(245, 158, 11, 0.4)',
                                borderRadius: '6px',
                                padding: '6px 10px',
                                fontSize: '0.82rem',
                                cursor: 'pointer',
                                width: '100%',
                                outline: 'none'
                              }}
                            >
                              <option value="">-- Chọn tài xế phân công --</option>
                              {(() => {
                                const assignedDriverIds = new Set(routes.map(r => r.tai_xe).filter(Boolean));
                                const availableDrivers = drivers.filter(d => 
                                  (d.tinh_trang_lam_viec === 'DANG_LAM_VIEC' || !d.tinh_trang_lam_viec) && !assignedDriverIds.has(d.id)
                                );
                                
                                if (availableDrivers.length === 0) {
                                  return <option value="" disabled>Không có tài xế rảnh đi làm hôm nay</option>;
                                }
                                
                                return availableDrivers.map(d => (
                                  <option key={d.id} value={d.id}>
                                    {d.ho_ten} ({d.gio_bat_dau_ca || '07:30'} - {d.gio_ket_thuc_ca || '17:30'})
                                  </option>
                                ));
                              })()}
                            </select>
                          </div>
                        )}

                        <div style={{ display: 'flex', gap: '10px' }}>
                          <button
                            onClick={() => handleApproveRoute(rt.id)}
                            disabled={!rt.tai_xe}
                            style={{
                              ...styles.approveBtn,
                              flex: 1,
                              opacity: !rt.tai_xe ? 0.5 : 1,
                              cursor: !rt.tai_xe ? 'not-allowed' : 'pointer',
                              background: !rt.tai_xe ? 'var(--bg-secondary)' : 'var(--color-success)'
                            }}
                            title={!rt.tai_xe ? "Vui lòng phân công tài xế trước khi duyệt" : "Duyệt lộ trình"}
                          >
                            {!rt.tai_xe ? 'Chưa Có Tài Xế' : 'Duyệt Lộ Trình'}
                          </button>

                          <button
                            onClick={() => handleRejectRoute(rt.id)}
                            style={{
                              ...styles.approveBtn,
                              background: 'var(--color-danger)',
                              flex: 1
                            }}
                          >
                            Từ Chối Lộ Trình
                          </button>
                        </div>
                      </div>
                    )}

                    {isSelected && (rt.trang_thai === 'DA_DUYET' || rt.trang_thai === 'DANG_CHAY') && (
                      <div onClick={(e) => e.stopPropagation()} style={{
                        marginTop: '10px',
                        marginBottom: '10px'
                      }}>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            setExpandedEmergencyRouteId(prev => prev === rt.id ? null : rt.id);
                          }}
                          style={{
                            width: '100%',
                            padding: '8px 12px',
                            fontSize: '0.8rem',
                            background: expandedEmergencyRouteId === rt.id ? 'rgba(59, 130, 246, 0.2)' : 'rgba(59, 130, 246, 0.1)',
                            border: '1px solid rgba(59, 130, 246, 0.4)',
                            borderRadius: '6px',
                            color: '#60a5fa',
                            fontWeight: 'bold',
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between'
                          }}
                        >
                          <span>Xử lý lộ trình</span>
                          <span>{expandedEmergencyRouteId === rt.id ? '▲ Thu gọn' : '▼ Mở rộng'}</span>
                        </button>

                        {expandedEmergencyRouteId === rt.id && (
                          <div style={{
                            marginTop: '8px',
                            display: 'flex',
                            flexDirection: 'column',
                            gap: '12px',
                            background: 'rgba(59, 130, 246, 0.06)',
                            border: '1px solid rgba(59, 130, 246, 0.25)',
                            borderRadius: '8px',
                            padding: '12px'
                          }}>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                              <label style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>Thay đổi tài xế đảm nhận:</label>
                              <select
                                onClick={(e) => e.stopPropagation()}
                                onPointerDown={(e) => {
                                  e.target.value = "";
                                }}
                                onChange={(e) => {
                                  e.stopPropagation();
                                  const val = e.target.value;
                                  if (!val) return;
                                  setSelectedDriverMap(prev => ({ ...prev, [rt.id]: val }));
                                  handleAssignDriver(rt.id, val);
                                }}
                                value={selectedDriverMap[rt.id] || ""}
                                style={{
                                  background: 'var(--bg-primary)',
                                  color: 'var(--text-primary)',
                                  border: '1px solid rgba(59, 130, 246, 0.4)',
                                  borderRadius: '6px',
                                  padding: '6px 10px',
                                  fontSize: '0.8rem',
                                  cursor: 'pointer',
                                  width: '100%',
                                  outline: 'none'
                                }}
                              >
                                <option value="">-- Chọn tài xế thay thế --</option>
                                {(() => {
                                  const assignedDriverIds = new Set(routes.map(r => r.tai_xe).filter(Boolean));
                                  const availableDrivers = drivers.filter(d => 
                                    (d.tinh_trang_lam_viec === 'DANG_LAM_VIEC' || !d.tinh_trang_lam_viec) && !assignedDriverIds.has(d.id)
                                  );
                                  if (availableDrivers.length === 0) {
                                    return <option value="" disabled>Không có tài xế rảnh thay thế</option>;
                                  }
                                  return availableDrivers.map(d => (
                                    <option key={d.id} value={d.id}>
                                      🔄 Đổi sang {d.ho_ten} ({d.gio_bat_dau_ca || '07:30'} - {d.gio_ket_thuc_ca || '17:30'})
                                    </option>
                                  ));
                                })()}
                              </select>
                            </div>

                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                handleRejectRoute(rt.id);
                              }}
                              className="btn-danger"
                              style={{
                                width: '100%',
                                padding: '8px 12px',
                                fontSize: '0.8rem',
                                background: 'var(--color-danger)',
                                border: 'none',
                                borderRadius: '6px',
                                color: 'white',
                                fontWeight: 'bold',
                                cursor: 'pointer',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                gap: '6px'
                              }}
                            >
                              <span>Hủy Lộ Trình</span>
                            </button>
                          </div>
                        )}
                      </div>
                    )}

                    {isSelected && rt.trang_thai === 'TAM_NGHI' && (
                      <div style={{
                        background: 'rgba(245, 158, 11, 0.08)',
                        border: '1px solid rgba(245, 158, 11, 0.2)',
                        borderRadius: '8px',
                        padding: '8px 12px',
                        fontSize: '0.8rem',
                        color: 'var(--color-warning)',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px'
                      }}>
                        <span>Tài xế đang tạm nghỉ trưa / dừng chân dọc đường.</span>
                      </div>
                    )}

                    {isSelected && (
                      <div style={styles.stopsTimeline}>
                        <span style={styles.timelineTitle}>Lịch trình giao (Thứ tự tối ưu):</span>
                        <div style={styles.timelineWrapper}>
                          <div style={styles.timelineNode}>Bưu cục xuất phát</div>
                          {routeStops.map(st => {
                            const order = orders.find(o => o.id === st.don_hang);
                            const orderName = order ? order.khach_hang_name : `Đơn #${st.don_hang}`;

                            let stopStatusText = '';
                            let stopColor = 'var(--color-cyan)';

                            if (st.trang_thai === 'DA_GIAO' || order?.trang_thai === 'DA_GIAO') {
                              stopStatusText = 'Đã giao';
                              stopColor = 'var(--color-success)';
                            } else if (st.trang_thai === 'THAT_BAI' || order?.trang_thai === 'THAT_BAI') {
                              stopStatusText = 'Thất bại';
                              stopColor = 'var(--color-danger)';
                            } else if (st.trang_thai === 'DA_DEN' || order?.trang_thai === 'DANG_GIAO') {
                              stopStatusText = 'Đang giao';
                              stopColor = 'var(--color-primary)';
                            } else {
                              stopStatusText = rt.trang_thai === 'TAM_NGHI' ? 'Chờ chạy tiếp' : 'Chờ giao';
                            }

                            return (
                              <div key={st.id} style={styles.timelineNode}>
                                {orderName} <span style={{
                                  ...styles.timelineEta,
                                  color: stopColor,
                                  fontWeight: (st.trang_thai === 'THAT_BAI' || order?.trang_thai === 'THAT_BAI') ? 'bold' : 'normal'
                                }}>({stopStatusText})</span>
                              </div>
                            );

                          })}
                          <div style={styles.timelineNode}>Bưu cục (Trở về kho)</div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>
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
  kpiRow: {
    display: 'flex',
    gap: '20px',
    flexWrap: 'wrap',
    alignItems: 'center',
  },
  kpiCard: {
    flex: '1 1 200px',
    padding: '20px',
    display: 'flex',
    alignItems: 'center',
    gap: '16px',
  },
  actionRow: {
    display: 'flex',
    gap: '16px',
    alignItems: 'center',
    marginTop: '-8px',
  },
  kpiMeta: {
    display: 'flex',
    flexDirection: 'column',
  },
  kpiValue: {
    fontSize: '1.5rem',
    fontWeight: '700',
    color: 'var(--text-primary)',
    lineHeight: '1.2',
  },
  kpiLabel: {
    fontSize: '0.8rem',
    color: 'var(--text-secondary)',
    fontWeight: '500',
  },
  optimizeBtn: {
    padding: '16px 24px',
    fontSize: '0.95rem',
    fontWeight: '600',
    flexShrink: 0,
    boxShadow: '0 4px 20px rgba(59, 130, 246, 0.4)',
  },
  errorAlert: {
    background: 'rgba(239, 68, 68, 0.1)',
    border: '1px solid rgba(239, 68, 68, 0.2)',
    borderRadius: '12px',
    padding: '16px',
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
    color: 'var(--text-primary)',
  },
  mainGrid: {
    display: 'grid',
    gridTemplateColumns: '2fr 1fr',
    gap: '24px',
    flexGrow: 1,
    minHeight: '750px',
    height: 'calc(100vh - 130px)',
  },
  mapContainer: {
    height: '100%',
    padding: '8px',
  },
  popup: {
    fontSize: '0.85rem',
    lineHeight: '1.4',
    color: 'var(--text-primary)',
  },
  routesList: {
    height: '100%',
    padding: '24px',
    display: 'flex',
    flexDirection: 'column',
    overflow: 'hidden',
  },
  panelTitle: {
    fontSize: '1.15rem',
    fontWeight: '700',
    marginBottom: '16px',
    color: 'var(--text-primary)',
    borderBottom: '1px solid var(--border-glass)',
    paddingBottom: '10px',
  },
  routesScroll: {
    display: 'flex',
    flexDirection: 'column',
    gap: '16px',
    overflowY: 'auto',
    flexGrow: 1,
    paddingRight: '6px',
  },
  emptyContainer: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    textAlign: 'center',
    height: '100%',
    padding: '20px',
  },
  routeCard: {
    background: 'rgba(255, 255, 255, 0.02)',
    border: '1px solid var(--border-glass)',
    borderLeftWidth: '5px',
    borderLeftStyle: 'solid',
    borderRadius: '10px',
    padding: '14px',
    display: 'flex',
    flexDirection: 'column',
    gap: '10px',
    flexShrink: 0,
  },
  routeHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  routeIndicator: {
    padding: '4px 10px',
    borderRadius: '6px',
    fontSize: '0.75rem',
    fontWeight: '700',
    color: 'white',
  },
  statusBadge: {
    padding: '2px 8px',
    borderRadius: '4px',
    fontSize: '0.7rem',
    fontWeight: '700',
    marginLeft: '8px',
    textTransform: 'uppercase',
  },
  routeDistance: {
    fontSize: '0.95rem',
    fontWeight: '600',
    color: 'var(--text-primary)',
  },
  routeInfo: {
    fontSize: '0.88rem',
    color: 'var(--text-secondary)',
    lineHeight: '1.4',
    background: 'rgba(0,0,0,0.18)',
    padding: '8px 12px',
    borderRadius: '8px',
  },
  approveBtn: {
    padding: '10px 14px',
    fontSize: '0.85rem',
    fontWeight: '600',
    borderRadius: '6px',
    backgroundColor: 'var(--color-success)',
    color: 'white',
    border: 'none',
    cursor: 'pointer',
    marginTop: '2px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '6px',
    transition: 'opacity 0.2s',
    boxShadow: '0 4px 12px rgba(16, 185, 129, 0.3)',
  },
  stopsTimeline: {
    display: 'flex',
    flexDirection: 'column',
    gap: '8px',
    background: 'rgba(0, 0, 0, 0.25)',
    padding: '12px',
    borderRadius: '8px',
    border: '1px solid rgba(255, 255, 255, 0.03)',
  },
  timelineTitle: {
    fontSize: '0.8rem',
    color: 'var(--text-secondary)',
    fontWeight: '700',
    borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
    paddingBottom: '4px',
    marginBottom: '4px',
  },
  timelineWrapper: {
    display: 'flex',
    flexDirection: 'column',
    borderLeft: '1.5px dashed var(--border-glass)',
    paddingLeft: '12px',
    gap: '6px',
    maxHeight: '180px',
    overflowY: 'auto',
    paddingRight: '4px',
  },
  timelineNode: {
    fontSize: '0.82rem',
    color: 'var(--text-primary)',
    position: 'relative',
    lineHeight: '1.3',
  },
  timelineEta: {
    color: 'var(--color-cyan)',
    fontSize: '0.75rem',
    fontWeight: 'bold',
  },
  filterControls: {
    display: 'flex',
    flexDirection: 'column',
    gap: '12px',
    marginBottom: '16px',
    borderBottom: '1px solid var(--border-glass)',
    paddingBottom: '16px',
  },
  tabRow: {
    display: 'flex',
    gap: '8px',
    borderBottom: '1px solid rgba(255,255,255,0.05)',
  },
  tabBtn: {
    background: 'none',
    border: 'none',
    borderBottom: '2px solid transparent',
    padding: '8px 12px',
    fontSize: '0.85rem',
    fontWeight: '600',
    cursor: 'pointer',
    color: 'var(--text-secondary)',
    transition: 'all 0.2s',
    outline: 'none',
  },
  searchInput: {
    padding: '10px 16px',
    borderRadius: '8px',
    border: '1px solid var(--border-glass)',
    background: 'rgba(255,255,255,0.03)',
    color: 'var(--text-primary)',
    fontSize: '0.85rem',
    outline: 'none',
    transition: 'border-color 0.2s',
  }
};
