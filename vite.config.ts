import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      '/api': 'http://54.169.219.227:8080',
      '/video_feed': 'http://54.169.219.227:8080',
      '/static': 'http://54.169.219.227:8080',
      '/SmartRiver.apk': 'http://54.169.219.227:8080',
      '/download_standalone_app': 'http://54.169.219.227:8080',
      '/manifest.json': 'http://54.169.219.227:8080',
      '/app_icon_192.png': 'http://54.169.219.227:8080',
      '/app_icon_512.png': 'http://54.169.219.227:8080',
      '/sw.js': 'http://54.169.219.227:8080'
    }
  }
})
