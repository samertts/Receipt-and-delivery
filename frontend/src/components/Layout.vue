<template>
  <div class="app-shell min-h-screen" :dir="direction">
    <div v-if="auth.isAuthenticated" class="flex h-screen min-h-0 overflow-hidden">
      <button v-if="mobileOpen" type="button" class="fixed inset-0 z-40 bg-slate-950/60 lg:hidden"  :aria-label="t('actions.close')" @click="closeMobileSidebar"></button>
      <button type="button" class="fixed start-3 top-3 z-30 inline-flex h-11 w-11 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-800 shadow-sm lg:hidden" :aria-expanded="mobileOpen" aria-controls="bls-primary-sidebar" :aria-label="direction === 'rtl' ? 'فتح القائمة الرئيسية' : 'Open main navigation'" @click="openMobileSidebar">☰</button>
      <NotificationCenter />
      <Sidebar
        id="bls-primary-sidebar"
        :collapsed="mobileOpen ? false : ui.sidebarCollapsed"
        :mobile-open="mobileOpen"
        @toggle="ui.toggleSidebar"
        @close="closeMobileSidebar"
      />
      <main class="app-main flex-1 min-w-0 min-h-0 app-scroll-container">
        <div class="w-full min-w-0 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-16 pb-6 lg:py-6">
          <router-view />
        </div>
      </main>
    </div>
    <router-view v-else />
    <Toast />
  </div>
</template>

<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useUiStore } from '../stores/ui'
import Sidebar from './Sidebar.vue'
import Toast from './Toast.vue'
import NotificationCenter from './NotificationCenter.vue'
import { useLocale } from '../composables/useLocale'

const auth = useAuthStore()
const ui = useUiStore()
const { direction, t } = useLocale()
const route = useRoute()
const mobileOpen = ref(false)
let previousBodyOverflow = ''

function openMobileSidebar() {
  mobileOpen.value = true
}

function closeMobileSidebar() {
  mobileOpen.value = false
}

function onKeydown(event) {
  if (event.key === 'Escape' && mobileOpen.value) closeMobileSidebar()
}

watch(mobileOpen, (open) => {
  if (typeof document === 'undefined') return
  if (open) {
    previousBodyOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
  } else {
    document.body.style.overflow = previousBodyOverflow
  }
})

watch(() => route.fullPath, closeMobileSidebar)
if (typeof window !== 'undefined') window.addEventListener('keydown', onKeydown)
onBeforeUnmount(() => {
  if (typeof window !== 'undefined') window.removeEventListener('keydown', onKeydown)
  if (typeof document !== 'undefined') document.body.style.overflow = previousBodyOverflow
})
</script>
