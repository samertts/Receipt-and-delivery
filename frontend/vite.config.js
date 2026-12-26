import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  plugins: [vue(), VitePWA({
    registerType: 'autoUpdate',
    workbox: { globPatterns: ['**/*.{js,css,html,svg,png,ico,woff2}'], navigateFallbackDenylist: [new RegExp('^/api/')], runtimeCaching: [], cleanupOutdatedCaches: true },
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
