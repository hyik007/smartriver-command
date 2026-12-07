import test from 'node:test';
import assert from 'node:assert/strict';

import { buildDailyComplianceReportHtml } from '../src/lib/dailyReport.ts';

test('buildDailyComplianceReportHtml embeds Ronda, Mission (CCTV + Proof), Gallery, and Stock Refill evidence', () => {
  const { html, dateStr } = buildDailyComplianceReportHtml({
    patrolDate: '2026-12-07',
    patrolGraceMin: 15,
    baseOrigin: 'https://smartriver-command.vercel.app',
    users: {
      'HQ-ADMIN-01': { id: 'HQ-ADMIN-01', name: 'Commander', role: 'HQ_ADMIN' },
      'WORKER-01': { id: 'WORKER-01', name: 'Amir <Field>', role: 'FIELD_WORKER', compliance_flags: 1 },
    },
    dailyWorkflows: {
      'WORKER-01': [
        {
          id: 'WF-01',
          time: '08:00',
          title: 'Morning Sensor Calibration',
          category: 'CALIBRATION',
          done: true,
          done_at: '08:04',
          reading_val: 'MQ-135 312 PPM',
          gps_stamp: '1.6005, 103.8185',
          proof_img: 'ronda_wf01.jpg',
          proof_imgs: ['ronda_wf01_extra.jpg'],
        },
      ],
    },
    sensorsData: {
      active_device: 'NODE-01',
      active: 'OK',
      devices: {},
      sensors: {
        temperature: 29.4,
        humidity: 78,
        gas_level: 312,
        dust_density: 0.012,
        battery_v: 12.6,
        current_ma: 410,
        battery_percent: 94,
        low_battery_warn: false,
      },
      telemetry: {
        incident_cat: 'NORMAL',
        status: 'OK',
        reasoning: 'Clear water',
        risk_score: 18,
        river_color: 'GREEN',
        debris_count: 0,
        stream_online: true,
      },
      deep_reasoning: {
        confidence: 0.95,
        predictive_forecast: 'Stable',
        recommended_sop: 'Routine',
        spatial_graph: 'NODE-01',
        visual_scene: 'Normal flow',
      },
      problems: {},
      trend: [],
      history: [],
      audit: [],
      gallery: [
        {
          id: 'EV-1',
          category: 'CCTV_TRIGGER',
          trigger: 'Floating Debris Detected',
          scene_img: 'cctv_scene_1.jpg',
          crop_img: 'cctv_crop_1.jpg',
          full_time: '2026-12-07 09:15:00',
          device_id: 'NODE-01',
          location_name: 'Sungai Tiram Jetty',
          report: 'AI detected plastic bottle cluster',
        },
      ],
    },
    hazeData: { aqi: 34, status: 'GOOD', color: 'green' },
    tasks: [
      {
        task_id: 'TSK-101',
        title: 'Inspect Dust Intake <script>alert(1)</script>',
        problem: 'Dust spike',
        priority: 'HIGH',
        assigned_to: 'WORKER-01',
        status: 'COMPLETED',
        trigger_cctv_img: 'task_cctv_before.jpg',
        completion_proof_imgs: ['task_worker_after.jpg'],
        parts_used: 'MESH-01 x1',
        proof_hash: 'abcdef1234567890',
        worker_note: 'Cleared intake mesh',
        completed_at: '09:20',
      },
    ],
    stockLogs: [
      {
        time: '09:30',
        worker_id: 'WORKER-01',
        part_id: 'MESH-01',
        part_name: 'Filter Mesh',
        delta: 2,
        action: 'REFILL',
        use_where: 'NODE-01 Toolbox',
        proof_img: 'refill_proof_1.jpg',
      },
    ],
  });

  assert.equal(dateStr, '2026-12-07');
  assert.match(html, /Evidence Photos Embedded: <b>7<\/b>/);
  assert.match(html, /https:\/\/smartriver-command\.vercel\.app\/static\/evidence\/ronda_wf01\.jpg/);
  assert.match(html, /https:\/\/smartriver-command\.vercel\.app\/static\/evidence\/ronda_wf01_extra\.jpg/);
  assert.match(html, /https:\/\/smartriver-command\.vercel\.app\/static\/evidence\/task_cctv_before\.jpg/);
  assert.match(html, /https:\/\/smartriver-command\.vercel\.app\/static\/evidence\/task_worker_after\.jpg/);
  assert.match(html, /Hash: abcdef1234/);
  assert.match(html, /Parts: MESH-01 x1/);
  assert.match(html, /Station Forensic Evidence Gallery/);
  assert.match(html, /https:\/\/smartriver-command\.vercel\.app\/static\/evidence\/cctv_scene_1\.jpg/);
  assert.match(html, /https:\/\/smartriver-command\.vercel\.app\/static\/evidence\/cctv_crop_1\.jpg/);
  assert.match(html, /Stock &amp; Toolbox Refill Evidence/);
  assert.match(html, /https:\/\/smartriver-command\.vercel\.app\/static\/evidence\/refill_proof_1\.jpg/);

  // XSS check
  assert.equal(html.includes('<script>'), false);
  assert.match(html, /&lt;script&gt;alert/);
});

test('buildDailyComplianceReportHtml escapes filenames cleanly when origin is relative', () => {
  const { html } = buildDailyComplianceReportHtml({
    patrolDate: '2026-12-07',
    patrolGraceMin: 10,
    baseOrigin: '',
    users: {},
    dailyWorkflows: {},
    stockLogs: [
      {
        time: '10:00',
        worker_id: 'WORKER-02',
        part_id: 'SCREW-01',
        part_name: 'M4 Screw',
        delta: 5,
        action: 'REFILL',
        proof_img: 'my photo"1.jpg',
      },
    ],
  });

  assert.match(html, /\/static\/evidence\/my%20photo%221\.jpg/);
});
