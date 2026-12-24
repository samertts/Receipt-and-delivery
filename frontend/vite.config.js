import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  plugins: [vue(), VitePWA({
    registerType: 'autoUpdate',
    workbox: {
      globPatterns: ['**/*.{js,css,html,svg,png,ico,woff2}'],
      globIgnores: ['**/ocr/**'], // OCR engine/core are lazy runtime-cached, not eagerly precached.
      navigateFallbackDenylist: [new RegExp('^/api/')],
      runtimeCaching: [
        {
          urlPattern: ({ url }) => url.origin === self.location.origin && url.pathname.startsWith('/ocr/'),
          handler: 'CacheFirst',
          options: {
            cacheName: 'bls-ocr-runtime-v1',
            expiration: { maxEntries: 16, maxAgeSeconds: 15552000 },
          },
        },
        {
          urlPattern: ({ url }) =>
            url.hostname === 'cdn.jsdelivr.net' &&
            url.pathname.includes('/npm/@tesseract.js-data/'),
          handler: 'CacheFirst',
          options: {
            cacheName: 'bls-ocr-language-v1',
            expiration: { maxEntries: 8, maxAgeSeconds: 15552000 },
            cacheableResponse: { statuses: [0, 200] },
          },
        },
      ],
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
