#!/usr/bin/env node
/**
 * Launch SmartRiver Command locally in 1-command Mock Hardware Mode:
 * starts the local mock ESP32/AI edge server (127.0.0.1:8080) alongside Vite.
 */
import { spawn } from 'node:child_process';

const mock = spawn(process.execPath, ['scripts/mock-edge-server.mjs'], {
  stdio: 'inherit',
  env: { ...process.env, PORT: '8080', HOST: '127.0.0.1', MOCK_GATE_ENFORCED: 'false' },
});

const viteCmd = process.platform === 'win32' ? 'npx.cmd' : 'npx';
const vite = spawn(viteCmd, ['vite'], {
  stdio: 'inherit',
  env: { ...process.env, VITE_DEV_BACKEND_URL: 'http://127.0.0.1:8080' },
});

function shutdown() {
  mock.kill();
  vite.kill();
  process.exit(0);
}

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
vite.on('exit', (code) => {
  mock.kill();
  process.exit(code ?? 0);
});
