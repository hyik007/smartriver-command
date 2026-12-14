import React, { useMemo, useState } from 'react';
import {
  AlertTriangle,
  Download,
  Edit3,
  Minus,
  Package,
  Plus,
  Trash2,
  Truck,
  Upload,
  Warehouse,
  Wrench,
} from 'lucide-react';
import { SearchField, SegmentedControl } from 'glisse';
import {
  api,
  cleanText,
  compressImageToBase64,
  exportInventoryCsv,
  resolveItemImg,
} from '../lib/api';
import { VisualToolbox } from './VisualToolbox';
import { RefillToolboxModal, type RefillRequestTarget } from './Modals';
import type {
  InventoryItem,
  NormalizedGalleryEntry,
  RbacUser,
  StockLog,
  WorkerToolbox,
} from '../types';

interface InventoryTabProps {
  inventory: InventoryItem[];
  stockLogs: StockLog[];
  actorId: string;
  users?: Record<string, RbacUser>;
  workerToolboxes?: Record<string, WorkerToolbox>;
  onWithdrawItem: (item: InventoryItem) => void;
  onEditItem: (item: InventoryItem) => void;
  onInspectProof: (entry: NormalizedGalleryEntry) => void;
  onRefresh: () => void;
  showToast: (msg: string) => void;
}

export const InventoryTab: React.FC<InventoryTabProps> = ({
  inventory,
  stockLogs,
  actorId,
  users = {},
  workerToolboxes = {},
  onWithdrawItem,
  onEditItem,
  onInspectProof,
  onRefresh,
  showToast,
}) => {
  const [invSection, setInvSection] = useState<'toolbox' | 'warehouse'>('toolbox');
  const [filterCat, setFilterCat] = useState<'ALL' | 'PPE' | 'SENSOR' | 'LOW'>('ALL');
  const [search, setSearch] = useState('');
  const [refillTarget, setRefillTarget] = useState<RefillRequestTarget | null>(null);
  const toolboxWorkerIds = Object.keys(workerToolboxes);
  const [selectedTbWorker, setSelectedTbWorker] = useState<string>(
    toolboxWorkerIds[0] || 'WORKER-01'
  );
  const activeTbWorker = workerToolboxes[selectedTbWorker]
    ? selectedTbWorker
    : toolboxWorkerIds[0] || '';

  // New part form state
  const [newId, setNewId] = useState('');
  const [newCat, setNewCat] = useState('Protective Gear');
  const [newName, setNewName] = useState('');
  const [newQty, setNewQty] = useState(10);
  const [newLoc, setNewLoc] = useState('Warehouse Rack A1');
  const [newImgB64, setNewImgB64] = useState('');
  const [busy, setBusy] = useState(false);

  const filtered = useMemo(() => {
    return inventory.filter((item) => {
      const tag = `${item.category} ${item.part_id}`.toUpperCase();
      if (filterCat === 'PPE' && !tag.includes('PPE') && !tag.includes('PROTECT')) return false;
      if (filterCat === 'SENSOR' && !tag.includes('SENSOR') && !tag.includes('PART')) return false;
      if (filterCat === 'LOW' && item.qty > (item.min_qty ?? 2)) return false;
      if (search.trim()) {
        const hay = `${item.part_id} ${item.name} ${item.location} ${item.van_slot || ''} ${item.category}`.toLowerCase();
        if (!hay.includes(search.toLowerCase())) return false;
      }
      return true;
    });
  }, [inventory, filterCat, search]);

  const lowCount = inventory.filter((i) => i.qty <= (i.min_qty ?? 2)).length;
  const totalUnits = inventory.reduce((sum, i) => sum + (i.qty || 0), 0);
  const warehouseUnits = inventory.reduce(
    (sum, i) => sum + Number(i.warehouse_qty ?? i.qty ?? 0),
    0
  );
  const toolboxUnits = inventory.reduce((sum, i) => sum + Number(i.van_qty ?? 0), 0);

  const handleRefillWorkerToolbox = (workerId: string, partId = 'ALL') => {
    setRefillTarget({
      workerId,
      workerName: users[workerId]?.name ? cleanText(users[workerId].name) : undefined,
      partId,
    });
  };

  const handleQuickRestock = async (partId: string, delta: number) => {
    try {
      await api.postRbac({
        action: 'adjust_stock',
        part_id: partId,
        delta,
        worker_id: actorId,
        reason: 'HQ Warehouse Restock',
      });
      showToast(`Added +${delta} to ${partId} in Warehouse`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Restock failed');
    }
  };

  const handleDeletePart = async (partId: string) => {
    try {
      await api.postRbac({
        action: 'delete_stock_item_v20',
        worker_id: actorId,
        part_id: partId,
      });
      showToast(`Deleted ${partId}`);
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed');
    }
  };

  const handleCreatePart = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newId.trim() || !newName.trim()) {
      showToast('Part code and name are required.');
      return;
    }
    setBusy(true);
    try {
      await api.postRbac({
        action: 'add_stock_item_v20',
        worker_id: actorId,
        part_id: newId.trim().toUpperCase(),
        name: newName.trim(),
        category: newCat,
        qty: newQty,
        warehouse_qty: newQty,
        min_qty: 3,
        unit: 'units',
        location: newLoc,
        item_img_b64: newImgB64,
      });
      showToast(`Added ${newId.toUpperCase()} to Warehouse`);
      setNewId('');
      setNewName('');
      setNewImgB64('');
      onRefresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Create failed');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      {/* Summary Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3.5">
        <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 shadow-xs">
          <div className="text-xs font-medium text-slate-500 dark:text-slate-400">Part Types</div>
          <div className="mono text-2xl font-bold text-slate-900 dark:text-white mt-1">
            {inventory.length}
          </div>
        </div>
        <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 shadow-xs">
          <div className="text-xs font-medium text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
            <Warehouse className="w-3.5 h-3.5 text-emerald-600" />
            Warehouse Stock
          </div>
          <div className="mono text-2xl font-bold text-emerald-600 dark:text-emerald-400 mt-1">
            {warehouseUnits}
          </div>
        </div>
        <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 shadow-xs">
          <div className="text-xs font-medium text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
            <Wrench className="w-3.5 h-3.5 text-sky-600" />
            In Worker Toolboxes
          </div>
          <div className="mono text-2xl font-bold text-sky-600 dark:text-sky-400 mt-1">
            {toolboxUnits}{' '}
            <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
              / {totalUnits} total
            </span>
          </div>
        </div>
        <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 shadow-xs">
          <div className="text-xs font-medium text-slate-500 dark:text-slate-400">
            Low / Out of Stock
          </div>
          <div className="mono text-2xl font-bold text-rose-600 dark:text-rose-400 mt-1">
            {lowCount}
          </div>
        </div>
      </div>

      {/* Clean 2-Tab Glisse Split: 1) Field Toolboxes  |  2) HQ Inventory */}
      <div className="flex">
        <SegmentedControl
          aria-label="Inventory section"
          size="md"
          value={invSection}
          onValueChange={(v) => setInvSection(v as 'toolbox' | 'warehouse')}
          items={[
            { value: 'toolbox', label: `Field Toolboxes (${toolboxUnits})` },
            { value: 'warehouse', label: `HQ Inventory (${warehouseUnits})` },
          ]}
          className="sr-seg-2"
        />
      </div>

      {/* TAB 1: Interactive Field Worker Visual Toolbox */}
      {invSection === 'toolbox' && toolboxWorkerIds.length > 0 && activeTbWorker && (
        <div data-testid="hq-worker-toolboxes" className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Wrench className="w-4 h-4 text-teal-600 dark:text-teal-400" />
                Field Operator Toolboxes
              </h3>
            </div>
            <div className="flex items-center gap-1.5 flex-wrap">
              {toolboxWorkerIds.map((wid) => {
                const tb = workerToolboxes[wid];
                const itemsRec = tb?.items || {};
                const curSum = Object.values(itemsRec).reduce(
                  (s, r) => s + Number(r?.qty ?? 0),
                  0
                );
                const parSum = Object.values(itemsRec).reduce(
                  (s, r) => s + Number(r?.par ?? 0),
                  0
                );
                const selected = wid === activeTbWorker;
                return (
                  <button
                    key={wid}
                    type="button"
                    onClick={() => setSelectedTbWorker(wid)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-2 cursor-pointer transition border ${
                      selected
                        ? 'bg-slate-900 text-white border-slate-900 dark:bg-white dark:text-slate-900 dark:border-white'
                        : 'bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-200 border-slate-200 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800'
                    }`}
                  >
                    <span className="mono">{wid}</span>
                    <span
                      className={`mono text-[10px] px-1.5 py-0.5 rounded-full ${
                        selected
                          ? 'bg-white/20 text-white dark:bg-slate-900/15 dark:text-slate-900'
                          : curSum < parSum
                            ? 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                            : 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                      }`}
                    >
                      {curSum}/{parSum}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>

          <VisualToolbox
            workerId={activeTbWorker}
            workerName={
              users[activeTbWorker]?.name ? cleanText(users[activeTbWorker].name) : undefined
            }
            toolbox={workerToolboxes[activeTbWorker]}
            inventory={inventory}
            busy={false}
            readOnlyTools
            onRefillPart={(partId) => handleRefillWorkerToolbox(activeTbWorker, partId)}
            onUseItem={onWithdrawItem}
            onPreviewItem={(item) => {
              const imgSrc = resolveItemImg(item.item_img);
              if (!imgSrc) return;
              onInspectProof({
                id: item.part_id,
                title: cleanText(item.name),
                imageUrl: imgSrc,
                deviceId: item.part_id,
                locationName: item.location || 'Warehouse',
                dateLabel: item.category,
                timeLabel: `${item.qty} ${item.unit || 'units'}`,
                report: `SKU: ${item.part_id}\nCategory: ${item.category}\nWarehouse Shelf: ${item.location || 'Depot'}\nToolbox Slot: ${item.van_slot || 'Standard'}`,
                raw: { id: item.part_id, category: item.category },
              });
            }}
          />
        </div>
      )}

      {/* TAB 2: HQ Warehouse Inventory & Activity */}
      {invSection === 'warehouse' && (
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* Left 7 Cols: Parts Catalog */}
        <div className="xl:col-span-7 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-xs">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
            <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Package className="w-4 h-4 text-teal-600" />
              Warehouse &amp; Toolbox Parts Catalog
            </h2>
            <button
              type="button"
              onClick={() => exportInventoryCsv(inventory)}
              className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-semibold flex items-center gap-1.5 cursor-pointer self-start"
            >
              <Download className="w-3.5 h-3.5" />
              Export CSV
            </button>
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
            <div className="flex items-center gap-1.5 flex-wrap">
              {(['ALL', 'PPE', 'SENSOR', 'LOW'] as const).map((cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setFilterCat(cat)}
                  className={`px-2.5 py-1 rounded-lg text-xs font-semibold cursor-pointer ${
                    filterCat === cat
                      ? 'bg-slate-900 text-white dark:bg-white dark:text-slate-900'
                      : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300'
                  }`}
                >
                  {cat === 'ALL' ? `All (${inventory.length})` : cat}
                </button>
              ))}
            </div>
            <div className="w-full sm:w-56">
              <SearchField
                aria-label="Search part or slot"
                size="sm"
                value={search}
                onValueChange={setSearch}
                placeholder="Search part or slot..."
                className="w-full"
              />
            </div>
          </div>

          <div className="space-y-3">
            {filtered.map((item) => {
              const isLow = item.qty <= (item.min_qty ?? 2);
              const imgSrc = resolveItemImg(item.item_img);
              const whQty = Number(item.warehouse_qty ?? item.qty ?? 0);
              const vanQty = Number(item.van_qty ?? 0);
              const wear = (item.failure_rate || 'STANDARD').toUpperCase();

              return (
                <div
                  key={item.part_id}
                  className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30 overflow-hidden"
                >
                  {/* Structured Top Header Bar per Item */}
                  <div className="px-4 py-2 bg-slate-100/80 dark:bg-slate-800/80 border-b border-slate-200/80 dark:border-slate-700/80 flex items-center justify-between gap-2 flex-wrap text-xs">
                    <div className="flex items-center gap-2.5 flex-wrap">
                      <span
                        className={`inline-flex items-center gap-1 font-semibold px-2 py-0.5 rounded-md ${
                          whQty > 0
                            ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/70 dark:text-emerald-300'
                            : 'bg-rose-50 text-rose-700 dark:bg-rose-950/70 dark:text-rose-300'
                        }`}
                      >
                        <Warehouse className="w-3.5 h-3.5" />
                        Warehouse: {whQty}
                      </span>
                      <span className="inline-flex items-center gap-1 font-semibold px-2 py-0.5 rounded-md bg-sky-50 text-sky-700 dark:bg-sky-950/70 dark:text-sky-300">
                        <Wrench className="w-3.5 h-3.5" />
                        Toolboxes: {vanQty} (par {item.van_par_qty ?? 0}/unit)
                      </span>
                      <span className="text-slate-600 dark:text-slate-300 font-medium">
                        {item.van_slot || item.location || 'Depot'}
                      </span>
                    </div>

                    <div className="flex items-center gap-2">
                      {wear === 'HIGH' && (
                        <span className="px-2 py-0.5 rounded-md text-[11px] font-semibold bg-rose-50 text-rose-700 dark:bg-rose-950/70 dark:text-rose-300">
                          High Wear
                        </span>
                      )}
                      {wear === 'MEDIUM' && (
                        <span className="px-2 py-0.5 rounded-md text-[11px] font-semibold bg-amber-50 text-amber-800 dark:bg-amber-950/70 dark:text-amber-300">
                          Med Wear
                        </span>
                      )}
                      {(item.restock_eta || (item.restock_order_qty ?? 0) > 0) && (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-semibold bg-violet-50 text-violet-700 dark:bg-violet-950/70 dark:text-violet-300">
                          <Truck className="w-3 h-3" />
                          +{item.restock_order_qty ?? 0} · ETA {item.restock_eta || 'TBA'}
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Card Body */}
                  <div className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div className="flex items-center gap-3.5 min-w-0">
                      {imgSrc ? (
                        <button
                          type="button"
                          onClick={() =>
                            onInspectProof({
                              id: item.part_id,
                              title: cleanText(item.name),
                              imageUrl: imgSrc,
                              deviceId: item.part_id,
                              locationName: item.location || 'Warehouse',
                              dateLabel: item.category,
                              timeLabel: `${item.qty} ${item.unit || 'units'}`,
                              report: `SKU: ${item.part_id}\nCategory: ${item.category}\nWarehouse Shelf: ${item.location || 'Depot'}\nToolbox Slot: ${item.van_slot || 'Standard'}\nWarehouse Qty: ${whQty} · Toolboxes Qty: ${vanQty}`,
                              raw: { id: item.part_id, category: item.category },
                            })
                          }
                          className="shrink-0 rounded-lg overflow-hidden border border-slate-200 dark:border-slate-700 bg-white cursor-zoom-in"
                          title="Inspect part photo"
                        >
                          <img src={imgSrc} alt={item.name} className="w-16 h-16 object-cover" />
                        </button>
                      ) : (
                        <div className="w-16 h-16 rounded-lg bg-slate-200 dark:bg-slate-700 flex items-center justify-center shrink-0">
                          <Package className="w-5 h-5 text-slate-500 dark:text-slate-300" />
                        </div>
                      )}
                      <div className="min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="mono text-xs font-bold text-teal-700 dark:text-teal-400">
                            {item.part_id}
                          </span>
                          {isLow && (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-semibold bg-rose-50 text-rose-700 dark:bg-rose-950 dark:text-rose-300">
                              <AlertTriangle className="w-3 h-3" />
                              {item.qty === 0 ? 'Out of Stock' : 'Low Stock'}
                            </span>
                          )}
                        </div>
                        <div className="text-sm font-bold text-slate-900 dark:text-white mt-0.5">
                          {cleanText(item.name)}
                        </div>
                        <div className="text-xs text-slate-600 dark:text-slate-300 mt-0.5">
                          {item.location || 'Warehouse'} · Total:{' '}
                          <b className="mono text-slate-900 dark:text-white">
                            {item.qty} {item.unit || 'units'}
                          </b>
                        </div>
                        {item.wear_note && (
                          <div className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                            {item.wear_note}
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="flex items-center gap-1.5 shrink-0 flex-wrap">
                      <button
                        type="button"
                        onClick={() => handleQuickRestock(item.part_id, 1)}
                        className="px-2.5 py-1.5 rounded-lg bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 text-xs font-semibold flex items-center gap-1 cursor-pointer"
                      >
                        <Plus className="w-3 h-3" />1 WH
                      </button>
                      <button
                        type="button"
                        disabled={item.qty <= 0}
                        onClick={() => onWithdrawItem(item)}
                        className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200 disabled:opacity-40 text-xs font-semibold flex items-center gap-1 cursor-pointer"
                      >
                        <Minus className="w-3 h-3" />
                        Use
                      </button>
                      <button
                        type="button"
                        onClick={() => onEditItem(item)}
                        className="p-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 cursor-pointer"
                        title="Edit part"
                      >
                        <Edit3 className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeletePart(item.part_id)}
                        className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/50 cursor-pointer"
                        title="Delete part"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right 5 Cols: Add Part + Movement Log */}
        <div className="xl:col-span-5 space-y-5">
          <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-xs">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white mb-3.5">
              Add New Part
            </h3>
            <form onSubmit={handleCreatePart} className="space-y-3">
              <div className="flex items-center gap-3">
                {newImgB64 && (
                  <img
                    src={newImgB64}
                    alt="Preview"
                    className="w-12 h-12 rounded-lg object-cover border border-slate-200"
                  />
                )}
                <label className="flex-1 flex items-center justify-center gap-2 py-2.5 px-3 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-semibold text-slate-700 dark:text-slate-200 cursor-pointer">
                  <Upload className="w-3.5 h-3.5" />
                  {newImgB64 ? 'Photo Selected' : 'Upload Part Photo'}
                  <input
                    type="file"
                    accept="image/*"
                    className="hidden"
                    onChange={async (e) => {
                      const f = e.target.files?.[0];
                      if (f) setNewImgB64(await compressImageToBase64(f));
                    }}
                  />
                </label>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <input
                  type="text"
                  value={newId}
                  onChange={(e) => setNewId(e.target.value)}
                  placeholder="PART-RELAY"
                  required
                  className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs mono font-semibold"
                />
                <select
                  value={newCat}
                  onChange={(e) => setNewCat(e.target.value)}
                  className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs font-medium"
                >
                  <option value="Protective Gear">Protective Gear</option>
                  <option value="Telemetry Sensor">Telemetry Sensor</option>
                  <option value="Containment Hardware">Containment Hardware</option>
                </select>
              </div>
              <input
                type="text"
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="Part name"
                required
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs"
              />
              <div className="grid grid-cols-2 gap-3">
                <input
                  type="number"
                  min={0}
                  value={newQty}
                  onChange={(e) => setNewQty(Number(e.target.value))}
                  className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs mono font-semibold"
                />
                <input
                  type="text"
                  value={newLoc}
                  onChange={(e) => setNewLoc(e.target.value)}
                  placeholder="Warehouse Rack A1"
                  className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs"
                />
              </div>
              <button
                type="submit"
                disabled={busy}
                className="w-full py-2.5 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold cursor-pointer"
              >
                {busy ? 'Adding...' : 'Add Part'}
              </button>
            </form>
          </div>

          <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-xs">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white mb-3">
              Stock Activity &amp; Photo Log
            </h3>
            <div className="space-y-2.5 max-h-96 overflow-y-auto pr-1">
              {stockLogs.length === 0 ? (
                <div className="text-xs text-slate-500 py-4 text-center">
                  No stock movements recorded yet.
                </div>
              ) : (
                stockLogs.slice(0, 20).map((log, i) => {
                  const imgs =
                    log.proof_imgs && log.proof_imgs.length > 0
                      ? log.proof_imgs
                      : log.proof_img
                        ? [log.proof_img]
                        : [];
                  return (
                    <div
                      key={log.log_id || i}
                      className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50 border border-slate-200/80 dark:border-slate-700/80 flex items-center justify-between gap-3"
                    >
                      <div className="min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="mono text-xs font-bold text-slate-900 dark:text-white">
                            {log.part_id}
                          </span>
                          {typeof log.delta === 'number' && (
                            <span
                              className={`mono text-[10px] font-semibold px-1.5 py-0.5 rounded ${
                                log.delta >= 0
                                  ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                                  : 'bg-amber-50 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                              }`}
                            >
                              {log.delta > 0 ? `+${log.delta}` : log.delta}
                            </span>
                          )}
                          <span className="mono text-[11px] text-slate-500 dark:text-slate-400">
                            {log.worker_id}
                          </span>
                          {log.stock_source && (
                            <span className="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-sky-50 text-sky-700 dark:bg-sky-950 dark:text-sky-300">
                              {log.stock_source}
                            </span>
                          )}
                        </div>
                        <div className="text-xs text-slate-700 dark:text-slate-200 truncate mt-0.5">
                          {log.reason || log.action || cleanText(log.part_name)}
                        </div>
                        <div className="mono text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                          {log.time} · Remaining: {log.remaining}
                        </div>
                      </div>
                      {imgs.length > 0 && (
                        <div className="flex items-center gap-1 shrink-0">
                          {imgs.slice(0, 3).map((fn, pi) => (
                            <img
                              key={fn + pi}
                              src={`/static/evidence/${fn}`}
                              alt={`Proof ${pi + 1}`}
                              onClick={() =>
                                onInspectProof({
                                  id: `${log.log_id || i}-${pi}`,
                                  title: `${log.part_id} (${pi + 1}/${imgs.length})`,
                                  timeLabel: log.time,
                                  dateLabel: 'Stock Log',
                                  imageUrl: `/static/evidence/${fn}`,
                                  report: `Operator: ${log.worker_id}\nPart: ${log.part_name}\nSource: ${log.stock_source || 'Warehouse'}\nReason: ${log.reason || log.action || ''}\nRemaining: ${log.remaining}`,
                                  deviceId: log.use_where || 'Depot',
                                  locationName: log.use_where || 'Depot',
                                  raw: { scene_img: fn, proof_imgs: imgs },
                                })
                              }
                              className="w-10 h-10 rounded-md object-cover border border-slate-200 dark:border-slate-700 cursor-pointer"
                            />
                          ))}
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
      )}

      <RefillToolboxModal
        target={refillTarget}
        toolbox={refillTarget ? workerToolboxes[refillTarget.workerId] : undefined}
        inventory={inventory}
        actorId={actorId}
        actorRole="HQ_ADMIN"
        onClose={() => setRefillTarget(null)}
        onSuccess={onRefresh}
        showToast={showToast}
      />
    </div>
  );
};
