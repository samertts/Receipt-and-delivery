<template>
<main dir="rtl" class="space-y-5">
 <header><h1 class="text-2xl font-bold">تقارير العينات المختبرية</h1><p class="text-sm text-slate-500">مؤشرات مجمعة حسب الفترة والمؤسسة بتوقيت العراق، دون عرض معرفات المرضى.</p></header>
 <form @submit.prevent="load" class="grid gap-3 rounded-xl border bg-white p-4 sm:grid-cols-3">
  <label class="text-sm">من تاريخ<input v-model="filters.start_date" type="date" class="mt-1 w-full rounded border p-2"/></label>
  <label class="text-sm">إلى تاريخ<input v-model="filters.end_date" type="date" class="mt-1 w-full rounded border p-2"/></label>
  <label class="text-sm">المؤسسة أو القطاع<select v-model="filters.organization_id" class="mt-1 w-full rounded border p-2"><option value="">جميع المؤسسات ضمن صلاحيتك</option><option v-for="o in organizations" :key="o.id" :value="o.id">{{o.name}} — {{o.code}}</option></select></label>
  <div class="flex items-end"><button :disabled="loading" class="w-full rounded bg-blue-700 px-4 py-2 text-white">تطبيق الفلاتر</button></div>
 </form>
 <p v-if="error" class="rounded bg-red-50 p-3 text-sm text-red-700">{{error}}</p>
 <section v-if="report" class="space-y-4">
  <div class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
   <article v-for="card in cards" :key="card.key" class="rounded-xl border bg-white p-4"><p class="text-xs text-slate-500">{{card.label}}</p><p class="mt-2 text-3xl font-bold tabular-nums">{{card.value}}</p></article>
  </div>
  <div class="grid gap-4 lg:grid-cols-2">
   <section class="rounded-xl border bg-white p-4"><h2 class="mb-3 font-semibold">حالة العينات</h2><div v-for="(count,key) in report.specimens_by_status" :key="key" class="flex justify-between border-t py-2 text-sm"><span>{{statusLabel(key)}}</span><b>{{count}}</b></div></section>
   <section class="rounded-xl border bg-white p-4"><h2 class="mb-3 font-semibold">حسب البرنامج</h2><div v-for="(count,key) in report.specimens_by_program" :key="key" class="flex justify-between border-t py-2 text-sm"><span>{{programLabel(key)}}</span><b>{{count}}</b></div></section>
   <section class="rounded-xl border bg-white p-4"><h2 class="mb-3 font-semibold">حسب نوع العينة</h2><div v-for="item in report.specimens_by_type" :key="item.code" class="flex justify-between border-t py-2 text-sm"><span>{{item.code}}</span><b>{{item.count}}</b></div><p v-if="!report.specimens_by_type.length" class="text-sm text-slate-400">لا توجد بيانات.</p></section>
   <section class="rounded-xl border bg-white p-4"><h2 class="mb-3 font-semibold">حالة الشحنات</h2><div v-for="(count,key) in report.shipments_by_status" :key="key" class="flex justify-between border-t py-2 text-sm"><span>{{shipmentLabel(key)}}</span><b>{{count}}</b></div><p v-if="!Object.keys(report.shipments_by_status).length" class="text-sm text-slate-400">لا توجد شحنات.</p></section>
  </div>
  <p class="rounded-lg bg-slate-50 p-3 text-xs text-slate-600">{{report.summary.nbs_coverage_note}}</p>
 </section>
</main></template>
<script setup>
import {computed,onMounted,reactive,ref} from 'vue'
import {blsApi,organizationsApi} from '../api'
const localNow=new Date(),today=new Date(localNow.getTime()-localNow.getTimezoneOffset()*60000).toISOString().slice(0,10)
const filters=reactive({start_date:today,end_date:today,organization_id:''})
const report=ref(null),organizations=ref([]),loading=ref(false),error=ref('')
const cards=computed(()=>report.value?[
 {key:'specimens',label:'إجمالي العينات',value:report.value.summary.specimens_total},
 {key:'shipments',label:'إجمالي الشحنات',value:report.value.summary.shipments_total},
 {key:'nbs',label:'عينات غربلة المواليد',value:report.value.summary.nbs_total},
 {key:'phc',label:'عينات الرعاية الأولية',value:report.value.summary.phc_total},
 {key:'quarantine',label:'عينات بالحجر',value:report.value.summary.quarantined_total},
 {key:'missing',label:'عينات مفقودة',value:report.value.summary.missing_total},
 {key:'rejected',label:'عينات مرفوضة',value:report.value.summary.rejected_total},
 {key:'exceptions',label:'شحنات استثنائية',value:report.value.summary.exception_shipments_total},
]:[])
function statusLabel(s){return ({collected:'مجمعة',ready_for_dispatch:'جاهزة للإرسال',in_transit:'قيد النقل',received:'مستلمة',accepted:'مقبولة',quarantined:'بالحجر',rejected:'مرفوضة',missing:'مفقودة',processing:'قيد الفحص',completed:'مكتملة'})[s]||s}
function programLabel(s){return ({NBS:'غربلة حديثي الولادة',PHC:'الرعاية الصحية الأولية',CDS:'الترصد الوبائي'})[s]||s}
function shipmentLabel(s){return ({dispatched:'مرسلة',partially_received:'استلام جزئي',received:'مستلمة',exception:'استثناء'})[s]||s}
async function load(){loading.value=true;error.value='';try{const r=await blsApi.reportSummary({...filters,organization_id:filters.organization_id||undefined});report.value=r.data}catch(e){error.value=e.apiMessage||'تعذر تحميل التقرير'}finally{loading.value=false}}
async function loadOrganizations(){const first=(await organizationsApi.list({page:1,limit:100,active_only:true})).data;const rows=first?.items||[];const pages=Math.ceil((first?.total||rows.length)/100);for(let page=2;page<=pages;page++){const next=await organizationsApi.list({page,limit:100,active_only:true});rows.push(...(next.data?.items||[]))}organizations.value=rows}
onMounted(async()=>{try{await loadOrganizations()}catch(e){error.value=e.apiMessage||'تعذر تحميل المؤسسات'}await load()})
</script>
