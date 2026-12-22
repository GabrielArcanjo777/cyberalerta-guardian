import { defineConfig, devices } from '@playwright/test'

const CI = !!process.env.CI

export default defineConfig({
  testDir: './e2e',
  forbidOnly: CI,
  retries: CI ? 1 : 0,
  // Os testes usam a mesma API de verdade, com o mesmo banco: um por vez.
  workers: 1,
  reporter: CI ? [['github'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL: 'http://127.0.0.1:3000',
    trace: 'on-first-retry',
    launchOptions: { executablePath: process.env.CHROME_BIN },
  },
  projects: [
    { name: 'computador', use: devices['Desktop Chrome'] },
    { name: 'celular', use: devices['Pixel 7'] },
  ],
  webServer: [
    {
      command: 'python -m uvicorn main:app --host 127.0.0.1 --port 8000',
      cwd: '../backend',
      env: { CYBERALERTA_DISABLE_DOTENV: '1', STORAGE_BACKEND: 'memory', STORE_FULL_MESSAGE: 'true' },
      url: 'http://127.0.0.1:8000/health',
      // Nunca a API que já está aberta: os testes mudam consentimento, contato e casos.
      reuseExistingServer: false,
    },
    { command: 'npm run dev -- -p 3000', url: 'http://127.0.0.1:3000/login', reuseExistingServer: !CI, timeout: 120_000 },
    { command: 'python -m http.server 8090 --bind 127.0.0.1 --directory ../docs', url: 'http://127.0.0.1:8090', reuseExistingServer: !CI },
  ],
})
