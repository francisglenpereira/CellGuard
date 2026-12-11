import { existsSync } from 'node:fs';
import { defineConfig } from '@playwright/test';

const venv = process.platform === 'win32' ? '../.venv/Scripts/python.exe' : '../.venv/bin/python';
const python = process.env.CELLGUARD_PYTHON ?? (existsSync(venv) ? `"${venv}"` : 'python');

export default defineConfig({
  testDir: '.',
  workers: 1,
  use: { baseURL: 'http://127.0.0.1:8123' },
  webServer: {
    command: `${python} -m cellguard`,
    url: 'http://127.0.0.1:8123/api/health',
    env: { PORT: '8123' },
    reuseExistingServer: false,
  },
});
