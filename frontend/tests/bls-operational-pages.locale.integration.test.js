import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../src/stores/auth', () => ({
  useAuthStore: () => ({
    isAdmin: true,
    user: { id: 'user-1', organization_id: 'org-1', username: 'tester' },
    userRole: 'admin',
    hasPermission: () => true,
  }),
}))

vi.mock('../src/offline/blsQueue', () => ({
  createIdempotencyKey: () => 'test-idempotency-key',
  enqueueSpecimen: vi.fn(),
  acknowledgeSpecimen: vi.fn(),
  flushSpecimenQueue: vi.fn().mockResolvedValue({ sent: 0, failed: 0 }),
  getBlsDeviceId: vi.fn().mockResolvedValue('device-test'),
  getPendingSpecimenCount: vi.fn().mockResolvedValue(0),
  cacheBlsCatalogs: vi.fn().mockResolvedValue(undefined),
  readBlsCatalogs: vi.fn().mockResolvedValue(null),
}))

import Specimens from '../src/pages/Specimens.vue'
import FormTemplates from '../src/pages/FormTemplates.vue'
import SpecimenReports from '../src/pages/SpecimenReports.vue'
import { blsApi, organizationsApi } from '../src/api'
import { setLocale } from '../src/composables/useLocale'

const emptyList = { data: { items: [], total: 0 } }
const emptySummary = {
  data: {
    summary: {
      specimens_total: 0,
      shipments_total: 0,
      nbs_total: 0,
      phc_total: 0,
      quarantined_total: 0,
      missing_total: 0,
      rejected_total: 0,
      exception_shipments_total: 0,
      nbs_coverage_note: 'No coverage note',
    },
    specimens_by_status: {},
    specimens_by_program: {},
    specimens_by_type: [],
    shipments_by_status: {},
  },
}

function mountPage(component) {
  return mount(component, {
    global: {
      stubs: { RouterLink: { template: '<a><slot /></a>' } },
    },
  })
}

describe('BLS operational pages locale parity', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    Object.defineProperty(navigator, 'onLine', { configurable: true, value: true })
    vi.spyOn(organizationsApi, 'list').mockResolvedValue(emptyList)
    vi.spyOn(blsApi, 'specimenTypes').mockResolvedValue({ data: [] })
    vi.spyOn(blsApi, 'specimens').mockResolvedValue(emptyList)
    vi.spyOn(blsApi, 'shipments').mockResolvedValue(emptyList)
    vi.spyOn(blsApi, 'routes').mockResolvedValue({ data: [] })
    vi.spyOn(blsApi, 'formTemplates').mockResolvedValue({ data: [] })
    vi.spyOn(blsApi, 'formSubmissions').mockResolvedValue(emptyList)
    vi.spyOn(blsApi, 'reportSummary').mockResolvedValue(emptySummary)
  })

  afterEach(() => {
    setLocale('ar')
    vi.restoreAllMocks()
  })

  it('renders specimen tracking in Arabic RTL and English LTR', async () => {
    setLocale('ar')
    const wrapper = mountPage(Specimens)
    await flushPromises()
    expect(wrapper.get('main').attributes('dir')).toBe('rtl')
    expect(wrapper.text()).toContain('تتبع العينات المختبرية')

    setLocale('en')
    await flushPromises()
    expect(wrapper.get('main').attributes('dir')).toBe('ltr')
    expect(wrapper.text()).toContain('Laboratory specimen tracking')
    wrapper.unmount()
  })

  it('renders the form library in both languages and directions', async () => {
    setLocale('ar')
    const wrapper = mountPage(FormTemplates)
    await flushPromises()
    expect(wrapper.get('main').attributes('dir')).toBe('rtl')
    expect(wrapper.text()).toContain('مكتبة النماذج المختبرية')

    setLocale('en')
    await flushPromises()
    expect(wrapper.get('main').attributes('dir')).toBe('ltr')
    expect(wrapper.text()).toContain('Laboratory form library')
    wrapper.unmount()
  })

  it('renders specimen reports in both languages and directions', async () => {
    setLocale('ar')
    const wrapper = mountPage(SpecimenReports)
    await flushPromises()
    expect(wrapper.get('main').attributes('dir')).toBe('rtl')
    expect(wrapper.text()).toContain('تقارير العينات المختبرية')

    setLocale('en')
    await flushPromises()
    expect(wrapper.get('main').attributes('dir')).toBe('ltr')
    expect(wrapper.text()).toContain('Laboratory specimen reports')
    wrapper.unmount()
  })
})
