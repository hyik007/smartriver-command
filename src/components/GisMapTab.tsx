import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import {
  CheckCircle2,
  Crosshair,
  MapPin,
  Navigation,
  Radio,
  RotateCcw,
  Warehouse,
  Waves,
  X,
} from 'lucide-react';
import { SegmentedControl } from 'glisse';
import { api, calcDistanceMeters, cleanText, isAdminRole } from '../lib/api';
import {
  getLiveBoxCoords,
  reverseGeocodeBoxName,
  SUNGAI_TIRAM_BOX,
  SUNGAI_TIRAM_RIVER_POLYLINE,
  SUNGAI_TIRAM_WAREHOUSE,
} from '../lib/riverMap';
import type {
  BoxLocation,
  DeviceNode,
  LocationReasonItem,
  RbacUser,
  WorkerAccountability,
} from '../types';

interface GisMapTabProps {
  devices: Record<string, DeviceNode>;
  activeDeviceId: string;
  users: Record<string, RbacUser>;
  focusTarget: { lat: number; lon: number; label: string; ts: number } | null;
  accountability?: Record<string, WorkerAccountability>;
  locationReasons?: LocationReasonItem[];
  boxRadiusM?: number;
  boxLocation?: BoxLocation;
  isAdmin?: boolean;
  startRelocateMode?: boolean;
  onRelocateStarted?: () => void;
  onRefresh?: () => void;
  showToast?: (msg: string) => void;
}

export const GisMapTab: React.FC<GisMapTabProps> = ({
  devices,
  activeDeviceId,
  users,
  focusTarget,
  accountability = {},
  locationReasons = [],
  boxRadiusM = 100,
  boxLocation,
  isAdmin = true,
  startRelocateMode = false,
  onRelocateStarted,
  onRefresh,
  showToast,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const tileLayerRef = useRef<L.TileLayer | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);
  const [tileMode, setTileMode] = useState<'street' | 'satellite'>('street');
  const [busyId, setBusyId] = useState('');
  const [relocateMode, setRelocateMode] = useState(false);
  const [relocateBusy, setRelocateBusy] = useState(false);
  const [draftLoc, setDraftLoc] = useState<{ lat: number; lon: number } | null>(null);
  const [draftName, setDraftName] = useState('');

  const liveBox = getLiveBoxCoords(devices, activeDeviceId, boxLocation);
  const nodeList = Object.values(devices || {});
  const workerList = Object.values(users || {}).filter((u) => !isAdminRole(u.role));

  useEffect(() => {
    if (startRelocateMode && isAdmin) {
      setRelocateMode(true);
      setDraftLoc({ lat: liveBox.lat, lon: liveBox.lon });
      setDraftName('');
      onRelocateStarted?.();
    }
  }, [startRelocateMode, isAdmin, liveBox.lat, liveBox.lon, onRelocateStarted]);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: [liveBox.lat, liveBox.lon],
      zoom: 15,
    });
    const baseLayer = L.tileLayer(
      'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
      {
        attribution: '© OpenStreetMap contributors',
        maxZoom: 19,
      }
    ).addTo(map);

    const group = L.layerGroup().addTo(map);
    mapRef.current = map;
    tileLayerRef.current = baseLayer;
    layerGroupRef.current = group;

    const timer = setTimeout(() => map.invalidateSize(), 150);
    return () => {
      clearTimeout(timer);
      map.remove();
      mapRef.current = null;
      tileLayerRef.current = null;
      layerGroupRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (tileLayerRef.current) {
      tileLayerRef.current.remove();
      tileLayerRef.current = null;
    }
    const url =
      tileMode === 'satellite'
        ? 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
        : 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';
    const attribution =
      tileMode === 'satellite'
        ? 'Tiles © Esri World Imagery'
        : '© OpenStreetMap contributors';
    tileLayerRef.current = L.tileLayer(url, { attribution, maxZoom: 19 }).addTo(map);
  }, [tileMode]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (!relocateMode || !isAdmin) return;
    const onMapClick = (e: L.LeafletMouseEvent) => {
      setDraftLoc({
        lat: Number(e.latlng.lat.toFixed(6)),
        lon: Number(e.latlng.lng.toFixed(6)),
      });
    };
    map.on('click', onMapClick);
    return () => {
      map.off('click', onMapClick);
    };
  }, [relocateMode, isAdmin]);

  useEffect(() => {
    const map = mapRef.current;
    const group = layerGroupRef.current;
    if (!map || !group) return;

    group.clearLayers();

    // Sungai Tiram river channel overlay
    L.polyline(SUNGAI_TIRAM_RIVER_POLYLINE, {
      color: '#38BDF8',
      weight: 10,
      opacity: 0.25,
      lineJoin: 'round',
    }).addTo(group);
    L.polyline(SUNGAI_TIRAM_RIVER_POLYLINE, {
      color: '#0284C7',
      weight: 4,
      opacity: 0.9,
      lineJoin: 'round',
    })
      .bindTooltip('Sungai Tiram River Channel', { sticky: true })
      .addTo(group);

    // Active Box Verification Zone + 500m Sector Ring
    L.circle([liveBox.lat, liveBox.lon], {
      radius: boxRadiusM,
      color: '#059669',
      fillColor: '#10B981',
      fillOpacity: 0.14,
      weight: 2,
    })
      .bindPopup(
        `<b>Sensor Box Zone (${boxRadiusM}m)</b><br/>Operators check in within ${boxRadiusM}m of ${activeDeviceId} or submit a location note.`
      )
      .addTo(group);

    L.circle([liveBox.lat, liveBox.lon], {
      radius: 500,
      color: '#0D9488',
      fillColor: '#14B8A6',
      fillOpacity: 0.04,
      weight: 1.5,
      dashArray: '5,5',
    }).addTo(group);

    // Draft relocation target preview pin (when HQ Admin is relocating)
    if (relocateMode && isAdmin && draftLoc) {
      L.circle([draftLoc.lat, draftLoc.lon], {
        radius: boxRadiusM,
        color: '#D97706',
        fillColor: '#F59E0B',
        fillOpacity: 0.18,
        weight: 2,
        dashArray: '6,5',
      }).addTo(group);
      const draftIcon = L.divIcon({
        className: 'sr-custom-pin',
        html: `<div style="display:inline-flex;align-items:center;gap:6px;background:#D97706;color:#fff;padding:4px 10px;border-radius:999px;font-family:JetBrains Mono,monospace;font-size:11px;font-weight:700;border:2px solid #fff;box-shadow:0 3px 12px rgba(217,119,6,0.45);white-space:nowrap;"><span style="width:7px;height:7px;border-radius:999px;background:#FEF3C7;display:inline-block;"></span>NEW BOX PIN</div>`,
        iconSize: [122, 26],
        iconAnchor: [61, 13],
      });
      L.marker([draftLoc.lat, draftLoc.lon], { icon: draftIcon }).addTo(group);
    }

    // HQ Central Warehouse Pin (clean vector dot + crisp pill, no emojis)
    const whIcon = L.divIcon({
      className: 'sr-custom-pin',
      html: `<div style="display:inline-flex;align-items:center;gap:6px;background:#0F172A;color:#fff;padding:4px 10px;border-radius:999px;font-family:JetBrains Mono,monospace;font-size:10px;font-weight:700;border:2px solid #fff;box-shadow:0 3px 10px rgba(15,23,42,0.28);white-space:nowrap;"><span style="width:7px;height:7px;border-radius:999px;background:#A78BFA;display:inline-block;"></span>HQ WAREHOUSE</div>`,
      iconSize: [120, 26],
      iconAnchor: [60, 13],
    });
    L.marker([SUNGAI_TIRAM_WAREHOUSE.lat, SUNGAI_TIRAM_WAREHOUSE.lon], { icon: whIcon })
      .bindPopup(
        `<div style="font-family:Plus Jakarta Sans,sans-serif;font-size:12px;">
          <b>${SUNGAI_TIRAM_WAREHOUSE.name}</b><br/>
          Central spare parts, incoming orders &amp; PPE storage<br/>
          ${SUNGAI_TIRAM_WAREHOUSE.lat.toFixed(5)}, ${SUNGAI_TIRAM_WAREHOUSE.lon.toFixed(5)}
        </div>`
      )
      .addTo(group);

    // River Sensor Nodes
    nodeList.forEach((node) => {
      const isActive = node.id === activeDeviceId || node.id === 'NODE-01';
      const lat = isActive ? liveBox.lat : Number(node.lat || liveBox.lat);
      const lon = isActive ? liveBox.lon : Number(node.lng ?? node.lon ?? liveBox.lon);
      const isBox = node.id === 'NODE-01';
      const label = isBox ? 'NODE-01 BOX' : node.id;

      const icon = L.divIcon({
        className: 'sr-custom-pin',
        html: `<div style="display:inline-flex;align-items:center;gap:6px;background:${
          isBox || isActive ? '#0D9488' : '#1E293B'
        };color:#fff;padding:4px 10px;border-radius:999px;font-family:JetBrains Mono,monospace;font-size:11px;font-weight:700;border:2px solid #fff;box-shadow:0 3px 10px rgba(0,0,0,0.3);white-space:nowrap;"><span style="width:7px;height:7px;border-radius:999px;background:#5EEAD4;display:inline-block;"></span>${label}</div>`,
        iconSize: [isBox ? 112 : 84, 26],
        iconAnchor: [isBox ? 56 : 42, 13],
      });

      const s = node.sensors;
      L.marker([lat, lon], { icon })
        .bindPopup(
          `<div style="font-family:Plus Jakarta Sans,sans-serif;font-size:12px;">
            <b>${node.id} · ${cleanText(node.name)}</b><br/>
            Temp: <b>${s?.temperature ?? '—'}°C</b> · Humidity: <b>${s?.humidity ?? '—'}%</b><br/>
            Gas: <b>${s?.gas_level ?? '—'} ppm</b> · Dust: <b>${s?.dust_density ?? '—'} mg/m³</b><br/>
            ${lat.toFixed(5)}, ${lon.toFixed(5)}
          </div>`
        )
        .addTo(group);
    });

    // Workers + Dashed Distance Line to Sensor Box when away
    workerList.forEach((w) => {
      const lat = Number(w.gps_lat || 0);
      const lon = Number(w.gps_lon || 0);
      if (!lat || !lon) return;
      const acct = accountability[w.id];
      const distM =
        acct?.last_distance_m ??
        Math.round(
          calcDistanceMeters(lat, lon, liveBox.lat, liveBox.lon)
        );
      const atBox = distM <= boxRadiusM;
      const visited = acct?.visited_box_today ?? false;
      const pinColor = atBox ? '#059669' : visited ? '#0284C7' : '#D97706';

      const icon = L.divIcon({
        className: 'sr-custom-pin',
        html: `<div style="display:inline-flex;align-items:center;gap:5px;background:${pinColor};color:#fff;padding:4px 9px;border-radius:999px;font-family:JetBrains Mono,monospace;font-size:10px;font-weight:700;border:2px solid #fff;box-shadow:0 3px 10px rgba(0,0,0,0.3);white-space:nowrap;"><span style="width:6px;height:6px;border-radius:999px;background:#fff;display:inline-block;"></span>${w.id} · ${distM}m</div>`,
        iconSize: [118, 24],
        iconAnchor: [59, 12],
      });

      if (!atBox) {
        L.polyline(
          [
            [lat, lon],
            [liveBox.lat, liveBox.lon],
          ],
          {
            color: visited ? '#0284C7' : '#D97706',
            weight: 2,
            dashArray: '6,6',
            opacity: 0.85,
          }
        )
          .bindTooltip(`${w.id}: ${distM}m from NODE-01 Box`)
          .addTo(group);
      }

      L.marker([lat, lon], { icon })
        .bindPopup(
          `<div style="font-family:Plus Jakarta Sans,sans-serif;font-size:12px;">
            <b>${w.id} · ${cleanText(w.name)}</b><br/>
            Distance to Box: <b>${distM}m</b><br/>
            ${lat.toFixed(6)}, ${lon.toFixed(6)}
          </div>`
        )
        .addTo(group);
    });
  }, [nodeList, workerList, activeDeviceId, accountability, boxRadiusM, liveBox.lat, liveBox.lon, relocateMode, isAdmin, draftLoc]);

  useEffect(() => {
    if (focusTarget && mapRef.current) {
      mapRef.current.setView([focusTarget.lat, focusTarget.lon], 17, {
        animate: true,
      });
    }
  }, [focusTarget]);

  const jumpTo = (lat: number, lon: number, zoom = 16) => {
    mapRef.current?.setView([lat, lon], zoom, { animate: true });
  };

  const fitRiver = () => {
    if (!mapRef.current) return;
    mapRef.current.fitBounds(SUNGAI_TIRAM_RIVER_POLYLINE, { padding: [30, 30] });
  };

  const handleReviewReason = async (reasonId: string, decision: 'APPROVED' | 'REJECTED') => {
    setBusyId(reasonId);
    try {
      await api.postRbac({
        action: 'review_location_reason',
        reason_id: reasonId,
        decision,
        reviewed_by: 'HQ-ADMIN-01',
      });
      showToast?.(`Explanation ${decision.toLowerCase()}.`);
      onRefresh?.();
    } catch (err) {
      showToast?.(err instanceof Error ? err.message : 'Review failed');
    } finally {
      setBusyId('');
    }
  };

  const handleSaveRelocation = async (targetLat: number, targetLon: number, label?: string) => {
    setRelocateBusy(true);
    try {
      const explicitLabel = (label ?? draftName).trim();
      const finalName = explicitLabel || (await reverseGeocodeBoxName(targetLat, targetLon));
      const res = await api.postRbac<{ ok: boolean; error?: string }>({
        action: 'relocate_box',
        device_id: activeDeviceId || 'NODE-01',
        lat: Number(targetLat.toFixed(6)),
        lon: Number(targetLon.toFixed(6)),
        name: finalName,
      });
      if (!res.ok) throw new Error(res.error || 'Relocation failed');
      setRelocateMode(false);
      setDraftLoc(null);
      setDraftName('');
      jumpTo(targetLat, targetLon, 16);
      showToast?.(
        `Box relocated to ${finalName} (${targetLat.toFixed(5)}, ${targetLon.toFixed(5)}).`
      );
      onRefresh?.();
    } catch (err) {
      showToast?.(err instanceof Error ? err.message : 'Failed to relocate box');
    } finally {
      setRelocateBusy(false);
    }
  };

  const handleUseMyGpsRelocate = () => {
    if (!('geolocation' in navigator)) {
      showToast?.('GPS not supported on this device.');
      return;
    }
    setRelocateBusy(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const gLat = Number(pos.coords.latitude.toFixed(6));
        const gLon = Number(pos.coords.longitude.toFixed(6));
        setDraftLoc({ lat: gLat, lon: gLon });
        jumpTo(gLat, gLon, 17);
        setRelocateBusy(false);
        showToast?.('GPS point dropped — tap Confirm Relocation to apply.');
      },
      () => {
        setRelocateBusy(false);
        showToast?.('Could not read GPS. Tap directly on the map instead.');
      },
      { enableHighAccuracy: true, timeout: 8000 }
    );
  };

  return (
    <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 sm:p-5 shadow-xs space-y-4">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 flex-wrap">
          <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <MapPin className="w-4 h-4 text-teal-600" />
            River Map · {cleanText(liveBox.name)}
          </h2>
          <span className="mono text-[11px] font-semibold px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
            Box Zone: {boxRadiusM}m
          </span>
          <span className="mono text-[11px] text-teal-700 dark:text-teal-400">
            {liveBox.lat.toFixed(5)}, {liveBox.lon.toFixed(5)}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {isAdmin && (
            <button
              type="button"
              data-testid="gis-relocate-box-btn"
              onClick={() => {
                if (relocateMode) {
                  setRelocateMode(false);
                  setDraftLoc(null);
                } else {
                  setRelocateMode(true);
                  setDraftLoc({ lat: liveBox.lat, lon: liveBox.lon });
                  setDraftName('');
                }
              }}
              className={`min-h-[34px] px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 cursor-pointer transition whitespace-nowrap ${
                relocateMode
                  ? 'bg-amber-600 text-white shadow-xs'
                  : 'bg-teal-600 hover:bg-teal-700 text-white'
              }`}
            >
              <Navigation className="w-3.5 h-3.5 shrink-0" />
              {relocateMode ? 'Relocating...' : 'Change Relocation'}
            </button>
          )}
          {/* Street / Satellite Glisse Segmented Control */}
          <div data-testid="gis-tile-toggle">
            <SegmentedControl
              aria-label="Map layer"
              size="sm"
              value={tileMode}
              onValueChange={(v) => setTileMode(v as 'street' | 'satellite')}
              items={[
                { value: 'street', label: 'Street' },
                { value: 'satellite', label: 'Satellite' },
              ]}
            />
          </div>

          <button
            type="button"
            onClick={fitRiver}
            className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold flex items-center gap-1 cursor-pointer"
          >
            <Waves className="w-3.5 h-3.5 text-sky-500" />
            Fit River
          </button>
          <button
            type="button"
            onClick={() =>
              jumpTo(SUNGAI_TIRAM_WAREHOUSE.lat, SUNGAI_TIRAM_WAREHOUSE.lon, 17)
            }
            className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold flex items-center gap-1 cursor-pointer"
          >
            <Warehouse className="w-3.5 h-3.5 text-violet-500" />
            Warehouse
          </button>
          {nodeList.map((n) => (
            <button
              key={n.id}
              type="button"
              onClick={() =>
                jumpTo(
                  n.id === 'NODE-01' || n.id === activeDeviceId ? liveBox.lat : n.lat || liveBox.lat,
                  n.id === 'NODE-01' || n.id === activeDeviceId
                    ? liveBox.lon
                    : (n.lng ?? n.lon ?? liveBox.lon),
                  16
                )
              }
              className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold mono flex items-center gap-1 cursor-pointer"
            >
              <Radio className="w-3 h-3 text-teal-600" />
              {n.id}
            </button>
          ))}
          {workerList.map((w) =>
            w.gps_lat && w.gps_lon ? (
              <button
                key={w.id}
                type="button"
                onClick={() => jumpTo(Number(w.gps_lat), Number(w.gps_lon), 17)}
                className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold mono flex items-center gap-1 cursor-pointer"
              >
                <Crosshair className="w-3 h-3 text-sky-600" />
                {w.id}
              </button>
            ) : null
          )}
        </div>
      </div>

      {relocateMode && isAdmin && (
        <div
          data-testid="gis-relocate-banner"
          className="p-3.5 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-800 space-y-2.5"
        >
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div className="text-xs text-amber-950 dark:text-amber-100">
              <span className="font-bold">Tap anywhere on the map</span> to place the new{' '}
              <span className="mono font-bold">{activeDeviceId}</span> Box pin, or use your current GPS.
              {draftLoc && (
                <div className="mono text-[11px] font-semibold text-amber-800 dark:text-amber-300 mt-1">
                  Selected Pin: {draftLoc.lat.toFixed(6)}, {draftLoc.lon.toFixed(6)}
                </div>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-1.5 shrink-0">
              <button
                type="button"
                data-testid="gis-relocate-gps-btn"
                disabled={relocateBusy}
                onClick={handleUseMyGpsRelocate}
                className="min-h-[34px] px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-amber-300 dark:border-amber-700 text-amber-900 dark:text-amber-200 text-xs font-semibold flex items-center gap-1 cursor-pointer"
              >
                <Crosshair className="w-3.5 h-3.5" />
                Use My GPS
              </button>
              <button
                type="button"
                disabled={relocateBusy}
                onClick={() => {
                  setDraftLoc({ lat: SUNGAI_TIRAM_BOX.lat, lon: SUNGAI_TIRAM_BOX.lon });
                  setDraftName('Sg. Tiram · Riverbank Sensor Box');
                  jumpTo(SUNGAI_TIRAM_BOX.lat, SUNGAI_TIRAM_BOX.lon, 16);
                }}
                className="min-h-[34px] px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold flex items-center gap-1 cursor-pointer"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                Default
              </button>
            </div>
          </div>

          <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
            <input
              type="text"
              value={draftName}
              onChange={(e) => setDraftName(e.target.value)}
              placeholder="Location name (auto-detected from GPS/Map if blank)"
              className="flex-1 min-h-[36px] px-3 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-amber-200 dark:border-amber-800 text-xs text-slate-900 dark:text-white"
            />
            <div className="flex items-center gap-2 shrink-0">
              <button
                type="button"
                data-testid="gis-relocate-confirm-btn"
                disabled={relocateBusy || !draftLoc}
                onClick={() => draftLoc && handleSaveRelocation(draftLoc.lat, draftLoc.lon)}
                className="min-h-[36px] flex-1 sm:flex-none px-3.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white text-xs font-semibold flex items-center justify-center gap-1.5 cursor-pointer"
              >
                <CheckCircle2 className="w-3.5 h-3.5" />
                {relocateBusy ? 'Saving...' : 'Confirm Relocation'}
              </button>
              <button
                type="button"
                disabled={relocateBusy}
                onClick={() => {
                  setRelocateMode(false);
                  setDraftLoc(null);
                }}
                className="min-h-[36px] px-3 py-1.5 rounded-lg bg-slate-200/80 dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold flex items-center gap-1 cursor-pointer"
              >
                <X className="w-3.5 h-3.5" />
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      <div
        ref={containerRef}
        className={`w-full h-[500px] rounded-xl overflow-hidden border bg-slate-100 dark:bg-slate-950 ${
          relocateMode ? 'border-amber-500 ring-2 ring-amber-400/40 cursor-crosshair' : 'border-slate-200 dark:border-slate-800'
        }`}
      />

      {/* Operator Proximity Cards */}
      <div data-testid="gis-worker-status" className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
        {workerList.map((w) => {
          const acct = accountability[w.id];
          const wLat = Number(w.gps_lat || 0);
          const wLon = Number(w.gps_lon || 0);
          const distM =
            acct?.last_distance_m ??
            (wLat && wLon
              ? Math.round(
                  calcDistanceMeters(wLat, wLon, liveBox.lat, liveBox.lon)
                )
              : null);
          const atBox = distM !== null && distM <= boxRadiusM;
          const visited = acct?.visited_box_today ?? false;
          const latestReason = locationReasons.find((r) => r.user_id === w.id);
          const leftBar = atBox
            ? 'border-l-emerald-500'
            : visited
              ? 'border-l-sky-500'
              : 'border-l-amber-400';

          return (
            <div
              key={w.id}
              className={`p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 border-l-4 ${leftBar} bg-slate-50/70 dark:bg-slate-800/40 space-y-2`}
            >
              <div className="flex items-center justify-between gap-2 flex-wrap">
                <button
                  type="button"
                  onClick={() => wLat && wLon && jumpTo(wLat, wLon, 17)}
                  className="text-left flex items-center gap-2 cursor-pointer"
                >
                  <span className="mono text-xs font-bold text-slate-900 dark:text-white">
                    {w.id}
                  </span>
                  <span className="text-xs text-slate-600 dark:text-slate-300">
                    {cleanText(w.name)}
                  </span>
                </button>
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="mono text-xs font-semibold text-slate-700 dark:text-slate-200">
                    {distM !== null ? `${distM}m from Box` : 'No GPS'}
                  </span>
                  {atBox ? (
                    <span className="text-[11px] font-semibold px-2 py-0.5 rounded-md bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 inline-flex items-center gap-1">
                      <CheckCircle2 className="w-3 h-3" /> In Box Zone
                    </span>
                  ) : visited ? (
                    <span className="text-[11px] font-semibold px-2 py-0.5 rounded-md bg-sky-50 text-sky-700 dark:bg-sky-950 dark:text-sky-300">
                      Visited ({acct?.last_at_box_time})
                    </span>
                  ) : (
                    <span className="text-[11px] font-semibold px-2 py-0.5 rounded-md bg-amber-50 text-amber-800 dark:bg-amber-950 dark:text-amber-300">
                      Outside 100m Zone
                    </span>
                  )}
                </div>
              </div>
              {latestReason && (
                <div className="p-2.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 flex items-center justify-between gap-2 flex-wrap">
                  <div className="text-xs text-slate-800 dark:text-slate-200 min-w-0">
                    <span className="font-semibold">Note ({latestReason.hq_status}):</span>{' '}
                    {latestReason.reason}{' '}
                    <span className="mono text-[11px] text-slate-500">({latestReason.time})</span>
                  </div>
                  {latestReason.hq_status === 'PENDING' && (
                    <div className="flex items-center gap-1.5 shrink-0">
                      <button
                        type="button"
                        disabled={busyId === latestReason.id}
                        onClick={() => handleReviewReason(latestReason.id, 'APPROVED')}
                        className="px-2.5 py-1 rounded-md bg-emerald-600 text-white text-xs font-semibold cursor-pointer"
                      >
                        Approve
                      </button>
                      <button
                        type="button"
                        disabled={busyId === latestReason.id}
                        onClick={() => handleReviewReason(latestReason.id, 'REJECTED')}
                        className="px-2.5 py-1 rounded-md bg-rose-600 text-white text-xs font-semibold cursor-pointer"
                      >
                        Reject
                      </button>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
