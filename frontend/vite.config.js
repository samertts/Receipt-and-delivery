import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  plugins: [vue(), VitePWA({
    registerType: 'autoUpdate',
    workbox: {
      globPatterns: ['**/*.{js,css,html,svg,png,ico,woff2}'],
      navigateFallbackDenylist: [new RegExp('^/api/')],
      runtimeCaching: [{
        urlPattern: ({ url }) =>
          (url.hostname === 'cdn.jsdelivr.net' &&
            (url.pathname.startsWith('/npm/tesseract.js@') || url.pathname.startsWith('/npm/tesseract.js-core@'))) ||
          (url.hostname === 'tessdata.projectnaptha.com' && url.pathname.startsWith('/4.0.0/')),
        handler: 'CacheFirst',
        options: {
          cacheName: 'bls-ocr-assets-v1',
          expiration: { maxEntries: 16, maxAgeSeconds: 15552000 },
          cacheableResponse: { statuses: [0, 200] },
        },
      }],
      cleanupOutdatedCaches: true,
    },
    manifest: {
      name: 'نظام تتبع العينات المختبرية — دائرة صحة بابل',
      short_name: 'BLS-Track',
      display: 'standalone',
      background_color: '#ffffff',
      theme_color: '#1f3a5f',
      lang: 'ar-IQ',
      start_url: '/',
      icons: [{ src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' }]
    }
  })]
})
