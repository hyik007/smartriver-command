import React, { useMemo, useState } from 'react';
import {
  Cpu,
  Flame,
  Package,
  RefreshCw,
  Shield,
  Truck,
  Warehouse,
  Wrench,
} from 'lucide-react';
import { Button, Checkbox, Glass, Progress, SegmentedControl } from 'glisse';
import { cleanText, resolveItemImg } from '../lib/api';
import type { InventoryItem, WorkerToolbox } from '../types';

export type ToolboxZoneId = 'tools' | 'sensors' | 'electronics' | 'ppe';

interface VisualToolboxProps {
  workerId: string;
  workerName?: string;
  toolbox?: WorkerToolbox;
  inventory: InventoryItem[];
  busy?: boolean;
  readOnlyTools?: boolean;
  onToggleTool?: (toolId: string, checked: boolean) => void;
  onRefillPart: (partId: string) => void;
  onUseItem?: (item: InventoryItem) => void;
  onRequestRestock?: (item: InventoryItem) => void;
  onPreviewItem?: (item: InventoryItem) => void;
}

function classifyZone(item: InventoryItem): Exclude<ToolboxZoneId, 'tools'> {
  const id = item.part_id.toUpperCase();
  const cat = `${item.category} ${item.van_slot || ''}`.toUpperCase();
  if (id.startsWith('PPE') || cat.includes('PPE') || cat.includes('SAFETY') || cat.includes('PROTECT')) {
    return 'ppe';
  }
  if (id.includes('MQ2') || id.includes('MQ135') || id.includes('DHT11') || id.includes('SHARP') || cat.includes('SENSOR TRAY')) {
    return 'sensors';
  }
  return 'electronics';
}

export const VisualToolbox: React.FC<VisualToolboxProps> = ({
  workerId,
  workerName,
  toolbox,
  inventory,
  busy = false,
  readOnlyTools = false,
  onToggleTool,
  onRefillPart,
  onUseItem,
  onRequestRestock,
  onPreviewItem,
}) => {
  const [activeZone, setActiveZone] = useState<ToolboxZoneId>('sensors');
  const [brokenImgs, setBrokenImgs] = useState<Record<string, boolean>>({});

  const tbItems = toolbox?.items || {};
  const tbTools = toolbox?.hand_tools || [];

  const grouped = useMemo(() => {
    const map: Record<Exclude<ToolboxZoneId, 'tools'>, InventoryItem[]> = {
      sensors: [],
      electronics: [],
      ppe: [],
    };
    inventory.forEach((it) => {
      map[classifyZone(it)].push(it);
    });
    return map;
  }, [inventory]);

  const zoneStats = (z: ToolboxZoneId) => {
    if (z === 'tools') {
      const done = tbTools.filter((t) => t.checked).length;
      return { cur: done, par: tbTools.length, low: done < tbTools.length };
    }
    const list = grouped[z];
    let cur = 0;
    let par = 0;
    let low = false;
    list.forEach((it) => {
      const q = Number(tbItems[it.part_id]?.qty ?? 0);
      const p = Number(tbItems[it.part_id]?.par ?? it.van_par_qty ?? 0);
      cur += q;
      par += p;
      if (q < p) low = true;
    });
    return { cur, par, low };
  };

  const totalSpares = Object.values(tbItems).reduce((s, r) => s + Number(r?.qty ?? 0), 0);
  const totalPar = Object.values(tbItems).reduce((s, r) => s + Number(r?.par ?? 0), 0);
  const checkedTools = tbTools.filter((t) => t.checked).length;
  const readinessPct =
    totalPar + tbTools.length > 0
      ? Math.round(((totalSpares + checkedTools) / (totalPar + tbTools.length)) * 100)
      : 100;

  const anyRefillable = inventory.some((it) => {
    const cur = Number(tbItems[it.part_id]?.qty ?? 0);
    const par = Number(tbItems[it.part_id]?.par ?? it.van_par_qty ?? 0);
    const wh = Number(it.warehouse_qty ?? it.qty ?? 0);
    return cur < par && wh > 0;
  });

  const hotspots: Array<{
    id: ToolboxZoneId;
    label: string;
    shortLabel: string;
    left: string;
    top: string;
    icon: React.ComponentType<{ className?: string }>;
  }> = [
    { id: 'tools', label: 'Tools', shortLabel: 'Tools', left: '57%', top: '24%', icon: Wrench },
    { id: 'sensors', label: 'Sensors', shortLabel: 'Sensors', left: '31%', top: '53%', icon: Flame },
    { id: 'electronics', label: 'Tech', shortLabel: 'Electronics', left: '67%', top: '58%', icon: Cpu },
    { id: 'ppe', label: 'PPE', shortLabel: 'PPE', left: '48%', top: '79%', icon: Shield },
  ];

  const activeItems = activeZone === 'tools' ? [] : grouped[activeZone];

  const segmentItems = hotspots.map((spot) => {
    const st = zoneStats(spot.id);
    return {
      value: spot.id,
      label: (
        <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-xs font-semibold">
          <span>{spot.label}</span>
          <span
            className={`mono text-[10px] font-bold ${
              st.low ? 'text-amber-600' : 'text-emerald-600'
            }`}
          >
            {st.cur}/{st.par}
          </span>
        </span>
      ),
    };
  });

  return (
    <div
      data-testid="visual-toolbox-stage"
      className="rounded-3xl bg-white/85 backdrop-blur-md border border-white/80 shadow-[0_8px_32px_rgba(15,23,42,0.06)] overflow-hidden"
    >
      {/* Top Header + Readiness Progress */}
      <div className="px-4 sm:px-5 py-4 border-b border-slate-200/70 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <span className="text-sm font-bold text-slate-900">
              {workerId} Field Toolbox
            </span>
            {workerName && (
              <span className="text-xs text-slate-500 hidden sm:inline truncate">· {workerName}</span>
            )}
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <span className="mono text-[11px] font-semibold px-2.5 py-1 rounded-full bg-slate-100/90 text-slate-800">
              Spares {totalSpares}/{totalPar}
            </span>
            <span className="mono text-[11px] font-semibold px-2.5 py-1 rounded-full bg-slate-100/90 text-slate-800">
              Tools {checkedTools}/{tbTools.length}
            </span>
            <Button
              variant={anyRefillable ? 'filled' : 'glass'}
              size="sm"
              loading={busy}
              disabled={!anyRefillable}
              icon={<RefreshCw className="w-3.5 h-3.5" />}
              onClick={() => onRefillPart('ALL')}
            >
              {anyRefillable ? 'Refill All' : 'Full'}
            </Button>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex-1">
            <Progress value={readinessPct} max={100} aria-label="Toolbox readiness" />
          </div>
          <span className="mono text-[11px] font-bold text-slate-700 shrink-0">
            {readinessPct}% ready
          </span>
        </div>
      </div>

      {/* Interactive Liquid Glass Toolbox Stage (Backdrop Marked for True Optical Refraction) */}
      <div className="relative w-full aspect-video max-h-[340px] bg-gradient-to-b from-slate-50/90 via-white to-sky-50/40 overflow-hidden select-none border-b border-slate-200/60">
        <img
          data-glisse-backdrop=""
          src="/toolbox-visual.jpg"
          alt="Field Technician Toolbox"
          className="w-full h-full object-contain mx-auto"
        />

        {hotspots.map((spot) => {
          const st = zoneStats(spot.id);
          const isSelected = activeZone === spot.id;
          const Icon = spot.icon;
          return (
            <div
              key={spot.id}
              style={{ left: spot.left, top: spot.top }}
              className={`absolute -translate-x-1/2 -translate-y-1/2 ${
                isSelected ? 'z-20' : 'z-10'
              }`}
            >
              {/* Unified Optical Liquid Glass Pill directly over toolbox */}
              <Glass
                variant="regular"
                interactive
                role="button"
                tabIndex={0}
                data-testid={`toolbox-hotspot-${spot.id}`}
                aria-label={`${spot.shortLabel} ${st.cur}/${st.par}`}
                tint={isSelected ? '#0d9488' : undefined}
                onClick={() => setActiveZone(spot.id)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    setActiveZone(spot.id);
                  }
                }}
                style={{ borderRadius: 999 }}
                className={`inline-flex items-center gap-1 sm:gap-1.5 px-2 py-1 sm:px-3 sm:py-1.5 cursor-pointer transition-transform ${
                  isSelected
                    ? 'scale-105 shadow-md'
                    : 'hover:scale-105 shadow-xs'
                }`}
              >
                <span
                  className={`w-1.5 h-1.5 rounded-full shrink-0 sm:hidden ${
                    isSelected
                      ? 'bg-white'
                      : st.low
                        ? 'bg-amber-500'
                        : 'bg-emerald-500'
                  }`}
                />
                <Icon
                  className={`hidden sm:block w-3.5 h-3.5 shrink-0 ${
                    isSelected
                      ? 'text-white'
                      : st.low
                        ? 'text-amber-600'
                        : 'text-teal-600'
                  }`}
                />
                <span
                  className={`text-[10px] sm:text-[11px] font-bold whitespace-nowrap ${
                    isSelected ? 'text-white' : 'text-slate-900'
                  }`}
                >
                  {spot.shortLabel}
                </span>
                <span
                  className={`mono text-[9px] sm:text-[10px] font-bold px-1.5 py-0.5 rounded-full whitespace-nowrap ${
                    isSelected
                      ? 'bg-white/20 text-white'
                      : st.low
                        ? 'bg-amber-500/15 text-amber-800'
                        : 'bg-emerald-500/15 text-emerald-800'
                  }`}
                >
                  {st.cur}/{st.par}
                </span>
              </Glass>
            </div>
          );
        })}
      </div>

      {/* Native Glisse Liquid Glass SegmentedControl — ZERO scrollbar, ZERO text clipping */}
      <div className="px-3 sm:px-5 py-3 bg-slate-50/70 border-b border-slate-200/60 flex justify-center">
        <SegmentedControl
          aria-label="Toolbox compartment"
          size="md"
          value={activeZone}
          onValueChange={(v) => setActiveZone(v as ToolboxZoneId)}
          items={segmentItems}
          className="sr-seg-4"
        />
      </div>

      {/* Selected Compartment Contents */}
      <div className="p-4 sm:p-5">
        {activeZone === 'tools' ? (
          <div className="space-y-2">
            {tbTools.map((tool) => (
              <label
                key={tool.id}
                className={`w-full px-3.5 py-3 rounded-2xl border flex items-center justify-between gap-3 transition ${
                  tool.checked
                    ? 'bg-emerald-50/60 border-emerald-200/90 text-slate-900'
                    : 'bg-white/90 border-slate-200/80 text-slate-800 hover:bg-slate-50'
                } ${readOnlyTools ? 'cursor-default' : 'cursor-pointer'}`}
              >
                <div className="flex items-center gap-3 min-w-0">
                  <Checkbox
                    checked={Boolean(tool.checked)}
                    disabled={readOnlyTools || !onToggleTool}
                    onCheckedChange={(checked) => onToggleTool?.(tool.id, checked)}
                  />
                  <span className="text-xs sm:text-sm font-semibold">{tool.name}</span>
                </div>
                <span
                  className={`text-[11px] font-semibold px-2.5 py-0.5 rounded-full shrink-0 ${
                    tool.checked
                      ? 'bg-emerald-100/90 text-emerald-800'
                      : 'bg-slate-100 text-slate-500'
                  }`}
                >
                  {tool.checked ? 'Packed' : 'Pending'}
                </span>
              </label>
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            {activeItems.map((item) => {
              const imgSrc = resolveItemImg(item.item_img);
              const showImg = Boolean(imgSrc) && !brokenImgs[item.part_id];
              const whQty = Number(item.warehouse_qty ?? item.qty ?? 0);
              const myTbQty = Number(tbItems[item.part_id]?.qty ?? 0);
              const parQty = Number(tbItems[item.part_id]?.par ?? item.van_par_qty ?? 0);
              const shortfall = Math.max(0, parQty - myTbQty);
              const canRefill = shortfall > 0 && whQty > 0;
              const wear = (item.failure_rate || 'STANDARD').toUpperCase();
              const totalAvail = myTbQty + whQty;

              return (
                <div
                  key={item.part_id}
                  className="rounded-2xl border border-slate-200/85 bg-white/95 shadow-[0_2px_12px_rgba(15,23,42,0.04)] overflow-hidden flex flex-col justify-between"
                >
                  <div className="px-3.5 py-2 bg-slate-50/80 border-b border-slate-100 flex items-center justify-between gap-2 flex-wrap text-[11px]">
                    <span
                      className={`font-semibold px-2 py-0.5 rounded-full ${
                        myTbQty > 0
                          ? 'bg-sky-50 text-sky-700 border border-sky-200'
                          : 'bg-amber-50 text-amber-800 border border-amber-200'
                      }`}
                    >
                      {myTbQty > 0 ? `Toolbox ${myTbQty}/${parQty}` : `0/${parQty} · At WH`}
                    </span>
                    <div className="flex items-center gap-2">
                      <span
                        className={`mono font-semibold inline-flex items-center gap-1 ${
                          whQty > 0 ? 'text-emerald-700' : 'text-rose-600'
                        }`}
                      >
                        <Warehouse className="w-3 h-3" />
                        WH {whQty}
                      </span>
                      {wear === 'HIGH' && (
                        <span className="px-1.5 py-0.5 rounded-full bg-rose-50 text-rose-700 font-semibold border border-rose-200">
                          High Wear
                        </span>
                      )}
                    </div>
                  </div>

                  <div className="p-3.5 flex items-start gap-3">
                    {showImg ? (
                      <button
                        type="button"
                        onClick={() => onPreviewItem?.(item)}
                        className="w-14 h-14 rounded-xl border border-slate-200 bg-white overflow-hidden shrink-0 cursor-pointer"
                      >
                        <img
                          src={imgSrc}
                          alt={item.name}
                          onError={() =>
                            setBrokenImgs((m) => ({ ...m, [item.part_id]: true }))
                          }
                          className="w-full h-full object-cover"
                        />
                      </button>
                    ) : (
                      <div className="w-14 h-14 rounded-xl bg-slate-100 text-slate-500 flex items-center justify-center shrink-0">
                        <Package className="w-5 h-5" />
                      </div>
                    )}
                    <div className="min-w-0 flex-1">
                      <div className="text-xs font-bold text-slate-900 leading-snug">
                        {cleanText(item.name)}
                      </div>
                      <div className="mono text-[11px] text-slate-500 mt-0.5">
                        {item.part_id} · {item.van_slot || item.location}
                      </div>
                      {item.wear_note && (
                        <div className="text-[11px] text-slate-600 mt-1 leading-snug">
                          {item.wear_note}
                        </div>
                      )}
                      {(item.restock_eta || (item.restock_order_qty ?? 0) > 0) && (
                        <div className="inline-flex items-center gap-1 text-[11px] font-medium text-violet-700 mt-1">
                          <Truck className="w-3 h-3" />
                          +{item.restock_order_qty ?? 0} · ETA {item.restock_eta || 'TBA'}
                        </div>
                      )}
                    </div>
                  </div>

                  <div className="px-3.5 py-2.5 bg-slate-50/60 border-t border-slate-100 flex items-center gap-2">
                    {canRefill && (
                      <Button
                        size="sm"
                        disabled={busy}
                        onClick={() => onRefillPart(item.part_id)}
                        className="flex-1"
                      >
                        Refill +{Math.min(shortfall, whQty)}
                      </Button>
                    )}
                    {onUseItem &&
                      (totalAvail > 0 ? (
                        <Button
                          variant="filled"
                          size="sm"
                          onClick={() => onUseItem(item)}
                          className="flex-1"
                        >
                          Use Part
                        </Button>
                      ) : onRequestRestock ? (
                        <Button
                          variant="filled"
                          destructive
                          size="sm"
                          onClick={() => onRequestRestock(item)}
                          className="flex-1"
                        >
                          Request Order
                        </Button>
                      ) : null)}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
