<template>
<main dir="rtl" class="space-y-5"><header class="flex justify-between items-center gap-3"><div><h1 class="text-2xl font-bold">المؤسسات والمراكز</h1><p class="text-sm text-slate-500">إدارة المؤسسات والقطاعات والمراكز والمختبرات.</p></div><button v-if="canManage" @click="show=!show" class="rounded bg-blue-700 px-4 py-2 text-white">{{show?'إغلاق':'إضافة مؤسسة'}}</button></header><p v-if="error" class="rounded bg-red-50 p-3 text-sm text-red-700">{{error}}</p><p v-if="notice" class="rounded bg-emerald-50 p-3 text-sm text-emerald-700">{{notice}}</p>
<section v-if="show&&canManage" class="rounded-xl border bg-white p-5"><h2 class="mb-3 font-semibold">إضافة مؤسسة</h2><form @submit.prevent="create" class="grid gap-3 sm:grid-cols-2"><label class="text-sm">الاسم<input v-model.trim="form.name" required class="mt-1 w-full rounded border p-2"/></label><label class="text-sm">الرمز<input v-model.trim="form.code" required dir="ltr" class="mt-1 w-full rounded border p-2"/></label><label class="text-sm">النوع<select v-model="form.org_type" class="mt-1 w-full rounded border p-2"><option value="health_directorate">دائرة صحة</option><option value="department">قسم</option><option value="division">شعبة</option><option value="primary_health_care_sector">قطاع رعاية أولية</option><option value="health_center">مركز صحي</option><option value="laboratory">مختبر</option><option value="public_health_laboratory">مختبر صحة عامة</option><option value="other">أخرى</option></select></label><label class="text-sm">المستوى<select v-model="form.facility_level" class="mt-1 w-full rounded border p-2"><option value="directorate">دائرة</option><option value="department">قسم</option><option value="division">شعبة</option><option value="sector">قطاع</option><option value="primary">مركز صحي</option><option value="laboratory">مختبر</option><option value="other">أخرى</option></select></label><label class="text-sm sm:col-span-2">المؤسسة الأعلى<select v-model="form.parent_organization_id" :required="!auth.isAdmin" class="mt-1 w-full rounded border p-2"><option value="">مؤسسة جذرية — مدير النظام فقط</option><option v-for="o in items" :key="o.id" :value="o.id">{{o.name}} — {{o.code}}</option></select></label><label class="text-sm">المحافظة<input v-model.trim="form.governorate" class="mt-1 w-full rounded border p-2"/></label><label class="text-sm">العنوان<input v-model.trim="form.address" class="mt-1 w-full rounded border p-2"/></label><label class="text-sm">الهاتف<input v-model.trim="form.phone" class="mt-1 w-full rounded border p-2"/></label><label class="text-sm">البريد<input v-model.trim="form.email" type="email" class="mt-1 w-full rounded border p-2"/></label><button class="sm:col-span-2 rounded bg-blue-700 py-2 text-white">حفظ</button></form><p class="mt-3 text-xs text-slate-500">لا تحذف المؤسسات التاريخية؛ تُعطّل مع الاحتفاظ بسجلاتها.</p></section>
<section class="flex flex-wrap items-center gap-2 rounded-xl border bg-white p-3">
<div class="min-w-[220px] flex-1"><input v-model.trim="search" @keydown.enter.prevent="load(1)" placeholder="بحث باسم المؤسسة أو رمزها" class="w-full rounded border p-2 text-sm"/></div>
<button @click="load(1)" class="rounded border px-4 py-2 text-sm">بحث</button>
<span class="text-xs text-slate-500">المؤسسات: {{totalItems}} — الصفحة {{currentPage}} من {{pageCount}}</span>
<button :disabled="currentPage<=1" @click="load(currentPage-1)" class="rounded border px-3 py-2 text-sm disabled:opacity-40">السابق</button>
<button :disabled="currentPage>=pageCount" @click="load(currentPage+1)" class="rounded border px-3 py-2 text-sm disabled:opacity-40">التالي</button>
</section>
<section class="overflow-x-auto rounded-xl border bg-white"><table class="w-full min-w-[700px] text-right text-sm"><thead class="bg-slate-50"><tr><th class="p-3">المؤسسة</th><th class="p-3">الشعار الرسمي</th><th class="p-3">الرمز</th><th class="p-3">النوع</th><th class="p-3">الأعلى</th><th class="p-3">المسؤول الحالي</th><th class="p-3">الحالة</th><th v-if="canManage" class="p-3">الإجراء</th></tr></thead><tbody><tr v-for="o in items" :key="o.id" class="border-t"><td class="p-3">{{o.name}}</td><td class="p-3"><div class="flex min-w-36 items-center gap-2"><img v-if="logoUrls[o.id]" :src="logoUrls[o.id]" alt="شعار المؤسسة" class="h-10 w-10 rounded border bg-white object-contain p-1"/><span v-else class="text-xs text-slate-400">لا يوجد شعار</span><label v-if="canManage" class="cursor-pointer rounded border px-2 py-1 text-xs text-blue-700 hover:bg-blue-50">{{o.logo_path?"تغيير":"رفع"}}<input type="file" accept="image/png,image/jpeg,image/webp" class="sr-only" @change="uploadLogo($event,o)"/></label></div></td><td class="p-3 font-mono">{{o.code}}</td><td class="p-3">{{o.org_type}}</td><td class="p-3">{{nameOf(o.parent_organization_id)}}</td><td class="p-3"><select v-if="canManage" :value="o.responsible_user_id || ''" class="max-w-48 rounded border p-1" @focus="loadResponsibleOptions(o)" @change="beginResponsibleChange(o,$event.target.value);$event.target.value=o.responsible_user_id || ''"><option value="">إلغاء تحديد المسؤول</option><option v-if="o.responsible_user_id && !staffOptions[o.id]?.some(u=>u.id===o.responsible_user_id)" :value="o.responsible_user_id">المسؤول المسجل</option><option v-for="u in (staffOptions[o.id] || [])" :key="u.id" :value="u.id">{{u.full_name}} — {{u.job_title || u.role}}</option></select><span v-else>{{responsibleName(o.responsible_user_id)}}</span></td><td class="p-3">{{o.status==='active'?'فعالة':'معطلة'}}</td><td v-if="canManage" class="p-3"><div v-if="pendingDeactivate===o.id" class="flex items-center gap-2"><button @click="setStatus(o,'inactive')" :disabled="saving" class="rounded border border-red-300 px-2 py-1 text-xs text-red-700">تأكيد التعطيل</button><button @click="pendingDeactivate=null" class="rounded border px-2 py-1 text-xs">إلغاء</button></div><button v-else-if="o.status==='active'" @click="pendingDeactivate=o.id" class="rounded border border-red-300 px-2 py-1 text-xs text-red-700">تعطيل</button><button v-else @click="setStatus(o,'active')" :disabled="saving" class="rounded border border-emerald-300 px-2 py-1 text-xs text-emerald-700">إعادة تفعيل</button><button @click="openOrderArchive(o)" class="mt-1 rounded border border-slate-300 px-2 py-1 text-xs text-slate-700">الأوامر المرفقة</button></td></tr></tbody></table></section>
<div v-if="responsibleChangeOrg" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-3" @click.self="responsibleChangeOrg=null">
  <section class="w-full max-w-xl rounded-xl bg-white p-5 shadow-xl" dir="rtl">
    <h2 class="mb-2 text-lg font-bold">تغيير مسؤول المؤسسة</h2>
    <p class="mb-4 text-sm text-slate-600">{{responsibleChangeOrg.name}} — يجب ربط التغيير بالأمر الإداري.</p>
    <form class="grid gap-3 sm:grid-cols-2" @submit.prevent="setResponsible">
      <label class="text-sm sm:col-span-2">المسؤول الجديد<select v-model="responsibleChangeForm.user_id" class="mt-1 w-full rounded border p-2"><option value="">إلغاء تحديد المسؤول</option><option v-if="responsibleChangeOrg.responsible_user_id && !staffOptions[responsibleChangeOrg.id]?.some(u=>u.id===responsibleChangeOrg.responsible_user_id)" :value="responsibleChangeOrg.responsible_user_id">المسؤول المسجل</option><option v-for="u in (staffOptions[responsibleChangeOrg.id] || [])" :key="u.id" :value="u.id">{{u.full_name}} — {{u.job_title || u.role}}</option></select></label>
      <label class="text-sm">رقم الأمر الإداري<input v-model.trim="responsibleChangeForm.administrative_order_number" required maxlength="100" class="mt-1 w-full rounded border p-2"/></label>
      <label class="text-sm">تاريخ الأمر<input v-model="responsibleChangeForm.administrative_order_date" type="date" required class="mt-1 w-full rounded border p-2"/></label>
      <label class="text-sm sm:col-span-2">الجهة المصدرة<input v-model.trim="responsibleChangeForm.administrative_issuing_authority" required maxlength="180" class="mt-1 w-full rounded border p-2"/></label>
      <label class="text-sm">تاريخ النفاذ<input v-model="responsibleChangeForm.administrative_effective_date" type="date" class="mt-1 w-full rounded border p-2"/></label>
      <label class="text-sm">مرجع / ملاحظات<input v-model.trim="responsibleChangeForm.administrative_notes" maxlength="2000" class="mt-1 w-full rounded border p-2"/></label>
      <div class="sm:col-span-2 flex justify-end gap-2"><button type="button" class="rounded border px-4 py-2" @click="responsibleChangeOrg=null">إلغاء</button><button :disabled="saving" class="rounded bg-blue-700 px-5 py-2 text-white disabled:opacity-50">{{saving?'جارٍ الحفظ...':'تأكيد التغيير'}}</button></div>
    </form>
  </section>
</div>

<div v-if="orderArchiveOrg" class="fixed inset-0 z-[60] flex items-center justify-center bg-black/40 p-3" @click.self="closeOrderArchive">
  <section class="max-h-[92vh] w-full max-w-2xl overflow-y-auto rounded-xl bg-white p-5 shadow-xl" dir="rtl">
    <div class="mb-3 flex items-center justify-between gap-2"><div><h2 class="text-lg font-bold">أرشيف الأوامر الإدارية</h2><p class="text-sm text-slate-500">{{orderArchiveOrg.name}} — {{orderArchiveDocs.length}} مستند</p></div><button type="button" class="rounded border px-3 py-1" @click="closeOrderArchive">إغلاق</button></div>
    <form v-if="canManage" class="grid gap-3 rounded-lg border bg-slate-50 p-3 sm:grid-cols-2" @submit.prevent="uploadOrderDocument">
      <label class="text-sm">رقم الأمر<input v-model.trim="orderForm.order_number" required maxlength="120" class="mt-1 w-full rounded border p-2"/></label>
      <label class="text-sm">تاريخ الأمر<input v-model="orderForm.order_date" required type="date" class="mt-1 w-full rounded border p-2"/></label>
      <label class="text-sm sm:col-span-2">الجهة المصدرة<input v-model.trim="orderForm.issuing_authority" required maxlength="180" class="mt-1 w-full rounded border p-2"/></label>
      <label class="text-sm">تاريخ النفاذ<input v-model="orderForm.effective_date" type="date" class="mt-1 w-full rounded border p-2"/></label>
      <label class="text-sm">المستند PDF / JPG / PNG<input type="file" required accept="application/pdf,image/jpeg,image/png" @change="orderFile=$event.target.files?.[0]||null" class="mt-1 block w-full text-sm"/></label>
      <label class="text-sm sm:col-span-2">ملاحظات<input v-model.trim="orderForm.notes" maxlength="2000" class="mt-1 w-full rounded border p-2"/></label>
      <div class="sm:col-span-2 flex flex-wrap items-center justify-between gap-2"><span class="text-xs text-slate-500">الحد الأقصى 10MB. الأرشيف خاص ومقيد بالصلاحيات.</span><button :disabled="saving || !orderFile" class="rounded bg-blue-700 px-4 py-2 text-sm text-white disabled:opacity-50">{{saving?'جارٍ الرفع...':'أرشفة الأمر'}}</button></div>
    </form>
    <p v-if="orderArchiveError" role="alert" class="mt-3 rounded bg-red-50 p-2 text-sm text-red-700">{{orderArchiveError}}</p>
    <div v-if="orderArchiveLoading" class="py-6 text-center text-sm text-slate-500">جارٍ تحميل الأرشيف...</div>
    <div v-else class="mt-3 divide-y rounded-lg border">
      <div v-for="doc in orderArchiveDocs" :key="doc.id" class="flex flex-wrap items-center justify-between gap-3 p-3 text-sm">
        <div class="min-w-0"><p class="font-semibold">{{doc.order_number}} — {{doc.issuing_authority}}</p><p class="text-xs text-slate-500">{{doc.order_date}} · {{doc.original_name}} · {{Math.ceil(doc.size_bytes/1024)}} KB</p><p class="break-all text-[11px] text-slate-400">SHA-256: {{doc.sha256_hash}}</p></div>
        <button type="button" @click="downloadOrderDocument(doc)" class="shrink-0 rounded border px-3 py-1.5 text-xs text-blue-700">تنزيل آمن</button>
      </div>
      <p v-if="!orderArchiveDocs.length" class="p-5 text-center text-sm text-slate-400">لا توجد أوامر مؤرشفة لهذه المؤسسة.</p>
    </div>
  </section>
</div>
</main></template>
<script setup>
import {computed,onMounted,onBeforeUnmount,reactive,ref} from 'vue'
import {useAuthStore} from '../stores/auth'
import {organizationsApi,administrativeOrdersApi} from '../api'
const auth=useAuthStore(),items=ref([]),staffOptions=reactive({}),show=ref(false),error=ref(''),notice=ref(''),saving=ref(false),pendingDeactivate=ref(null),logoUrls=reactive({})
const search=ref(''),currentPage=ref(1),totalItems=ref(0),pageSize=50
const responsibleChangeOrg=ref(null)
const orderArchiveOrg=ref(null),orderArchiveDocs=ref([]),orderArchiveLoading=ref(false),orderArchiveError=ref(''),orderFile=ref(null)
const orderForm=reactive({order_number:'',order_date:'',issuing_authority:'',effective_date:'',notes:''})
const responsibleChangeForm=reactive({user_id:'',administrative_order_number:'',administrative_order_date:'',administrative_issuing_authority:'',administrative_effective_date:'',administrative_notes:''})
const pageCount=computed(()=>Math.max(1,Math.ceil(totalItems.value/pageSize)))
const canManage=computed(()=>auth.isAdmin||auth.userRole==='supervisor')
const form=reactive({name:'',code:'',org_type:'health_center',facility_level:'primary',parent_organization_id:'',governorate:'بابل',address:'',phone:'',email:''})
const map=computed(()=>new Map(items.value.map(x=>[x.id,x])))
function nameOf(id){return id?(map.value.get(id)?.name||'—'):'جذر الهيكل'}
function responsibleName(id){return id?'مسؤول مسجل':'غير محدد'}
async function loadResponsibleOptions(org){if(staffOptions[org.id])return;try{const response=await organizationsApi.staffOptions(org.id);staffOptions[org.id]=Array.isArray(response.data)?response.data:(response.data?.items||[])}catch(e){error.value=e.apiMessage||'تعذر تحميل ملاكات المؤسسة'}}
async function openOrderArchive(org){
  orderArchiveOrg.value=org;orderArchiveDocs.value=[];orderArchiveError.value='';orderArchiveLoading.value=true;orderFile.value=null
  Object.assign(orderForm,{order_number:'',order_date:'',issuing_authority:'',effective_date:'',notes:''})
  try{const response=await administrativeOrdersApi.listOrganization(org.id);orderArchiveDocs.value=Array.isArray(response.data)?response.data:(response.data?.items||[])}
  catch(e){orderArchiveError.value=e.apiMessage||'تعذر تحميل أرشيف الأوامر'}
  finally{orderArchiveLoading.value=false}
}
function closeOrderArchive(){orderArchiveOrg.value=null;orderArchiveDocs.value=[];orderFile.value=null;orderArchiveError.value=''}
async function uploadOrderDocument(){
  if(!orderArchiveOrg.value||!orderFile.value)return
  saving.value=true;orderArchiveError.value=''
  try{
    await administrativeOrdersApi.uploadOrganization(orderArchiveOrg.value.id,orderForm,orderFile.value)
    const response=await administrativeOrdersApi.listOrganization(orderArchiveOrg.value.id)
    orderArchiveDocs.value=Array.isArray(response.data)?response.data:(response.data?.items||[])
    Object.assign(orderForm,{order_number:'',order_date:'',issuing_authority:'',effective_date:'',notes:''});orderFile.value=null
    notice.value='تمت أرشفة الأمر الإداري للمؤسسة.'
  }catch(e){orderArchiveError.value=e.apiMessage||'تعذر أرشفة المستند'}
  finally{saving.value=false}
}
async function downloadOrderDocument(doc){
  try{
    const response=await administrativeOrdersApi.download(doc.id)
    const url=URL.createObjectURL(response.data),link=document.createElement('a')
    link.href=url;link.download=doc.original_name||'administrative-order';document.body.appendChild(link);link.click();link.remove()
    window.setTimeout(()=>URL.revokeObjectURL(url),1000)
  }catch(e){orderArchiveError.value=e.apiMessage||'تعذر تنزيل المستند أو فشل التحقق من سلامته'}
}
function beginResponsibleChange(org,userId){responsibleChangeOrg.value=org;Object.assign(responsibleChangeForm,{user_id:userId,administrative_order_number:'',administrative_order_date:'',administrative_issuing_authority:'',administrative_effective_date:'',administrative_notes:''})}
async function setResponsible(){const org=responsibleChangeOrg.value;if(!org)return;saving.value=true;error.value='';try{await organizationsApi.update(org.id,{responsible_user_id:responsibleChangeForm.user_id,...responsibleChangeForm,administrative_order_number:responsibleChangeForm.administrative_order_number,administrative_order_date:responsibleChangeForm.administrative_order_date,administrative_issuing_authority:responsibleChangeForm.administrative_issuing_authority,administrative_effective_date:responsibleChangeForm.administrative_effective_date||null,administrative_notes:responsibleChangeForm.administrative_notes});responsibleChangeOrg.value=null;notice.value='تم تسجيل تغيير مسؤول '+org.name+' وربطه بالأمر الإداري';await load(currentPage.value)}catch(e){error.value=e.apiMessage||'تعذر تغيير مسؤول المؤسسة'}finally{saving.value=false}}
async function load(page=1){const response=await organizationsApi.list({page,limit:pageSize,q:search.value.trim()});const rows=Array.isArray(response.data)?response.data:(response.data?.items||[]);items.value=rows;totalItems.value=Number(response.meta?.total??response.data?.total??rows.length);currentPage.value=page;await Promise.all(rows.filter(o=>o.logo_path).map(async o=>{try{const image=await organizationsApi.logo(o.id);if(logoUrls[o.id])URL.revokeObjectURL(logoUrls[o.id]);logoUrls[o.id]=URL.createObjectURL(image.data)}catch{delete logoUrls[o.id]}}))}
async function setStatus(o,status){saving.value=true;error.value='';try{await organizationsApi.update(o.id,{status});pendingDeactivate.value=null;notice.value=status==='inactive'?'تم تعطيل المؤسسة مع الاحتفاظ بسجلاتها.':'تمت إعادة تفعيل المؤسسة.';await load(currentPage.value)}catch(e){error.value=e.apiMessage||'تعذر تحديث حالة المؤسسة'}finally{saving.value=false}}
async function uploadLogo(event,o){const file=event.target.files?.[0];event.target.value='';if(!file)return;if(!['image/png','image/jpeg','image/webp'].includes(file.type)){error.value='اختر صورة PNG أو JPEG أو WEBP فقط';return}if(file.size>2*1024*1024){error.value='حجم الشعار يجب ألا يتجاوز 2 ميغابايت';return}saving.value=true;error.value='';try{await organizationsApi.uploadLogo(o.id,file);notice.value='تم حفظ شعار '+o.name+' بنجاح';await load(currentPage.value)}catch(e){error.value=e.apiMessage||'تعذر رفع شعار المؤسسة'}finally{saving.value=false}}
async function create(){saving.value=true;error.value='';try{await organizationsApi.create({...form,parent_organization_id:form.parent_organization_id||null});notice.value='تمت إضافة المؤسسة';Object.assign(form,{name:'',code:'',org_type:'health_center',facility_level:'primary',parent_organization_id:'',governorate:'بابل',address:'',phone:'',email:''});search.value='';await load(1)}catch(e){error.value=e.apiMessage||'تعذر إضافة المؤسسة'}finally{saving.value=false}}
onMounted(()=>load().catch(e=>error.value=e.apiMessage||'تعذر تحميل المؤسسات'))
onBeforeUnmount(()=>Object.values(logoUrls).forEach(url=>URL.revokeObjectURL(url)))
</script>
