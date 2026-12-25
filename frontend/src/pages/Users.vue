<template>
  <main dir="rtl" class="space-y-5">
    <header class="flex flex-wrap items-center justify-between gap-3">
      <div><h1 class="text-2xl font-bold text-slate-900">إدارة المستخدمين والحسابات</h1><p class="mt-1 text-sm text-slate-500">إنشاء حسابات الموظفين وربطها بالمؤسسات وإدارة الأدوار وحالة الحساب.</p></div>
      <button v-if="canManage" class="rounded-lg bg-blue-700 px-4 py-2 text-sm font-medium text-white disabled:opacity-50" @click="showCreate=!showCreate">{{showCreate?'إغلاق':'إنشاء حساب'}}</button>
    </header>
    <div v-if="error" role="alert" class="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">{{error}}</div>
    <div v-if="notice" role="status" class="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-700">{{notice}}</div>

    <section v-if="showCreate && canManage" class="rounded-xl border border-slate-200 bg-white p-5">
      <h2 class="mb-4 font-semibold">حساب موظف جديد</h2>
      <form class="grid gap-3 sm:grid-cols-2" @submit.prevent="createUser">
        <label class="text-sm">اسم المستخدم<input v-model.trim="form.username" required minlength="3" maxlength="80" autocomplete="off" class="mt-1 w-full rounded-lg border p-2" /></label>
        <label class="text-sm">الاسم الكامل<input v-model.trim="form.full_name" required maxlength="180" class="mt-1 w-full rounded-lg border p-2" /></label>
        <label class="text-sm">الرقم الوظيفي<input v-model.trim="form.employee_code" maxlength="80" class="mt-1 w-full rounded-lg border p-2" /></label>
        <label class="text-sm">العنوان الوظيفي<input v-model.trim="form.job_title" maxlength="180" placeholder="مثال: مسؤول مختبر / معاون مختبر" class="mt-1 w-full rounded-lg border p-2" /></label>
        <label class="text-sm">الدرجة / المرحلة<input v-model.trim="form.grade" maxlength="40" placeholder="مثال: الدرجة السابعة / المرحلة 3" class="mt-1 w-full rounded-lg border p-2" /></label>
        <label class="text-sm">كلمة المرور المؤقتة<input v-model="form.password" required type="password" minlength="8" maxlength="128" autocomplete="new-password" class="mt-1 w-full rounded-lg border p-2" /><span class="text-xs text-slate-500">يجب أن تحتوي على حرف كبير وصغير ورقم ورمز خاص.</span></label>
        <label class="text-sm">الدور الوظيفي<select v-model="form.role" class="mt-1 w-full rounded-lg border p-2"><option value="user">موظف تشغيل</option><option v-if="auth.isAdmin" value="supervisor">مشرف قطاع / مختبر</option><option value="auditor">مدقق</option><option v-if="auth.isAdmin" value="admin">مدير نظام</option></select></label>
        <div class="sm:col-span-2 flex flex-wrap items-end gap-2"><label class="min-w-[220px] flex-1 text-sm">البحث عن المؤسسة<input v-model.trim="organizationSearch" @keydown.enter.prevent="loadOrganizations" placeholder="اسم المؤسسة أو رمزها" class="mt-1 w-full rounded-lg border p-2"/></label><button type="button" @click="loadOrganizations" class="rounded-lg border px-4 py-2 text-sm">بحث</button></div>
        <label class="text-sm sm:col-span-2">المؤسسة / المركز الصحي<select v-model="form.organization_id" :required="form.role!=='admin'" class="mt-1 w-full rounded-lg border p-2"><option value="">اختر المؤسسة المرتبط بها الحساب</option><option v-for="o in organizations" :key="o.id" :value="o.id">{{o.name}} — {{o.code}}</option></select><span class="text-xs text-slate-500">تظهر المؤسسات النشطة ضمن نطاق صلاحياتك فقط. استخدم البحث للوصول إلى مؤسسة غير ظاهرة في أول النتائج.</span></label>
        <div class="sm:col-span-2 flex flex-wrap items-center gap-2"><button :disabled="saving" class="rounded-lg bg-blue-700 px-5 py-2 text-sm text-white disabled:opacity-50">{{saving?'جارٍ الحفظ...':'إنشاء الحساب'}}</button><span class="text-xs text-slate-500">لا يتم إرسال كلمة المرور إلى أي مستخدم آخر أو إظهارها بعد الإنشاء.</span></div>
      </form>
    </section>

    <section v-if="canManage" class="rounded-xl border border-slate-200 bg-white p-4">
      <details>
        <summary class="cursor-pointer font-semibold text-slate-800">مساعد استيراد ملاكات المختبرات من Excel</summary>
        <p class="mt-2 text-sm text-slate-600">يحلل عناوين الأعمدة محلياً ويقترح مطابقتها. لا ينشئ حسابات ولا يفعّل أي موظف. الحد الحالي 5 ميغابايت و20 ألف سجل لكل ملف.</p>
        <form class="mt-3 flex flex-wrap items-center gap-2" @submit.prevent="analyzeStaffFile">
          <input type="file" accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" @change="selectStaffFile" class="min-w-0 flex-1 text-sm"/>
          <button type="submit" :disabled="!staffFile || analyzingImport" class="rounded-lg bg-slate-800 px-4 py-2 text-sm text-white disabled:opacity-50">{{analyzingImport?'جارٍ التحليل...':'تحليل الملف'}}</button>
        </form>
        <div v-if="importAnalysis" class="mt-4 space-y-3">
          <div class="flex flex-wrap gap-3 text-sm"><span>ورقة العمل: <b>{{importAnalysis.sheet_name}}</b></span><span>صف العناوين: <b>{{importAnalysis.header_row}}</b></span><span>عدد السجلات: <b>{{importAnalysis.data_rows}}</b></span></div>
          <div class="overflow-x-auto rounded-lg border">
            <table class="w-full min-w-[620px] text-right text-sm">
              <thead class="bg-slate-50"><tr><th class="p-2">عمود Excel</th><th class="p-2">الحقل المقترح</th><th class="p-2">الثقة</th><th class="p-2">الحالة</th></tr></thead>
              <tbody><tr v-for="column in importAnalysis.mapping.columns" :key="column.column_index" class="border-t"><td class="p-2">{{column.source_header || 'عمود فارغ'}}</td><td class="p-2">{{staffFieldLabel(column.suggested_field)}}</td><td class="p-2 font-mono">{{Math.round(column.confidence*100)}}%</td><td class="p-2">{{staffMappingStatus(column.status)}}</td></tr></tbody>
            </table>
          </div>
          <p v-if="importAnalysis.mapping.missing_required_fields.length" class="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">حقول أساسية تحتاج إلى مطابقة يدوية: {{importAnalysis.mapping.missing_required_fields.map(staffFieldLabel).join('، ')}}</p>
          <p v-else class="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">تم التعرف على الحقول الأساسية مبدئياً؛ يجب مراجعة المطابقة قبل أي استيراد.</p>
          <p class="text-xs text-slate-500">لم تُعرض بيانات الموظفين في نتيجة التحليل ولم تُنشأ حسابات. الاستيراد والتفعيل والموافقة الإدارية مراحل منفصلة ستُفعّل بعد اعتماد دورة التحقق.</p>
        </div>
      </details>
    </section>

    <section class="flex flex-wrap gap-2 rounded-xl border border-slate-200 bg-white p-3">
      <input v-model.trim="search" @keydown.enter.prevent="loadUsers(1)" placeholder="بحث باسم المستخدم أو الاسم الكامل" class="min-w-[220px] flex-1 rounded-lg border p-2 text-sm" />
      <button @click="loadUsers(1)" class="rounded-lg border px-4 py-2 text-sm">بحث</button>
      <select v-model="roleFilter" @change="loadUsers(1)" class="rounded-lg border p-2 text-sm"><option value="">كل الأدوار</option><option value="admin">مدير نظام</option><option value="supervisor">مشرف</option><option value="user">موظف</option><option value="auditor">مدقق</option></select>
      <select v-model="statusFilter" @change="loadUsers(1)" class="rounded-lg border p-2 text-sm"><option value="">كل الحالات</option><option value="active">فعال</option><option value="inactive">معطل</option></select>
      <button @click="loadUsers" class="rounded-lg border px-4 py-2 text-sm">تحديث</button>
    </section>

    <section class="overflow-x-auto rounded-xl border border-slate-200 bg-white">
      <table class="w-full min-w-[850px] text-right text-sm">
        <thead class="bg-slate-50 text-slate-600"><tr><th class="p-3">المستخدم</th><th class="p-3">الرقم الوظيفي</th><th class="p-3">اسم الدخول</th><th class="p-3">الدور</th><th class="p-3">المؤسسة</th><th class="p-3">العنوان الوظيفي</th><th class="p-3">الدرجة</th><th class="p-3">الحالة الوظيفية</th><th class="p-3">حالة الحساب</th><th v-if="canManage" class="p-3">إجراءات الإدارة</th></tr></thead>
        <tbody>
          <tr v-for="u in filteredUsers" :key="u.id" class="border-t border-slate-100">
            <td class="p-3 font-medium">{{u.full_name}}</td><td class="p-3"><input v-if="canManage" :value="u.employee_code || ''" maxlength="80" class="w-28 rounded border p-1" @change="changeUser(u,{employee_code:$event.target.value})"/><span v-else>{{u.employee_code || '—'}}</span></td><td class="p-3 font-mono">{{u.username}}</td>
            <td class="p-3"><select v-if="canManage && u.id!==auth.user?.id && (auth.isAdmin || ['user','auditor'].includes(u.role))" :value="u.role" class="rounded border p-1" @change="changeUser(u,{role:$event.target.value})"><option value="user">موظف</option><option v-if="auth.isAdmin" value="supervisor">مشرف</option><option value="auditor">مدقق</option><option v-if="auth.isAdmin" value="admin">مدير نظام</option></select><span v-else>{{roleLabel(u.role)}}</span></td>
            <td class="p-3">{{organizationName(u.organization_id)}}</td>
            <td class="p-3">{{u.job_title || '—'}}</td>
            <td class="p-3">{{u.grade || '—'}}</td>
            <td class="p-3">{{employmentStatusLabel(u.employment_status)}}</td>
            <td class="p-3"><span :class="u.status==='active'?'text-emerald-700':'text-red-700'">{{u.status==='active'?'فعال':'معطل'}}</span></td>
            <td v-if="canManage" class="p-3 space-y-1">
              <button v-if="u.id!==auth.user?.id && (auth.isAdmin || ['user','auditor'].includes(u.role))" @click="openStaffChange(u)" class="block rounded border border-blue-200 px-2 py-1 text-xs text-blue-700">تغيير إداري</button>
              <button @click="openOrderArchive(u)" class="block rounded border border-slate-300 px-2 py-1 text-xs text-slate-700">الأوامر المرفقة</button>
              <button v-if="u.id!==auth.user?.id && (auth.isAdmin || ['user','auditor'].includes(u.role))" @click="changeUser(u,{status:u.status==='active'?'inactive':'active'})" class="block rounded border px-2 py-1 text-xs" :class="u.status==='active'?'border-red-200 text-red-700':'border-emerald-200 text-emerald-700'">{{u.status==='active'?'تعطيل الحساب':'إعادة التفعيل'}}</button>
              <span v-if="u.id===auth.user?.id || (!auth.isAdmin && !['user','auditor'].includes(u.role))" class="text-xs text-slate-400">{{u.id===auth.user?.id?'الحساب الحالي':'إدارة المدير فقط'}}</span>
            </td>
          </tr>
          <tr v-if="!filteredUsers.length"><td :colspan="canManage?10:9" class="p-8 text-center text-slate-400">لا توجد حسابات مطابقة.</td></tr>
        </tbody>
      </table>
    </section>

    <div v-if="staffChangeUser" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-3" @click.self="staffChangeUser=null">
      <section class="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-xl bg-white p-5 shadow-xl" dir="rtl">
        <div class="mb-4 flex items-center justify-between"><h2 class="text-lg font-bold">تسجيل تغيير إداري — {{staffChangeUser.full_name}}</h2><button type="button" class="rounded border px-3 py-1" @click="staffChangeUser=null">إغلاق</button></div>
        <p class="mb-3 text-sm text-slate-600">لا يُحفظ نقل الموظف أو تغيير عنوانه أو درجته أو حالته الوظيفية دون بيانات الأمر الإداري.</p>
        <form class="grid gap-3 sm:grid-cols-2" @submit.prevent="submitStaffChange">
          <label class="text-sm">المؤسسة<input :value="organizationName(staffChangeUser.organization_id)" disabled class="mt-1 w-full rounded border bg-slate-100 p-2"/></label>
          <label class="text-sm">البحث عن مؤسسة جديدة<input v-model.trim="organizationSearch" @keydown.enter.prevent="loadOrganizations" placeholder="اسم المؤسسة أو رمزها" class="mt-1 w-full rounded border p-2"/></label>
          <label class="text-sm">المؤسسة الجديدة<select v-model="staffChangeForm.organization_id" class="mt-1 w-full rounded border p-2"><option v-if="staffChangeUser.organization_id && !organizations.some(o=>o.id===staffChangeUser.organization_id)" :value="staffChangeUser.organization_id">{{organizationName(staffChangeUser.organization_id)}}</option><option v-for="o in organizations" :key="o.id" :value="o.id">{{o.name}} — {{o.code}}</option></select></label>
          <label class="text-sm">العنوان الوظيفي الجديد<input v-model.trim="staffChangeForm.job_title" maxlength="180" class="mt-1 w-full rounded border p-2"/></label>
          <label class="text-sm">الدرجة / المرحلة الجديدة<input v-model.trim="staffChangeForm.grade" maxlength="40" class="mt-1 w-full rounded border p-2"/></label>
          <label class="text-sm">الحالة الوظيفية<select v-model="staffChangeForm.employment_status" class="mt-1 w-full rounded border p-2"><option value="active">على الملاك</option><option value="transferred">منقول</option><option value="seconded">منتدب</option><option value="leave">إجازة</option><option value="retired">متقاعد</option><option value="terminated">منتهي الخدمة</option></select></label>
          <label class="text-sm">رقم الأمر الإداري<input v-model.trim="staffChangeForm.administrative_order_number" required maxlength="100" class="mt-1 w-full rounded border p-2"/></label>
          <label class="text-sm">تاريخ الأمر الإداري<input v-model="staffChangeForm.administrative_order_date" type="date" required class="mt-1 w-full rounded border p-2"/></label>
          <label class="text-sm">الجهة المصدرة للأمر<input v-model.trim="staffChangeForm.administrative_issuing_authority" required maxlength="180" placeholder="مثال: دائرة صحة بابل / قسم الموارد البشرية" class="mt-1 w-full rounded border p-2"/></label>
          <label class="text-sm">تاريخ نفاذ القرار<input v-model="staffChangeForm.administrative_effective_date" type="date" class="mt-1 w-full rounded border p-2"/></label>
          <label class="text-sm sm:col-span-2">ملاحظات / مرجع المستند<input v-model.trim="staffChangeForm.administrative_notes" maxlength="2000" class="mt-1 w-full rounded border p-2"/></label>
          <div class="sm:col-span-2 flex justify-end gap-2"><button type="button" class="rounded border px-4 py-2" @click="staffChangeUser=null">إلغاء</button><button :disabled="saving" class="rounded bg-blue-700 px-5 py-2 text-white disabled:opacity-50">{{saving?'جارٍ التسجيل...':'حفظ التغيير والأمر الإداري'}}</button></div>
        </form>
      </section>
    </div>

    <div v-if="orderArchiveUser" class="fixed inset-0 z-[60] flex items-center justify-center bg-black/40 p-3" @click.self="closeOrderArchive">
      <section class="max-h-[92vh] w-full max-w-2xl overflow-y-auto rounded-xl bg-white p-5 shadow-xl" dir="rtl">
        <div class="mb-3 flex items-center justify-between gap-2"><div><h2 class="text-lg font-bold">أرشيف الأوامر الإدارية</h2><p class="text-sm text-slate-500">{{orderArchiveUser.full_name}} — {{orderArchiveDocs.length}} مستند</p></div><button type="button" class="rounded border px-3 py-1" @click="closeOrderArchive">إغلاق</button></div>
        <form v-if="canManage" class="grid gap-3 rounded-lg border bg-slate-50 p-3 sm:grid-cols-2" @submit.prevent="uploadOrderDocument">
          <label class="text-sm">رقم الأمر<input v-model.trim="orderForm.order_number" required maxlength="120" class="mt-1 w-full rounded border p-2"/></label>
          <label class="text-sm">تاريخ الأمر<input v-model="orderForm.order_date" required type="date" class="mt-1 w-full rounded border p-2"/></label>
          <label class="text-sm sm:col-span-2">الجهة المصدرة<input v-model.trim="orderForm.issuing_authority" required maxlength="180" class="mt-1 w-full rounded border p-2"/></label>
          <label class="text-sm">تاريخ النفاذ<input v-model="orderForm.effective_date" type="date" class="mt-1 w-full rounded border p-2"/></label>
          <label class="text-sm">المستند PDF / JPG / PNG<input type="file" required accept="application/pdf,image/jpeg,image/png" @change="orderFile=$event.target.files?.[0]||null" class="mt-1 block w-full text-sm"/></label>
          <label class="text-sm sm:col-span-2">ملاحظات<input v-model.trim="orderForm.notes" maxlength="2000" class="mt-1 w-full rounded border p-2"/></label>
          <div class="sm:col-span-2 flex flex-wrap items-center justify-between gap-2"><span class="text-xs text-slate-500">الحد الأقصى 10MB. المستندات خاصة ولا تظهر خارج صلاحيات الحساب.</span><button :disabled="saving || !orderFile" class="rounded bg-blue-700 px-4 py-2 text-sm text-white disabled:opacity-50">{{saving?'جارٍ الرفع...':'أرشفة الأمر'}}</button></div>
        </form>
        <p v-if="orderArchiveError" role="alert" class="mt-3 rounded bg-red-50 p-2 text-sm text-red-700">{{orderArchiveError}}</p>
        <div v-if="orderArchiveLoading" class="py-6 text-center text-sm text-slate-500">جارٍ تحميل الأرشيف...</div>
        <div v-else class="mt-3 divide-y rounded-lg border">
          <div v-for="doc in orderArchiveDocs" :key="doc.id" class="flex flex-wrap items-center justify-between gap-3 p-3 text-sm">
            <div class="min-w-0"><p class="font-semibold">{{doc.order_number}} — {{doc.issuing_authority}}</p><p class="text-xs text-slate-500">{{doc.order_date}} · {{doc.original_name}} · {{Math.ceil(doc.size_bytes/1024)}} KB</p><p class="break-all text-[11px] text-slate-400">SHA-256: {{doc.sha256_hash}}</p></div>
            <button type="button" @click="downloadOrderDocument(doc)" class="shrink-0 rounded border px-3 py-1.5 text-xs text-blue-700">تنزيل آمن</button>
          </div>
          <p v-if="!orderArchiveDocs.length" class="p-5 text-center text-sm text-slate-400">لا توجد أوامر مؤرشفة لهذا الموظف.</p>
        </div>
      </section>
    </div>

    <footer class="flex flex-wrap items-center justify-between gap-3 text-sm text-slate-600">
      <span>عدد الحسابات: {{totalUsers}} — الصفحة {{currentPage}} من {{pageCount}}</span>
      <div class="flex gap-2"><button :disabled="currentPage<=1" @click="loadUsers(currentPage-1)" class="rounded border px-3 py-1.5 disabled:opacity-40">السابق</button><button :disabled="currentPage>=pageCount" @click="loadUsers(currentPage+1)" class="rounded border px-3 py-1.5 disabled:opacity-40">التالي</button></div>
    </footer>
    <p class="text-xs text-slate-500">تعطيل الحساب لا يحذف سجل الموظف أو سجلات التدقيق وحيازة العينات. تبقى صلاحيات الخادم هي المرجع النهائي، ولا تكفي إخفاء عناصر الواجهة لحماية العمليات.</p>
  </main>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { usersApi, organizationsApi, administrativeOrdersApi } from '../api'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const users = ref([])
const pageSize = 50
const currentPage = ref(1)
const totalUsers = ref(0)
const pageCount = computed(() => Math.max(1, Math.ceil(totalUsers.value / pageSize)))
const organizations = ref([])
const organizationSearch = ref('')
const showCreate = ref(false)
const saving = ref(false)
const error = ref('')
const notice = ref('')
const search = ref('')
const roleFilter = ref('')
const statusFilter = ref('')
const staffFile = ref(null)
const importAnalysis = ref(null)
const analyzingImport = ref(false)
const canManage = computed(() => auth.hasPermission('manage_users'))
const form = reactive({ username:'', full_name:'', password:'', role:'user', organization_id:'', employee_code:'', job_title:'', grade:'' })
const staffChangeUser = ref(null)
const orderArchiveUser=ref(null),orderArchiveDocs=ref([]),orderArchiveLoading=ref(false),orderArchiveError=ref(''),orderFile=ref(null)
const orderForm=reactive({order_number:'',order_date:'',issuing_authority:'',effective_date:'',notes:''})
const staffChangeForm = reactive({organization_id:'',job_title:'',grade:'',employment_status:'active',administrative_order_number:'',administrative_order_date:'',administrative_issuing_authority:'',administrative_effective_date:'',administrative_notes:''})
const filteredUsers = computed(() => users.value)
async function openOrderArchive(user) {
  orderArchiveUser.value=user;orderArchiveDocs.value=[];orderArchiveError.value='';orderArchiveLoading.value=true
  Object.assign(orderForm,{order_number:'',order_date:'',issuing_authority:'',effective_date:'',notes:''});orderFile.value=null
  try { const response=await administrativeOrdersApi.listEmployee(user.id);orderArchiveDocs.value=Array.isArray(response.data)?response.data:(response.data?.items||[]) }
  catch(e){orderArchiveError.value=e.apiMessage||'تعذر تحميل أرشيف الأوامر'}
  finally{orderArchiveLoading.value=false}
}
function closeOrderArchive(){orderArchiveUser.value=null;orderArchiveDocs.value=[];orderFile.value=null;orderArchiveError.value=''}
async function uploadOrderDocument(){
  if(!orderArchiveUser.value||!orderFile.value)return
  saving.value=true;orderArchiveError.value=''
  try{
    await administrativeOrdersApi.uploadEmployee(orderArchiveUser.value.id,orderForm,orderFile.value)
    const response=await administrativeOrdersApi.listEmployee(orderArchiveUser.value.id)
    orderArchiveDocs.value=Array.isArray(response.data)?response.data:(response.data?.items||[])
    Object.assign(orderForm,{order_number:'',order_date:'',issuing_authority:'',effective_date:'',notes:''});orderFile.value=null
    notice.value='تمت أرشفة الأمر الإداري بنجاح.'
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
function roleLabel(role) { return ({admin:'مدير نظام',supervisor:'مشرف',user:'موظف تشغيل',auditor:'مدقق'})[role] || role }
function organizationName(id) { return organizations.value.find(o=>o.id===id)?.name || (id?'مؤسسة غير معروفة':'غير مربوط') }
function employmentStatusLabel(status) { return ({active:'على الملاك',transferred:'منقول',seconded:'منتدب',leave:'إجازة',retired:'متقاعد',terminated:'منتهي الخدمة'})[status] || 'غير محدد' }
function openStaffChange(user) {
  staffChangeUser.value=user
  Object.assign(staffChangeForm,{organization_id:user.organization_id || '',job_title:user.job_title || '',grade:user.grade || '',employment_status:user.employment_status || 'active',administrative_order_number:'',administrative_order_date:'',administrative_issuing_authority:'',administrative_effective_date:'',administrative_notes:''})
}
async function loadUsers(page = 1) {
  error.value=''
  const response=await usersApi.list({
    page,
    limit:pageSize,
    role:roleFilter.value,
    status:statusFilter.value,
    q:search.value.trim(),
  })
  const rows=Array.isArray(response.data)?response.data:(response.data?.items || [])
  users.value=rows
  totalUsers.value=Number(response.meta?.total ?? response.data?.total ?? rows.length)
  currentPage.value=page
}
async function loadOrganizations() {
  const response=await organizationsApi.list({page:1,limit:100,active_only:true,q:organizationSearch.value.trim()})
  const rows=Array.isArray(response.data)?response.data:(response.data?.items || [])
  organizations.value=rows.filter(o=>o.status==='active')
}
function selectStaffFile(event) { staffFile.value=event.target.files?.[0] || null;importAnalysis.value=null }
function staffFieldLabel(field) { return ({full_name:'الاسم الكامل',employee_code:'الرقم الوظيفي',designation:'العنوان الوظيفي',specialty:'الاختصاص',organization_code:'رمز المؤسسة',username:'اسم المستخدم'})[field] || 'غير محدد' }
function staffMappingStatus(status) { return ({matched:'مطابقة تلقائية أولية',needs_review:'تحتاج مراجعة',ambiguous_duplicate:'تعارض بين أعمدة',ignored_sensitive:'تم تجاهل حقل حساس',unmapped:'غير معروف',empty:'فارغ'})[status] || status }
async function analyzeStaffFile() {
  if (!staffFile.value) return
  analyzingImport.value=true;error.value='';importAnalysis.value=null
  try { const response=await usersApi.analyzeImport(staffFile.value);importAnalysis.value=response.data;notice.value='اكتمل تحليل عناوين الملف دون إنشاء حسابات.' }
  catch(e) { error.value=e.apiMessage || 'تعذر تحليل ملف Excel.' }
  finally { analyzingImport.value=false }
}
async function createUser() {
  saving.value=true;error.value='';notice.value=''
  try {
    await usersApi.create({...form,organization_id:form.organization_id || null})
    notice.value='تم إنشاء الحساب بنجاح. سلّم كلمة المرور المؤقتة للموظف عبر قناة آمنة واطلب تغييرها عند أول دخول.'
    Object.assign(form,{username:'',full_name:'',password:'',role:'user',organization_id:'',employee_code:'',job_title:'',grade:''})
    showCreate.value=false
    await loadUsers()
  } catch(e) { error.value=e.apiMessage || 'تعذر إنشاء الحساب. تحقق من البيانات والصلاحيات.' }
  finally { saving.value=false }
}
async function changeUser(user, patch) {
  error.value='';notice.value=''
  try { await usersApi.update(user.id,patch);notice.value='تم تحديث الحساب.';await loadUsers() }
  catch(e) { error.value=e.apiMessage || 'تعذر تحديث الحساب.';await loadUsers().catch(()=>{}) }
}
async function submitStaffChange() {
  if (!staffChangeUser.value) return
  saving.value=true;error.value='';notice.value=''
  try {
    await usersApi.update(staffChangeUser.value.id,{...staffChangeForm,organization_id:staffChangeForm.organization_id || null})
    notice.value='تم تسجيل التغيير الإداري وربطه ببيانات الأمر.'
    staffChangeUser.value=null
    await loadUsers(currentPage.value)
  } catch(e) { error.value=e.apiMessage || 'تعذر تسجيل التغيير الإداري.' }
  finally { saving.value=false }
}
onMounted(async()=>{try{await Promise.all([loadUsers(),loadOrganizations()])}catch(e){error.value=e.apiMessage||'تعذر تحميل بيانات المستخدمين والمؤسسات.'}})
</script>
