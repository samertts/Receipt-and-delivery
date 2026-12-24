import { createPinia, setActivePinia } from 'pinia'
import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const routeState = vi.hoisted(() => ({ path: '/dashboard' }))
const routerPush = vi.hoisted(() => vi.fn())

vi.mock('vue-router', () => ({
  useRoute: () => routeState,
  useRouter: () => ({ push: routerPush }),
}))

import Sidebar from '../src/components/Sidebar.vue'
import { useAuthStore } from '../src/stores/auth'
import { setLocale } from '../src/composables/useLocale'

function mountSidebar({ mobileOpen = false } = {}) {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  auth.user = { username: 'tester', role: 'admin' }
  auth.permissions = [
    'view_dashboard',
    'view_specimens',
    'view_organizations',
    'view_users',
    'view_audit_logs',
    'use_devices',
  ]

  return mount(Sidebar, {
    props: { collapsed: false, mobileOpen },
    global: {
      plugins: [pinia],
      stubs: {
        RouterLink: {
          props: ['to'],
          template: '<a :href="to" :aria-current="$attrs[\'aria-current\']"><slot /></a>',
        },
      },
    },
  })
}

describe('BLS navigation UI', () => {
  beforeEach(() => {
    routeState.path = '/dashboard'
    routerPush.mockReset()
  })

  afterEach(() => setLocale('ar'))

  it('exposes the active route and an accessible navigation landmark', () => {
    setLocale('ar')
    const wrapper = mountSidebar()

    expect(wrapper.get('nav[aria-label="التنقل الرئيسي"]').exists()).toBe(true)
    expect(wrapper.get('a[href="/dashboard"]').text()).toContain('لوحة القيادة')
    expect(wrapper.get('a[href="/dashboard"]').attributes('aria-current')).toBe('page')
  })

  it('renders the mobile drawer and emits close after navigation', async () => {
    setLocale('ar')
    const wrapper = mountSidebar({ mobileOpen: true })

    expect(wrapper.classes()).toContain('fixed')
    await wrapper.get('a[href="/specimens"]').trigger('click')
    expect(wrapper.emitted('close')).toHaveLength(1)
  })

  it('uses English navigation labels when English is selected', () => {
    setLocale('en')
    const wrapper = mountSidebar()

    expect(wrapper.text()).toContain('Dashboard')
    expect(wrapper.text()).toContain('Specimens & shipments')
    expect(wrapper.text()).toContain('User management')
    expect(wrapper.text()).toContain('Form library')
  })
})
