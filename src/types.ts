export interface SensorReading {
  temperature: number;
  humidity: number;
  gas_level: number;
  dust_density: number;
  battery_v: number;
  current_ma: number;
  battery_percent: number;
  low_battery_warn: boolean;
}

export interface DeviceNode {
  id: string;
  name: string;
  location?: string;
  lat: number;
  lng?: number;
  lon?: number;
  rtsp_url: string;
  status?: string;
  last_seen?: string;
  sensors: SensorReading;
}

export interface TelemetryData {
  incident_cat: string;
  status: string;
  reasoning: string;
  gpu_temp?: number;
  risk_score: number;
  river_color: string;
  debris_count: number;
  latest_face?: string | null;
  detected_targets?: Array<{ class?: string; conf?: number } | string>;
  stream_online: boolean;
  beacon_on?: boolean;
  active_rtsp?: string;
  demo_video_mode?: boolean;
}

export interface DeepReasoning {
  confidence: number;
  predictive_forecast: string;
  recommended_sop: string;
  spatial_graph: string;
  visual_scene: string;
}

export interface TrendPoint {
  time?: string;
  timestamp?: string;
  gas?: number;
  gas_level?: number;
  risk?: number;
  risk_score?: number;
  temp?: number;
  temperature?: number;
  dust?: number;
  dust_density?: number;
}

export interface GalleryItem {
  id?: string | number;
  category?: string;
  trigger?: string;
  scene_img?: string;
  crop_img?: string;
  proof_imgs?: string[];
  date_str?: string;
  time_str?: string;
  full_time?: string;
  device_id?: string;
  location_name?: string;
  duration?: string;
  report?: string;
}

export interface SensorModuleHealth {
  name: string;
  on: boolean;
  ok: boolean;
  state: 'OK' | 'ON' | 'ALERT' | 'FAULT' | 'LOW' | 'OFF' | string;
  detail: string;
}

export interface Esp32Heartbeat {
  online: boolean;
  state: 'ON' | 'DELAYED' | 'OFF' | string;
  age_sec: number | null;
  last_seen?: string;
  post_count: number;
  detail: string;
}

export interface SensorHealthSummary {
  total: number;
  ok_count: number;
  fault_count: number;
  off_count: number;
  overall: 'ALL_OK' | 'DEGRADED' | 'OFFLINE' | string;
}

export interface SensorHealthReport {
  device_id: string;
  esp32: Esp32Heartbeat;
  modules: {
    dht11: SensorModuleHealth;
    mq135: SensorModuleHealth;
    dust: SensorModuleHealth;
    camera: SensorModuleHealth;
    power?: SensorModuleHealth;
  };
  summary: SensorHealthSummary;
}

export interface SensorsResponse {
  backend_online?: boolean;
  cctv_ok?: boolean;
  active_device: string;
  active: string;
  devices: Record<string, DeviceNode>;
  sensors: SensorReading;
  sensor_health?: SensorHealthReport;
  devices_health?: Record<string, SensorHealthReport>;
  telemetry: TelemetryData;
  deep_reasoning: DeepReasoning;
  problems: Record<string, number>;
  trend: TrendPoint[];
  history: Array<{ time: string; cat: string; msg: string }>;
  audit: string[];
  gallery: GalleryItem[];
}

export interface HazeResponse {
  aqi: number;
  status: string;
  color: string;
  pm25?: number;
  pm10?: number;
  hardware_active?: boolean;
  raw_dust?: number;
  backend_online?: boolean;
}

export type UserRole = 'HQ_ADMIN' | 'FIELD_WORKER' | string;

export interface RbacUser {
  id: string;
  name: string;
  role: UserRole;
  password?: string;
  sector?: string;
  status?: string;
  hazmat_shirt?: boolean;
  certification?: string;
  gps_lat?: number;
  gps_lon?: number;
  gps_acc?: number;
  gps_active?: boolean;
  gps_time?: string;
  gps_ts?: number;
  gps_mock?: boolean;
  gps_distance_m?: number;
  compliance_flags?: number;
  login_device?: string;
  login_ip?: string;
  login_time?: string;
}

export interface SopStep {
  step_no?: number;
  text: string;
  done: boolean;
  done_at?: string;
  done_ts?: number;
}

export interface MissionTask {
  task_id: string;
  title: string;
  problem: string;
  ai_details?: string;
  telemetry_snapshot?: {
    risk_score?: number;
    gas_ppm?: number;
    temperature?: number;
    humidity?: number;
    dust_mgm3?: number;
    water_color?: string;
    debris_count?: number;
    ai_triplets?: string[];
    ai_reasoning?: string;
  };
  regulatory_clauses?: {
    eqa_1974?: string;
    osha_1994?: string;
    iso_standard?: string;
  };
  node_id?: string;
  location?: string;
  lat?: number;
  lon?: number;
  priority: string;
  hazmat_required?: boolean;
  assigned_to: string;
  assigned_name?: string;
  assigned_hazmat_certified?: boolean;
  status: 'PENDING' | 'ACCEPTED' | 'IN_PROGRESS' | 'COMPLETED' | 'VERIFIED' | string;
  verified_by?: string;
  verified_at?: string;
  hq_verification_note?: string;
  created_at?: string;
  created_ts?: number;
  sla_due_ts?: number;
  updated_at?: string;
  accepted_at?: string;
  arrived_at?: string;
  completed_at?: string;
  completed_distance_m?: number;
  resolution_duration_sec?: number;
  last_sop_ts?: number;
  offsite_flag?: boolean;
  offsite_distance_m?: number;
  offsite_reason?: string;
  evidence_img?: string;
  trigger_cctv_img?: string;
  completion_proof_img?: string;
  completion_proof_imgs?: string[];
  proof_hash?: string;
  proof_gps_lat?: number;
  proof_gps_lon?: number;
  proof_distance_m?: number;
  proof_time?: string;
  root_cause?: string;
  parts_used?: string;
  parts_source?: string;
  worker_note?: string;
  closure_telemetry?: {
    risk_score?: number;
    gas_ppm?: number;
    temperature?: number;
    humidity?: number;
    dust_mgm3?: number;
    water_color?: string;
    debris_count?: number;
    recorded_at?: string;
  };
  sop_steps?: SopStep[];
  auto_generated?: boolean;
}

export interface RoutineStep {
  id: string;
  time: string;
  due_hm?: string;
  due_ts?: number;
  grace_end_ts?: number;
  patrol_status?: 'DONE' | 'UPCOMING' | 'DUE_SOON' | 'WARNING' | 'MISSED_REPORTED' | string;
  warn_sent?: boolean;
  warn_sent_at?: string;
  reported_hq?: boolean;
  reported_hq_at?: string;
  title: string;
  category: string;
  done: boolean;
  done_at?: string;
  done_ts?: number;
  reading_val?: string;
  proof_img?: string;
  proof_imgs?: string[];
  gps_stamp?: string;
  distance_m?: number;
  offsite_flag?: boolean;
  offsite_reason?: string;
  on_time?: boolean;
  points_awarded?: number;
}

export interface WorkerAccountability {
  score: number;
  routine_pct: number;
  tasks_completed: number;
  overdue_count: number;
  flags_count: number;
  flags_today?: number;
  gps_fresh: boolean;
  idle_minutes: number;
  mock_gps: boolean;
  last_distance_m: number;
  box_radius_m?: number;
  at_box_now?: boolean;
  visited_box_today?: boolean;
  last_at_box_time?: string;
  merit_points?: number;
  points_today?: number;
  streak_days?: number;
  hq_stars?: number;
  rank_title?: string;
  next_rank_pts?: number;
  shift_bonus_eligible?: boolean;
  shift_bonus_claimed?: boolean;
  on_time_rondas?: number;
  missed_rondas?: number;
  score_breakdown?: {
    base: number;
    flags_penalty: number;
    overdue_penalty: number;
    mock_penalty: number;
    stale_penalty: number;
    perfect_bonus: number;
  };
}

export interface SecurityPolicy {
  strict_geofence: boolean;
  geofence_radius_m: number;
  box_radius_m?: number;
  min_sop_interval_sec: number;
  patrol_grace_min?: number;
}

export interface ComplianceLogItem {
  time: string;
  type: string;
  user_id: string;
  detail: string;
}

export interface InventoryItem {
  part_id: string;
  name: string;
  category: string;
  qty: number;
  warehouse_qty?: number;
  van_qty?: number;
  van_par_qty?: number;
  van_slot?: string;
  failure_rate?: 'HIGH' | 'MEDIUM' | 'STANDARD' | string;
  wear_note?: string;
  restock_order_qty?: number;
  restock_eta?: string;
  min_qty?: number;
  unit?: string;
  location?: string;
  item_img?: string;
}

export interface StockLog {
  log_id?: string;
  time: string;
  worker_id: string;
  actor_id?: string;
  part_id: string;
  part_name: string;
  category?: string;
  delta?: number;
  stock_source?: string;
  use_where?: string;
  reason?: string;
  proof_img?: string;
  proof_imgs?: string[];
  action?: string;
  remaining: number;
  warehouse_remaining?: number;
  van_remaining?: number;
}

export interface ToolboxHandTool {
  id: string;
  name: string;
  checked: boolean;
}

export interface WorkerToolbox {
  items: Record<string, { qty: number; par: number }>;
  hand_tools: ToolboxHandTool[];
  updated_at?: string;
}

export interface LocationReasonItem {
  id: string;
  time: string;
  date?: string;
  user_id: string;
  context_id?: string;
  reason: string;
  lat?: number;
  lon?: number;
  distance_m?: number;
  at_box?: boolean;
  hq_status: 'PENDING' | 'APPROVED' | 'REJECTED' | string;
  hq_note?: string;
}

export interface NotificationItem {
  id?: string;
  seq?: number;
  target: string;
  title: string;
  message: string;
  severity: string;
  task_id?: string;
  ring_siren?: boolean;
  time_str?: string;
  date_str?: string;
  ts?: number;
}

export interface LoginAuditItem {
  time: string;
  user_id: string;
  device?: string;
  ip?: string;
  ok: boolean;
  note?: string;
}

export interface AuditChainEntry {
  seq: number;
  time: string;
  ts: number;
  actor_id: string;
  role: string;
  action: string;
  target: string;
  summary: string;
  prev_hash: string;
  entry_hash: string;
}

export interface AuditChainStatus {
  valid: boolean;
  count: number;
  broken_seq: number | null;
  head_hash: string;
}

export interface BoxLocation {
  device_id?: string;
  lat: number;
  lon: number;
  name?: string;
  updated_at?: string;
  updated_by?: string;
}

export interface BoxLockLogItem {
  id: string;
  time: string;
  date?: string;
  ts?: number;
  user_id: string;
  dist_m?: number;
  reason?: string;
  context_id?: string;
  cctv_img?: string;
  relocked?: boolean;
  relocked_at?: string;
  dials_scrambled?: boolean;
}

export interface BoxLockConfig {
  lock_model?: string;
  pin?: string | null;
  pin_length?: number;
  weak_pin?: boolean;
  require_geofence?: boolean;
  require_hq_approval?: boolean;
  reveal_ttl_sec?: number;
  last_rotated_at?: string;
  rotation_due_days?: number;
  has_approval?: boolean;
  pending_approvals?: Record<string, { granted_at?: string; expires_ts?: number }>;
  unlock_logs?: BoxLockLogItem[];
}

export interface RbacState {
  backend_online?: boolean;
  auth_required?: boolean;
  session_role?: string;
  box_location?: BoxLocation;
  box_lock?: BoxLockConfig;
  audit_chain?: AuditChainEntry[];
  audit_chain_status?: AuditChainStatus;
  users: Record<string, RbacUser>;
  daily_workflows: Record<string, RoutineStep[]>;
  inventory: InventoryItem[];
  stock_logs: StockLog[];
  tasks: MissionTask[];
  notifications: NotificationItem[];
  alarm_seq: number;
  push_topic?: string;
  login_audit_logs: LoginAuditItem[];
  security_stats: {
    ddos_blocked?: number;
    brute_blocked?: number;
  };
  accountability?: Record<string, WorkerAccountability>;
  security_policy?: SecurityPolicy;
  compliance_logs?: ComplianceLogItem[];
  worker_toolboxes?: Record<string, WorkerToolbox>;
  location_reasons?: LocationReasonItem[];
  patrol_date?: string;
  server_ts?: number;
}

export interface NormalizedGalleryEntry {
  id: string;
  title: string;
  timeLabel: string;
  dateLabel: string;
  imageUrl: string;
  report: string;
  deviceId: string;
  locationName: string;
  raw: GalleryItem;
}

export type AdminTabId =
  | 'home'
  | 'reports'
  | 'workflows'
  | 'stock'
  | 'tracking'
  | 'map'
  | 'settings';
export type WorkerTabId = 'missions' | 'workflows' | 'stock' | 'camera' | 'safety';
