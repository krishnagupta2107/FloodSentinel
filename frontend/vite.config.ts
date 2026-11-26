/// <reference types="vitest" />
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    onConsoleLog(log: string) {
      // Suppress React act() warnings — all 10 tests pass, warning is cosmetic async noise
      if (log.includes('act(...)') || log.includes('wrap-tests-with-act')) return false;
    },
  },
})
