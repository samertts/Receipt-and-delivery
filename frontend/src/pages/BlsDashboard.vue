<template>
  <main :dir="direction" class="space-y-5">
    <header class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-2xl font-bold text-slate-900">{{ copy.title }}</h1>
        <p class="mt-1 text-sm text-slate-500">{{ copy.subtitle }}</p>
      </div>
      <div class="flex items-center gap-2">
        <span class="text-xs text-slate-500">{{ copy.period }}</span>
        <button type="button" @click="load" :disabled="loading" class="min-h-11 rounded-lg border px-3 py-2 text-sm disabled:opacity-50">{{ loading ? copy.loading : copy.refresh }}</button>
      </div>
    </header>

    <p v-if="error" role="alert" class="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
      {{ error }}
      <button type="button" @click="load" class="ms-3 font-semibold underline">{{ copy.retry }}</button>
    </p>

    <section v-if="loading && !report" class="grid grid-cols-2 gap-2 sm:gap-3 xl:grid-cols-4" :aria-label="copy.loading" aria-live="polite">
      <div v-for="n in 8" :key="n" class="h-24 animate-pulse rounded-xl border bg-slate-100" />
    </section>

    <template v-if="report">
      <section class="grid grid-cols-2 gap-2 sm:gap-3 xl:grid-cols-4">
        <article v-for="card in cards" :key="card.key" class="min-w-0 rounded-xl border border-slate-200 bg-white p-3 sm:p-4">
          <p class="text-xs leading-5 text-slate-500">{{ card.label }}</p>
          <p class="mt-2 text-2xl font-bold tabular-nums sm:text-3xl" :class="card.tone || 'text-slate-900'">{{ card.value ?? '—' }}</p>
        </article>
      </section>

      <section class="grid gap-4 lg:grid-cols-2">
        <article class="rounded-xl border bg-white p-4">
          <div class="mb-3 flex items-center justify-between gap-2">
            <h2 class="font-semibold">{{ copy.specimenStatus }}</h2>
            <router-link to="/specimens" class="text-xs text-blue-700 underline">{{ copy.openSpecimens }}</router-link>
          </div>
          <div v-for="(count, key) in report.specimens_by_status" :key="key" class="flex items-center justify-between border-t py-2 text-sm">
            <span>{{ statusLabel(key) }}</span><b class="tabular-nums">{{ count }}</b>
          </div>
          <p v-if="!Object.keys(report.specimens_by_status || {}).length" class="py-4 text-sm text-slate-400">{{ copy.noPeriodData }}</p>
        </article>

        <article class="rounded-xl border bg-white p-4">
          <div class="mb-3 flex items-center justify-between gap-2">
            <h2 class="font-semibold">{{ copy.shipmentStatus }}</h2>
            <router-link to="/specimens" class="text-xs text-blue-700 underline">{{ copy.manageShipments }}</router-link>
          </div>
          <div v-for="(count, key) in report.shipments_by_status" :key="key" class="flex items-center justify-between border-t py-2 text-sm">
            <span>{{ shipmentLabel(key) }}</span><b class="tabular-nums">{{ count }}</b>
          </div>
          <p v-if="!Object.keys(report.shipments_by_status || {}).length" class="py-4 text-sm text-slate-400">{{ copy.noPeriodData }}</p>
        </article>

        <article class="rounded-xl border bg-white p-4">
          <h2 class="mb-3 font-semibold">{{ copy.programBreakdown }}</h2>
          <div v-for="(count, key) in report.specimens_by_program" :key="key" class="flex justify-between border-t py-2 text-sm">
            <span>{{ programLabel(key) }}</span><b class="tabular-nums">{{ count }}</b>
          </div>
          <p v-if="!Object.keys(report.specimens_by_program || {}).length" class="py-4 text-sm text-slate-400">{{ copy.noPeriodData }}</p>
        </article>

        <article class="rounded-xl border bg-white p-4">
          <h2 class="mb-3 font-semibold">{{ copy.specimenTypeBreakdown }}</h2>
          <div v-for="item in report.specimens_by_type || []" :key="item.code" class="flex justify-between border-t py-2 text-sm">
            <span>{{ item.code }}</span><b class="tabular-nums">{{ item.count }}</b>
          </div>
          <p v-if="!report.specimens_by_type?.length" class="py-4 text-sm text-slate-400">{{ copy.noPeriodData }}</p>
        </article>
      </section>

      <section class="rounded-xl border border-slate-200 bg-white p-4">
        <h2 class="mb-3 font-semibold">{{ copy.operationalAlerts }}</h2>
        <div class="grid gap-2 sm:grid-cols-3">
          <div class="rounded-lg bg-amber-50 p-3">
            <p class="text-xs text-amber-800">{{ copy.quarantined }}</p>
            <b class="text-xl text-amber-900">{{ report.summary.quarantined_total ?? 0 }}</b>
          </div>
          <div class="rounded-lg bg-red-50 p-3">
            <p class="text-xs text-red-800">{{ copy.missing }}</p>
            <b class="text-xl text-red-900">{{ report.summary.missing_total ?? 0 }}</b>
          </div>
          <div class="rounded-lg bg-orange-50 p-3">
            <p class="text-xs text-orange-800">{{ copy.exceptionShipments }}</p>
            <b class="text-xl text-orange-900">{{ report.summary.exception_shipments_total ?? 0 }}</b>
          </div>
        </div>
        <p v-if="nbsCoverageNote" class="mt-3 text-xs text-slate-500">{{ nbsCoverageNote }}</p>
      </section>

      <nav class="flex flex-wrap gap-2" :aria-label="copy.quickLinks">
        <router-link to="/specimens" class="min-h-11 rounded-lg bg-blue-700 px-4 py-2 text-sm text-white">{{ copy.specimensAndShipments }}</router-link>
        <router-link to="/specimen-reports" class="min-h-11 rounded-lg border px-4 py-2 text-sm">{{ copy.detailedReports }}</router-link>
        <router-link v-if="auth.hasPermission('view_users')" to="/users" class="min-h-11 rounded-lg border px-4 py-2 text-sm">{{ copy.userManagement }}</router-link>
        <router-link v-if="auth.hasPermission('view_organizations')" to="/organizations" class="min-h-11 rounded-lg border px-4 py-2 text-sm">{{ copy.organizations }}</router-link>
      </nav>
    </template>
  </main>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { blsApi } from '../api'
import { useAuthStore } from '../stores/auth'
import { useLocale } from '../composables/useLocale'

const auth = useAuthStore()
const { locale, direction } = useLocale()
const report = ref(null)
const loading = ref(false)
const error = ref('')
const end = new Date()
const start = new Date(end)
start.setDate(start.getDate() - 29)

const translations = {
  ar: {
    title: 'لوحة القيادة المختبرية',
    subtitle: 'مؤشرات تشغيل العينات والشحنات ضمن نطاق صلاحيات حسابك.',
    period: 'آخر 30 يوماً', loading: 'جارٍ التحميل…', refresh: 'تحديث البيانات', retry: 'إعادة المحاولة',
    specimenStatus: 'توزيع حالات العينات', openSpecimens: 'فتح العينات', noPeriodData: 'لا توجد بيانات ضمن الفترة.',
    shipmentStatus: 'حالة الشحنات', manageShipments: 'إدارة الشحنات', programBreakdown: 'حسب البرنامج',
    specimenTypeBreakdown: 'حسب نوع العينة', operationalAlerts: 'تنبيهات تشغيلية',
    quarantined: 'عينات بالحجر', missing: 'عينات مفقودة', exceptionShipments: 'شحنات استثنائية',
    quickLinks: 'روابط سريعة', specimensAndShipments: 'العينات والشحنات', detailedReports: 'التقارير التفصيلية',
    userManagement: 'إدارة الحسابات', organizations: 'المؤسسات', totalSpecimens: 'إجمالي العينات',
    totalShipments: 'إجمالي الشحنات', nbs: 'غربلة حديثي الولادة', phc: 'فحوصات الرعاية الأولية',
    rejected: 'عينات مرفوضة', loadError: 'تعذر تحميل مؤشرات لوحة القيادة',
    nbsCoverageNote: 'لا يمكن حساب نسبة تغطية غربلة المواليد دون مقام موثوق لعدد الولادات أو المواليد المستهدفين.',
    statuses: { collected: 'مجمعة', ready_for_dispatch: 'جاهزة للإرسال', in_transit: 'قيد النقل', received: 'مستلمة', accepted: 'مقبولة', quarantined: 'بالحجر', rejected: 'مرفوضة', missing: 'مفقودة', processing: 'قيد الفحص', completed: 'مكتملة' },
    shipments: { dispatched: 'مرسلة', partially_received: 'استلام جزئي', received: 'مستلمة', exception: 'استثناء' },
    programs: { NBS: 'غربلة حديثي الولادة', PHC: 'الرعاية الصحية الأولية', CDS: 'الترصد الوبائي' },
  },
  en: {
    title: 'Laboratory Operations Dashboard',
    subtitle: 'Specimen and shipment indicators within your account permissions.',
    period: 'Last 30 days', loading: 'Loading…', refresh: 'Refresh data', retry: 'Retry',
    specimenStatus: 'Specimen status distribution', openSpecimens: 'Open specimens', noPeriodData: 'No data for this period.',
    shipmentStatus: 'Shipment status', manageShipments: 'Manage shipments', programBreakdown: 'By programme',
    specimenTypeBreakdown: 'By specimen type', operationalAlerts: 'Operational alerts',
    quarantined: 'Quarantined specimens', missing: 'Missing specimens', exceptionShipments: 'Exception shipments',
    quickLinks: 'Quick links', specimensAndShipments: 'Specimens & shipments', detailedReports: 'Detailed reports',
    userManagement: 'User management', organizations: 'Organizations', totalSpecimens: 'Total specimens',
    totalShipments: 'Total shipments', nbs: 'Newborn screening', phc: 'Primary healthcare tests',
    rejected: 'Rejected specimens', loadError: 'Unable to load dashboard indicators',
    nbsCoverageNote: 'Newborn screening coverage cannot be calculated without a reliable denominator for the number of births or target newborn population.',
    statuses: { collected: 'Collected', ready_for_dispatch: 'Ready for dispatch', in_transit: 'In transit', received: 'Received', accepted: 'Accepted', quarantined: 'Quarantined', rejected: 'Rejected', missing: 'Missing', processing: 'Processing', completed: 'Completed' },
    shipments: { dispatched: 'Dispatched', partially_received: 'Partially received', received: 'Received', exception: 'Exception' },
    programs: { NBS: 'Newborn screening', PHC: 'Primary healthcare', CDS: 'Communicable disease surveillance' },
  },
}
const copy = computed(() => translations[locale.value] || translations.ar)
const nbsCoverageNote = computed(() => report.value?.summary?.nbs_coverage_note ? copy.value.nbsCoverageNote : '')
const cards = computed(() => report.value ? [
  { key: 'total', label: copy.value.totalSpecimens, value: report.value.summary.specimens_total },
  { key: 'shipments', label: copy.value.totalShipments, value: report.value.summary.shipments_total },
  { key: 'nbs', label: copy.value.nbs, value: report.value.summary.nbs_total },
  { key: 'phc', label: copy.value.phc, value: report.value.summary.phc_total },
  { key: 'quarantine', label: copy.value.quarantined, value: report.value.summary.quarantined_total, tone: 'text-amber-700' },
  { key: 'missing', label: copy.value.missing, value: report.value.summary.missing_total, tone: 'text-red-700' },
  { key: 'rejected', label: copy.value.rejected, value: report.value.summary.rejected_total, tone: 'text-red-700' },
  { key: 'exceptions', label: copy.value.exceptionShipments, value: report.value.summary.exception_shipments_total, tone: 'text-orange-700' },
] : [])
function localDate(date) {
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 10)
}
function statusLabel(status) { return copy.value.statuses[status] || status }
function shipmentLabel(status) { return copy.value.shipments[status] || status }
function programLabel(program) { return copy.value.programs[program] || program }
async function load() {
  loading.value = true
  error.value = ''
  try {
    const response = await blsApi.reportSummary({ start_date: localDate(start), end_date: localDate(end) })
    report.value = response.data
  } catch (exception) {
    error.value = exception.apiMessage || copy.value.loadError
  } finally {
    loading.value = false
  }
}
onMounted(load)
</script>
