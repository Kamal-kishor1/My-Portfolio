import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { fileURLToPath } from 'node:url';

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@': fileURLToPath(new URL('.', import.meta.url)) } },
  server: {
    host: '0.0.0.0',
    port: 3001,
    proxy: {
      '/api': { target: 'http://127.0.0.1:8002', changeOrigin: true },
      '/health': { target: 'http://127.0.0.1:8002', changeOrigin: true },
    },
  },
  preview: { host: '0.0.0.0', port: 3001 },
});
