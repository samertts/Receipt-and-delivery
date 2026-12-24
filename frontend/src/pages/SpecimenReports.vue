<template>
<main :dir="direction()" class="space-y-5">
 <header><h1 class="text-2xl font-bold">{{ t('reports.title') }}</h1><p class="text-sm text-slate-500">{{ t('reports.subtitle') }}</p></header>
 <form @submit.prevent="load" class="grid gap-3 rounded-xl border bg-white p-4 sm:grid-cols-3">
  <label class="text-sm">{{ t('reports.start') }}<input v-model="filters.start_date" type="date" class="mt-1 w-full rounded border p-2"/></label>
  <label class="text-sm">{{ t('reports.end') }}<input v-model="filters.end_date" type="date" class="mt-1 w-full rounded border p-2"/></label>
  <label class="text-sm">{{ t('reports.organization') }}<select v-model="filters.organization_id" class="mt-1 w-full rounded border p-2"><option value="" >{{ t('reports.allOrganizations') }}</option><option v-for="o in organizations" :key="o.id" :value="o.id">{{o.name}} — {{o.code}}</option></select></label>
  <div class="flex items-end"><button :disabled="loading" class="w-full rounded bg-blue-700 px-4 py-2 text-white" >{{ t('reports.apply') }}</button></div>
 </form>
 <p v-if="error" class="rounded bg-red-50 p-3 text-sm text-red-700">{{error}}</p>
 <section v-if="report" class="space-y-4">
  <div class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
   <article v-for="card in cards" :key="card.key" class="rounded-xl border bg-white p-4"><p class="text-xs text-slate-500">{{card.label}}</p><p class="mt-2 text-3xl font-bold tabular-nums">{{card.value}}</p></article>
  </div>
  <div class="grid gap-4 lg:grid-cols-2">
   <section class="rounded-xl border bg-white p-4"><h2 class="mb-3 font-semibold">{{ t('reports.statuses') }}</h2><div v-for="(count,key) in report.specimens_by_status" :key="key" class="flex justify-between border-t py-2 text-sm"><span>{{statusLabel(key)}}</span><b>{{count}}</b></div></section>
   <section class="rounded-xl border bg-white p-4"><h2 class="mb-3 font-semibold">{{ t('reports.programs') }}</h2><div v-for="(count,key) in report.specimens_by_program" :key="key" class="flex justify-between border-t py-2 text-sm"><span>{{programLabel(key)}}</span><b>{{count}}</b></div></section>
   <section class="rounded-xl border bg-white p-4"><h2 class="mb-3 font-semibold">{{ t('reports.types') }}</h2><div v-for="item in report.specimens_by_type" :key="item.code" class="flex justify-between border-t py-2 text-sm"><span>{{item.code}}</span><b>{{item.count}}</b></div><p v-if="!report.specimens_by_type.length" class="text-sm text-slate-400">{{ t('reports.noData') }}</p></section>
   <section class="rounded-xl border bg-white p-4"><h2 class="mb-3 font-semibold">{{ t('reports.shipments') }}</h2><div v-for="(count,key) in report.shipments_by_status" :key="key" class="flex justify-between border-t py-2 text-sm"><span>{{shipmentLabel(key)}}</span><b>{{count}}</b></div><p v-if="!Object.keys(report.shipments_by_status).length" class="text-sm text-slate-400">{{ t('reports.noShipments') }}</p></section>
  </div>
  <p v-if="nbsCoverageNote" class="rounded-lg bg-slate-50 p-3 text-xs text-slate-600">{{ nbsCoverageNote }}</p>
 </section>
</main></template>
<script setup>
import {computed,onMounted,reactive,ref} from 'vue'
import {blsApi,organizationsApi} from '../api'
import {useBlsLocale} from '../composables/useBlsLocale'
const {t,direction}=useBlsLocale()
const localNow=new Date(),today=new Date(localNow.getTime()-localNow.getTimezoneOffset()*60000).toISOString().slice(0,10)
const filters=reactive({start_date:today,end_date:today,organization_id:''})
const report=ref(null),organizations=ref([]),loading=ref(false),error=ref('')
const nbsCoverageNote=computed(()=>report.value?.summary?.nbs_coverage_note?t('reports.nbsCoverageNote'):'')
const cards=computed(()=>report.value?[
 {key:'specimens',label:t('reports.specimensTotal'),value:report.value.summary.specimens_total},
 {key:'shipments',label:t('reports.shipmentsTotal'),value:report.value.summary.shipments_total},
 {key:'nbs',label:t('reports.nbs'),value:report.value.summary.nbs_total},
 {key:'phc',label:t('reports.phc'),value:report.value.summary.phc_total},
 {key:'quarantine',label:t('reports.quarantine'),value:report.value.summary.quarantined_total},
 {key:'missing',label:t('reports.missing'),value:report.value.summary.missing_total},
 {key:'rejected',label:t('reports.rejected'),value:report.value.summary.rejected_total},
 {key:'exceptions',label:t('reports.exceptions'),value:report.value.summary.exception_shipments_total},
]:[])
function statusLabel(s){return ({collected:t('reports.collected'),ready_for_dispatch:t('reports.ready'),in_transit:t('reports.inTransit'),received:t('reports.received'),accepted:t('reports.accepted'),quarantined:t('reports.quarantined'),rejected:t('reports.rejected'),missing:t('reports.missing'),processing:t('reports.processing'),completed:t('reports.completed')})[s]||s}
function programLabel(s){return ({NBS:t('reports.nbsProgram'),PHC:t('reports.phcProgram'),CDS:t('reports.cds')})[s]||s}
function shipmentLabel(s){return ({dispatched:t('reports.dispatched'),partially_received:t('reports.partial'),received:t('reports.received'),exception:t('reports.exception')})[s]||s}
async function load(){loading.value=true;error.value='';try{const r=await blsApi.reportSummary({...filters,organization_id:filters.organization_id||undefined});report.value=r.data}catch(e){error.value=e.apiMessage||t('reports.loadFailed')}finally{loading.value=false}}
async function loadOrganizations(){const first=(await organizationsApi.list({page:1,limit:100,active_only:true})).data;const rows=first?.items||[];const pages=Math.ceil((first?.total||rows.length)/100);for(let page=2;page<=pages;page++){const next=await organizationsApi.list({page,limit:100,active_only:true});rows.push(...(next.data?.items||[]))}organizations.value=rows}
onMounted(async()=>{try{await loadOrganizations()}catch(e){error.value=e.apiMessage||t('reports.organizationsFailed')}await load()})
</script>
