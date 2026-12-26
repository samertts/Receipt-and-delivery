import { createPinia, setActivePinia } from 'pinia'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import BlsDashboard from '../src/pages/BlsDashboard.vue'
import { blsApi } from '../src/api'
import { setLocale } from '../src/composables/useLocale'

const reportFixture = {
  summary: {
    specimens_total: 18,
    shipments_total: 4,
    nbs_total: 6,
    phc_total: 8,
    quarantined_total: 1,
    missing_total: 0,
    rejected_total: 2,
    exception_shipments_total: 1,
    nbs_coverage_note: 'Coverage note',
  },
  specimens_by_status: { collected: 10, received: 8 },
  shipments_by_status: { dispatched: 2, received: 2 },
  specimens_by_program: { NBS: 6, PHC: 8 },
  specimens_by_type: [{ code: 'DBS', count: 6 }],
}

function mountDashboard() {
  const pinia = createPinia()
  setActivePinia(pinia)
  return mount(BlsDashboard, {
    global: {
      plugins: [pinia],
      stubs: { RouterLink: { template: '<a><slot /></a>' } },
    },
  })
}

describe('BLS dashboard bilingual interface', () => {
  beforeEach(() => {
    vi.spyOn(blsApi, 'reportSummary').mockResolvedValue({ data: reportFixture })
  })

  afterEach(() => {
    vi.restoreAllMocks()
    setLocale('ar')
  })

  it('renders Arabic labels and RTL direction', async () => {
    setLocale('ar')
    const wrapper = mountDashboard()
    await flushPromises()

    expect(wrapper.get('main').attributes('dir')).toBe('rtl')
    expect(wrapper.text()).toContain('لوحة القيادة المختبرية')
    expect(wrapper.text()).toContain('إجمالي العينات')
    expect(wrapper.text()).toContain('عينات بالحجر')
    expect(wrapper.text()).toContain('توزيع حالات العينات')
    expect(wrapper.text()).toContain('لا يمكن حساب نسبة تغطية غربلة المواليد دون مقام موثوق')
  })

  it('renders English labels and LTR direction', async () => {
    setLocale('en')
    const wrapper = mountDashboard()
    await flushPromises()

    expect(wrapper.get('main').attributes('dir')).toBe('ltr')
    expect(wrapper.text()).toContain('Laboratory Operations Dashboard')
    expect(wrapper.text()).toContain('Total specimens')
    expect(wrapper.text()).toContain('Quarantined specimens')
    expect(wrapper.text()).toContain('Specimen status distribution')
    expect(wrapper.text()).toContain('Newborn screening coverage cannot be calculated without a reliable denominator')
  })

  it('shows a retryable error without discarding the page shell', async () => {
    setLocale('en')
    vi.mocked(blsApi.reportSummary).mockRejectedValueOnce(new Error('network down'))
    const wrapper = mountDashboard()
    await flushPromises()

    expect(wrapper.get('[role="alert"]').text()).toContain('Unable to load dashboard indicators')
    expect(wrapper.text()).toContain('Retry')
  })
})
