import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { resolve } from 'path'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: {
    sourcemap: false,
    rollupOptions: {
      input: {
        main: resolve(__dirname, 'index.html'),
        keygen: resolve(__dirname, 'keygen.html'),
      },
    },
  },
  server: {
    proxy: {
      '/api': process.env.VITE_DEV_BACKEND_URL || 'http://127.0.0.1:8080',
      '/video_feed': process.env.VITE_DEV_BACKEND_URL || 'http://127.0.0.1:8080',
      '/static': process.env.VITE_DEV_BACKEND_URL || 'http://127.0.0.1:8080',
      '/SmartRiver.apk': process.env.VITE_DEV_BACKEND_URL || 'http://127.0.0.1:8080',
      '/download_standalone_app': process.env.VITE_DEV_BACKEND_URL || 'http://127.0.0.1:8080',
      '/manifest.json': process.env.VITE_DEV_BACKEND_URL || 'http://127.0.0.1:8080',
      '/app_icon_192.png': process.env.VITE_DEV_BACKEND_URL || 'http://127.0.0.1:8080',
      '/app_icon_512.png': process.env.VITE_DEV_BACKEND_URL || 'http://127.0.0.1:8080',
      '/sw.js': process.env.VITE_DEV_BACKEND_URL || 'http://127.0.0.1:8080'
    }
  }
})
