<template>
  <main dir="rtl" class="space-y-5">
    <header class="flex flex-wrap items-center justify-between gap-3">
      <div><h1 class="text-2xl font-bold text-slate-900">لوحة القيادة المختبرية</h1><p class="mt-1 text-sm text-slate-500">مؤشرات تشغيل العينات والشحنات ضمن نطاق صلاحيات حسابك.</p></div>
      <div class="flex items-center gap-2"><span class="text-xs text-slate-500">آخر 30 يوماً</span><button @click="load" :disabled="loading" class="rounded-lg border px-3 py-2 text-sm">تحديث البيانات</button></div>
    </header>
    <p v-if="error" role="alert" class="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">{{error}}</p>
    <section v-if="loading&&!report" class="grid grid-cols-2 gap-2 sm:grid-cols-2 sm:gap-3 xl:grid-cols-4"><div v-for="n in 8" :key="n" class="h-24 animate-pulse rounded-xl border bg-slate-100"/></section>
    <template v-if="report">
      <section class="grid grid-cols-2 gap-2 sm:grid-cols-2 sm:gap-3 xl:grid-cols-4">
        <article v-for="card in cards" :key="card.key" class="min-w-0 rounded-xl border border-slate-200 bg-white p-3 sm:p-4"><p class="text-xs leading-5 text-slate-500">{{card.label}}</p><p class="mt-2 text-2xl font-bold tabular-nums sm:text-3xl" :class="card.tone||'text-slate-900'">{{card.value}}</p></article>
      </section>
      <section class="grid gap-4 lg:grid-cols-2">
        <article class="rounded-xl border bg-white p-4"><div class="mb-3 flex items-center justify-between"><h2 class="font-semibold">توزيع حالات العينات</h2><router-link to="/specimens" class="text-xs text-blue-700 underline">فتح العينات</router-link></div><div v-for="(count,key) in report.specimens_by_status" :key="key" class="flex items-center justify-between border-t py-2 text-sm"><span>{{statusLabel(key)}}</span><b class="tabular-nums">{{count}}</b></div><p v-if="!Object.keys(report.specimens_by_status||{}).length" class="py-4 text-sm text-slate-400">لا توجد بيانات ضمن الفترة.</p></article>
        <article class="rounded-xl border bg-white p-4"><div class="mb-3 flex items-center justify-between"><h2 class="font-semibold">حالة الشحنات</h2><router-link to="/specimens" class="text-xs text-blue-700 underline">إدارة الشحنات</router-link></div><div v-for="(count,key) in report.shipments_by_status" :key="key" class="flex items-center justify-between border-t py-2 text-sm"><span>{{shipmentLabel(key)}}</span><b class="tabular-nums">{{count}}</b></div><p v-if="!Object.keys(report.shipments_by_status||{}).length" class="py-4 text-sm text-slate-400">لا توجد شحنات ضمن الفترة.</p></article>
        <article class="rounded-xl border bg-white p-4"><h2 class="mb-3 font-semibold">حسب البرنامج</h2><div v-for="(count,key) in report.specimens_by_program" :key="key" class="flex justify-between border-t py-2 text-sm"><span>{{programLabel(key)}}</span><b>{{count}}</b></div></article>
        <article class="rounded-xl border bg-white p-4"><h2 class="mb-3 font-semibold">حسب نوع العينة</h2><div v-for="item in report.specimens_by_type" :key="item.code" class="flex justify-between border-t py-2 text-sm"><span>{{item.code}}</span><b>{{item.count}}</b></div><p v-if="!report.specimens_by_type?.length" class="py-4 text-sm text-slate-400">لا توجد بيانات.</p></article>
      </section>
      <section class="rounded-xl border border-slate-200 bg-white p-4"><h2 class="mb-2 font-semibold">تنبيهات تشغيلية</h2><div class="grid gap-2 sm:grid-cols-3"><div class="rounded-lg bg-amber-50 p-3"><p class="text-xs text-amber-800">عينات بالحجر</p><b class="text-xl text-amber-900">{{report.summary.quarantined_total}}</b></div><div class="rounded-lg bg-red-50 p-3"><p class="text-xs text-red-800">عينات مفقودة</p><b class="text-xl text-red-900">{{report.summary.missing_total}}</b></div><div class="rounded-lg bg-orange-50 p-3"><p class="text-xs text-orange-800">شحنات استثنائية</p><b class="text-xl text-orange-900">{{report.summary.exception_shipments_total}}</b></div></div><p class="mt-3 text-xs text-slate-500">{{report.summary.nbs_coverage_note}}</p></section>
      <nav class="flex flex-wrap gap-2"><router-link to="/specimens" class="rounded-lg bg-blue-700 px-4 py-2 text-sm text-white">العينات والشحنات</router-link><router-link to="/specimen-reports" class="rounded-lg border px-4 py-2 text-sm">التقارير التفصيلية</router-link><router-link v-if="auth.hasPermission('view_users')" to="/users" class="rounded-lg border px-4 py-2 text-sm">إدارة الحسابات</router-link><router-link v-if="auth.hasPermission('view_organizations')" to="/organizations" class="rounded-lg border px-4 py-2 text-sm">المؤسسات</router-link></nav>
    </template>
  </main>
</template>
<script setup>
import { computed,onMounted,ref } from 'vue'
import { blsApi } from '../api'
import { useAuthStore } from '../stores/auth'
const auth=useAuthStore(),report=ref(null),loading=ref(false),error=ref('')
const end=new Date(),start=new Date(end);start.setDate(start.getDate()-29)
function localDate(d){return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,10)}
const cards=computed(()=>report.value?[
 {key:'total',label:'إجمالي العينات',value:report.value.summary.specimens_total},
 {key:'shipments',label:'إجمالي الشحنات',value:report.value.summary.shipments_total},
 {key:'nbs',label:'غربلة حديثي الولادة',value:report.value.summary.nbs_total},
 {key:'phc',label:'فحوصات الرعاية الأولية',value:report.value.summary.phc_total},
 {key:'quarantine',label:'عينات بالحجر',value:report.value.summary.quarantined_total,tone:'text-amber-700'},
 {key:'missing',label:'عينات مفقودة',value:report.value.summary.missing_total,tone:'text-red-700'},
 {key:'rejected',label:'عينات مرفوضة',value:report.value.summary.rejected_total,tone:'text-red-700'},
 {key:'exceptions',label:'شحنات استثنائية',value:report.value.summary.exception_shipments_total,tone:'text-orange-700'},
]:[])
function statusLabel(s){return ({collected:'مجمعة',ready_for_dispatch:'جاهزة للإرسال',in_transit:'قيد النقل',received:'مستلمة',accepted:'مقبولة',quarantined:'بالحجر',rejected:'مرفوضة',missing:'مفقودة',processing:'قيد الفحص',completed:'مكتملة'})[s]||s}
function shipmentLabel(s){return ({dispatched:'مرسلة',partially_received:'استلام جزئي',received:'مستلمة',exception:'استثناء'})[s]||s}
function programLabel(s){return ({NBS:'غربلة حديثي الولادة',PHC:'الرعاية الصحية الأولية',CDS:'الترصد الوبائي'})[s]||s}
async function load(){loading.value=true;error.value='';try{const r=await blsApi.reportSummary({start_date:localDate(start),end_date:localDate(end)});report.value=r.data}catch(e){error.value=e.apiMessage||'تعذر تحميل مؤشرات لوحة القيادة'}finally{loading.value=false}}
onMounted(load)
</script>
