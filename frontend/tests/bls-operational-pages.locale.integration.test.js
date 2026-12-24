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
import { useBlsLocale } from '../src/composables/useBlsLocale'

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
    expect(wrapper.text()).toContain('لا يمكن حساب نسبة تغطية غربلة المواليد دون مقام موثوق')

    setLocale('en')
    await flushPromises()
    expect(wrapper.get('main').attributes('dir')).toBe('ltr')
    expect(wrapper.text()).toContain('Laboratory specimen reports')
    expect(wrapper.text()).toContain('Newborn screening coverage cannot be calculated without a reliable denominator')
    wrapper.unmount()
  })

  it('resolves specimen workflow translations from their documented namespaces in both languages', () => {
    const { t } = useBlsLocale()
    const requiredKeys = [
      'specimens.labels.choose',
      'specimens.fields.testOrder',
      'specimens.labels.searchPlaceholder',
      'specimens.labels.finalReject',
      'specimens.labels.labReviewHelp',
      'specimens.labels.specimenReason',
      'specimens.labels.noLabReview',
      'specimens.labels.recoveryHelp',
      'specimens.labels.lastLocation',
      'specimens.labels.recoveredAt',
      'specimens.labels.selectOrganization',
      'specimens.labels.foundQuestion',
      'specimens.labels.programPlaceholder',
      'specimens.labels.blood',
      'specimens.labels.urine',
      'specimens.labels.stool',
      'specimens.labels.swab',
      'specimens.labels.sputum',
      'specimens.labels.dbs',
      'specimens.labels.other',
      'specimens.labels.maxTransport',
      'specimens.labels.minTemperature',
      'specimens.labels.maxTemperature',
      'specimens.labels.temperatureRequired',
      'specimens.labels.handling',
      'specimens.labels.acceptanceJson',
      'specimens.labels.registeredTypes',
      'specimens.labels.deactivateType',
      'specimens.labels.activateType',
      'specimens.labels.autoLimits',
      'specimens.labels.noTypesYet',
      'specimens.labels.collected',
      'specimens.labels.ready',
      'specimens.labels.inTransit',
      'specimens.labels.received',
      'specimens.labels.accepted',
      'specimens.labels.quarantined',
      'specimens.labels.rejected',
      'specimens.labels.processing',
      'specimens.labels.completed',
      'specimens.labels.dispatched',
      'specimens.labels.partiallyReceived',
      'specimens.labels.exception',
      'specimens.totalSamples',
      'specimens.page',
      'specimens.of',
      'specimens.pendingCount',
      'specimens.syncButton',
      'specimens.tabsLabel',
      'specimens.messages.barcodeScan',
      'specimens.messages.retrySameKey',
      'specimens.messages.registrationFailed',
      'specimens.messages.secureReferenceUnavailable',
    ]

    for (const locale of ['ar', 'en']) {
      setLocale(locale)
      for (const key of requiredKeys) {
        expect(t(key), `${locale} translation missing for ${key}`).not.toBe(key)
      }
    }
  })

  it('does not render a coverage note when the summary has no note', async () => {
    vi.mocked(blsApi.reportSummary).mockResolvedValueOnce({
      data: { ...emptySummary.data, summary: { ...emptySummary.data.summary, nbs_coverage_note: null } },
    })
    const wrapper = mountPage(SpecimenReports)
    await flushPromises()

    expect(wrapper.text()).not.toContain('Newborn screening coverage')
    expect(wrapper.text()).not.toContain('نسبة تغطية غربلة المواليد')
    wrapper.unmount()
  })
})
