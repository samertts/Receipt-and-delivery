<template>
<main dir="rtl" class="space-y-5">
 <header class="flex flex-wrap justify-between gap-3"><div><h1 class="text-2xl font-bold">تتبع العينات المختبرية</h1><p class="text-sm text-slate-500">BLS-Track · دائرة صحة بابل</p></div><div class="flex gap-2 text-xs"><span class="rounded-lg px-3 py-2" :class="online?'bg-emerald-50 text-emerald-700':'bg-amber-50 text-amber-800'">{{online?'متصل بالخادم':'محلي دون اتصال'}}</span><span v-if="pending" class="rounded-lg bg-amber-100 px-3 py-2">{{pending}} معلقة</span><button @click="sync" :disabled="!online||syncing||!pending" class="rounded-lg bg-blue-700 px-3 py-2 text-white disabled:opacity-50">مزامنة</button></div></header>
 <p v-if="error" class="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-700">{{error}}</p><p v-if="notice" class="rounded border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">{{notice}}</p>
 <nav class="flex gap-2 border-b pb-3"><button v-for="t in tabs" :key="t.id" @click="tab=t.id" class="rounded-lg px-4 py-2 text-sm" :class="tab===t.id?'bg-blue-700 text-white':'bg-slate-100'">{{t.label}}</button></nav>
 <section v-if="tab==='list'" class="space-y-3"><div class="flex flex-wrap justify-between gap-2"><h2 class="font-semibold">العينات</h2><div class="flex gap-2"><input v-model.trim="search" @keyup.enter="searchSamples" placeholder="رقم العينة أو مرجع الطلب" class="rounded border p-2 text-sm"/><button @click="searchSamples" class="rounded border px-3">بحث</button></div></div><div class="overflow-x-auto rounded-xl border bg-white"><table class="w-full min-w-[780px] text-right text-sm"><thead class="bg-slate-50 text-xs"><tr><th class="p-3">رقم العينة</th><th class="p-3">النوع</th><th class="p-3">الموقع</th><th class="p-3">البرنامج</th><th class="p-3">الجمع</th><th class="p-3">الحالة</th><th class="p-3">ملصق</th></tr></thead><tbody><tr v-for="s in samples" :key="s.id" class="border-t"><td class="p-3 font-mono">{{s.specimen_no}}</td><td class="p-3">{{typeName(s.specimen_type_id)}}</td><td class="p-3">{{orgName(s.current_organization_id)}}</td><td class="p-3">{{program(s.program_code)}}</td><td class="p-3 text-xs">{{date(s.collected_at)}}</td><td class="p-3">{{state(s.status)}}</td><td class="p-3"><button @click="label(s)" class="text-blue-700 underline">PDF</button></td></tr><tr v-if="!samples.length"><td colspan="7" class="p-8 text-center text-slate-400">لا توجد عينات.</td></tr></tbody></table></div><div class="flex flex-wrap items-center justify-between gap-2 text-sm"><span class="text-slate-500">إجمالي {{sampleTotal}} عينة — الصفحة {{samplePage}} من {{samplePages}}</span><div class="flex gap-2"><button @click="previousSamplesPage" :disabled="samplePage<=1" class="rounded border px-3 py-2 disabled:opacity-40">السابق</button><button @click="nextSamplesPage" :disabled="samplePage>=samplePages" class="rounded border px-3 py-2 disabled:opacity-40">التالي</button></div></div></section>
 <section v-else-if="tab==='new'" class="max-w-3xl rounded-xl border bg-white p-5"><h2 class="mb-4 font-semibold">تسجيل عينة</h2><LocalOcrPanel :specimen-types="types" :organizations="orgs" @apply="applyOcrSuggestions" class="mb-4"/><form @submit.prevent="createSample" class="grid gap-3 sm:grid-cols-2"><fieldset :disabled="!!pendingRegistration" class="contents">
 <label class="text-sm">نوع العينة<select v-model="sample.specimen_type_id" required class="mt-1 w-full rounded border p-2.5"><option value="">اختر</option><option v-for="x in types.filter(t=>t.is_active)" :key="x.id" :value="x.id">{{x.code}} — {{x.name}}</option></select></label>
 <label class="text-sm">المؤسسة الجامعة<select v-model="sample.origin_organization_id" required class="mt-1 w-full rounded border p-2.5"><option value="">اختر</option><option v-for="x in orgs" :key="x.id" :value="x.id">{{x.name}}</option></select></label>
 <label class="text-sm">المعرف المرجعي المحلي<input v-model="sample.patient_ref" required readonly minlength="46" maxlength="46" pattern="LOCAL-REF-[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-4[0-9A-Fa-f]{3}-[89ABab][0-9A-Fa-f]{3}-[0-9A-Fa-f]{12}" placeholder="LOCAL-REF-xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx" dir="ltr" class="mt-1 w-full rounded border bg-slate-50 p-2.5 font-mono"/><small class="text-slate-400">لا تدخل الاسم أو الرقم الوطني أو الهاتف.</small></label>
 <label class="text-sm">رقم طلب الفحص<input v-model.trim="sample.order_ref" class="mt-1 w-full rounded border p-2.5"/></label>
 <label class="text-sm">البرنامج<select v-model="sample.program_code" class="mt-1 w-full rounded border p-2.5"><option value="">عام</option><option value="NBS">غربلة حديثي الولادة</option><option value="PHC">الرعاية الأولية</option><option value="CDS">الترصد الوبائي</option></select></label>
 <label class="text-sm">الأولوية<select v-model="sample.priority" class="mt-1 w-full rounded border p-2.5"><option value="routine">اعتيادية</option><option value="urgent">عاجلة</option><option value="critical">حرجة</option></select></label>
 <label class="text-sm">وقت الجمع<input type="datetime-local" v-model="sample.collected_at" required class="mt-1 w-full rounded border p-2.5"/></label><label class="text-sm">رمز جامع العينة<input v-model.trim="sample.collected_by" class="mt-1 w-full rounded border p-2.5"/></label>
 </fieldset><div class="sm:col-span-2"><p v-if="pendingRegistration" class="mb-2 text-xs text-amber-700">توجد محاولة تسجيل غير مكتملة؛ إعادة المحاولة ستستخدم نفس البيانات والمفتاح لمنع التكرار.</p><button :disabled="saving" class="rounded bg-blue-700 px-5 py-2.5 text-white disabled:opacity-50">{{pendingRegistration?"إعادة محاولة التسجيل":"تسجيل العينة وإنشاء QR"}}</button><p class="mt-2 text-xs text-slate-400">عند الانقطاع تحفظ العملية مشفرة محلياً وتنتظر المزامنة؛ لا تعتبر مستلمة مركزياً.</p></div></form></section>
 <section v-else-if="tab==='ship'" class="space-y-4">
 <div class="rounded-xl border bg-white p-5 space-y-3"><h2 class="font-semibold">إضافة العينات إلى شحنة عبر QR / Barcode</h2><div class="flex gap-2"><input v-model.trim="barcode" @keyup.enter="addBarcode" :disabled="!!pendingDispatch" dir="ltr" placeholder="امسح الباركود أو أدخله" class="min-w-0 flex-1 rounded border p-2.5 font-mono"/><button @click="addBarcode" :disabled="!online||!barcode||!!pendingDispatch" class="rounded bg-slate-800 px-4 text-white">إضافة</button></div><div class="flex flex-wrap gap-2"><span v-for="s in selected" :key="s.id" class="rounded bg-slate-100 px-3 py-2 text-xs font-mono">{{s.specimen_no}} <button @click="selected=selected.filter(x=>x.id!==s.id)" :disabled="!!pendingDispatch" class="mr-2 text-red-600 disabled:opacity-30">×</button></span></div></div>
 <div class="rounded-xl border bg-white p-5"><h2 class="mb-4 font-semibold">إنشاء شحنة وتسليم</h2><form @submit.prevent="dispatch" class="grid gap-3 sm:grid-cols-2"><fieldset :disabled="!!pendingDispatch" class="contents"><label class="text-sm">الجهة المرسلة<select v-model="shipment.sender_organization_id" required class="mt-1 w-full rounded border p-2.5"><option value="">اختر</option><option v-for="o in orgs" :key="o.id" :value="o.id">{{o.name}}</option></select></label><label class="text-sm">الجهة المستلمة<select v-model="shipment.receiver_organization_id" required class="mt-1 w-full rounded border p-2.5"><option value="">اختر</option><option v-for="o in orgs" :key="o.id" :value="o.id">{{o.name}}</option></select></label><label class="text-sm">الناقل<input v-model.trim="shipment.courier_name" class="mt-1 w-full rounded border p-2.5"/></label><label class="text-sm">حرارة الإرسال °C<input v-model.number="shipment.temperature_at_dispatch_c" type="number" step="0.1" :required="selectedRequiresTemperature" class="mt-1 w-full rounded border p-2.5"/></label><label class="text-sm">ختم الحاوية<input v-model.trim="shipment.seal_code" class="mt-1 w-full rounded border p-2.5"/></label><label class="text-sm">ملاحظات<input v-model.trim="shipment.notes" class="mt-1 w-full rounded border p-2.5"/></label></fieldset><div class="sm:col-span-2"><p v-if="pendingDispatch" class="mb-2 text-xs text-amber-700">إعادة المحاولة ستستخدم تفاصيل الشحنة نفسها لمنع إنشاء شحنة مكررة.</p><button :disabled="saving||!online||!selected.length" class="rounded bg-blue-700 px-5 py-2.5 text-white">{{pendingDispatch?"إعادة محاولة الشحنة":"إنشاء الشحنة"}}</button></div></form><p class="mt-2 text-xs text-amber-700">التسليم أو الاستلام المحلي غير المتصل لا يعتبر تأكيداً عالمياً حتى المزامنة.</p></div>
 <article v-for="s in shipments" :key="s.id" class="rounded-xl border bg-white p-4"><div class="flex flex-wrap items-center justify-between gap-2"><div class="flex flex-wrap items-center gap-2"><b class="font-mono">{{s.shipment_no}}</b><span class="text-xs">{{shipmentState(s.status)}}</span></div><div class="flex flex-wrap items-center gap-2"><label class="text-xs text-slate-500">حجم الوصل<select v-model="receiptPaperSize" class="ms-1 rounded border bg-white px-2 py-1"><option value="a5">A5</option><option value="a6">A6</option><option value="thermal80">حراري 80 مم</option></select></label><button type="button" @click="downloadReceipt(s)" :disabled="saving" class="rounded border border-blue-300 px-3 py-1.5 text-xs text-blue-700 disabled:opacity-50">تنزيل الوصل PDF</button><button type="button" @click="openReceipt(s)" :disabled="saving" class="rounded border border-slate-300 px-3 py-1.5 text-xs text-slate-700 disabled:opacity-50">فتح للطباعة</button></div></div><p class="text-xs text-slate-500">{{orgName(s.sender_organization_id)}} ← {{orgName(s.receiver_organization_id)}}</p><div v-for="i in s.items" :key="i.specimen_id" class="flex flex-wrap items-center gap-2 border-t py-2 text-xs"><span class="font-mono">{{i.specimen_no||sampleNo(i.specimen_id)||i.specimen_id}}</span><span>{{i.receipt_status}}</span><template v-if="i.receipt_status==='pending'"><select v-model="outcome[i.specimen_id]" class="rounded border p-1"><option value="received">سليمة</option><option value="damaged">غير مطابقة / حجر وإحالة</option><option v-if="isLaboratoryOrg(orgs.find(o=>o.id===s.receiver_organization_id))" value="rejected">رفض مختبري نهائي</option><option value="missing">مفقودة</option></select><input v-if="outcome[i.specimen_id]&&outcome[i.specimen_id]!=='received'" v-model.trim="reason[i.specimen_id]" placeholder="السبب" class="rounded border p-1"/></template></div><div v-if="s.items.some(x=>x.receipt_status==='pending')" class="mt-3 flex gap-2"><input v-model.number="receiptTemp[s.id]" type="number" step="0.1" :required="shipmentRequiresTemperature(s)" placeholder="حرارة الاستلام" class="w-32 rounded border p-2 text-xs"/><button @click="receive(s)" :disabled="!online||saving" class="rounded bg-emerald-700 px-3 py-2 text-xs text-white">تأكيد الاستلام</button></div></article>
 </section>
 <section v-else-if="tab==='review'" class="space-y-4">
  <div v-if="canReview" class="rounded-xl border bg-white p-5 space-y-3">
   <div class="flex items-center justify-between gap-2"><h2 class="font-semibold">قرارات المختبر</h2><button @click="loadReview" :disabled="!online||saving" class="rounded border px-3 py-1.5 text-xs">تحديث</button></div>
   <p class="text-xs text-slate-500">تظهر هنا العينات المستلمة أو المحجورة الموجودة حالياً في مختبر ضمن نطاق صلاحيتك. القرار النهائي لا يصدر من المركز أو القطاع.</p>
   <article v-for="s in reviewSpecimens" :key="s.id" class="rounded-lg border p-3 space-y-2">
    <div class="flex flex-wrap items-center justify-between gap-2"><b class="font-mono">{{s.specimen_no}}</b><span class="text-xs" :class="s.status==='quarantined'?'text-amber-700':'text-emerald-700'">{{state(s.status)}}</span></div>
    <p class="text-xs text-slate-500">{{typeName(s.specimen_type_id)}} · {{orgName(s.current_organization_id)}} · {{program(s.program_code)}} · {{date(s.collected_at)}}</p>
    <input v-model.trim="reviewReason[s.id]" :disabled="!!pendingDecision[s.id]" placeholder="سبب القرار وملاحظات التقييم المختبري" class="w-full rounded border p-2 text-sm"/>
    <p v-if="pendingDecision[s.id]" class="text-xs text-amber-700">قرار محفوظ للمحاولة بنفس مفتاح منع التكرار.</p>
    <div class="flex flex-wrap gap-2">
     <button @click="decide(s,'accepted')" :disabled="!online||saving||!!pendingDecision[s.id]||!reviewReason[s.id]?.trim()" class="rounded bg-emerald-700 px-3 py-2 text-xs text-white disabled:opacity-40">قبول</button>
     <button @click="decide(s,'rejected')" :disabled="!online||saving||!!pendingDecision[s.id]||!reviewReason[s.id]?.trim()" class="rounded bg-red-700 px-3 py-2 text-xs text-white disabled:opacity-40">رفض مختبري</button>
     <button v-if="s.status!=='quarantined'" @click="decide(s,'quarantined')" :disabled="!online||saving||!!pendingDecision[s.id]||!reviewReason[s.id]?.trim()" class="rounded border border-amber-400 px-3 py-2 text-xs text-amber-800 disabled:opacity-40">حجر</button>
     <button v-if="pendingDecision[s.id]" @click="decide(s,pendingDecision[s.id].decision)" :disabled="!online||saving" class="rounded border px-3 py-2 text-xs">إعادة المحاولة</button>
    </div>
   </article>
   <p v-if="!reviewSpecimens.length" class="py-5 text-center text-sm text-slate-400">لا توجد عينات بانتظار قرار مختبري ضمن نطاقك.</p>
  </div>
  <div v-if="canRecover" class="rounded-xl border bg-white p-5 space-y-3">
   <h2 class="font-semibold">استعادة عينة مسجلة كمفقودة</h2>
   <p class="text-xs text-slate-500">تسجيل العثور لا يعيد العينة مباشرة إلى الحالة المقبولة؛ تُحجر وتُحال إلى المختبر لإعادة التقييم.</p>
   <article v-for="s in missingSpecimens" :key="s.id" class="rounded-lg border p-3 space-y-2">
    <div class="flex flex-wrap justify-between gap-2"><b class="font-mono">{{s.specimen_no}}</b><span class="text-xs text-red-700">مفقودة</span></div>
    <p class="text-xs text-slate-500">{{typeName(s.specimen_type_id)}} · آخر موقع مؤكد: {{orgName(s.current_organization_id)}} · {{program(s.program_code)}}</p>
    <label class="block text-xs">المؤسسة التي عُثر فيها على العينة<select v-model="recoveryOrganization[s.id]" :disabled="!!pendingRecovery[s.id]" class="mt-1 w-full rounded border p-2 text-sm"><option value="">اختر المؤسسة</option><option v-for="o in orgs" :key="o.id" :value="o.id">{{o.name}}</option></select></label>
    <input v-model.trim="recoveryReason[s.id]" :disabled="!!pendingRecovery[s.id]" placeholder="كيف تم العثور عليها وكيف تم التحقق من هويتها؟" class="w-full rounded border p-2 text-sm"/>
    <p v-if="pendingRecovery[s.id]" class="text-xs text-amber-700">عملية الاستعادة محفوظة لإعادة المحاولة بالمفتاح نفسه.</p>
    <div class="flex gap-2"><button @click="recover(s)" :disabled="!online||saving||!recoveryOrganization[s.id]||(!recoveryReason[s.id]?.trim()&&!pendingRecovery[s.id])" class="rounded bg-blue-700 px-3 py-2 text-xs text-white disabled:opacity-40">تسجيل العثور والحجر</button><button v-if="pendingRecovery[s.id]" @click="recover(s)" :disabled="!online||saving" class="rounded border px-3 py-2 text-xs">إعادة المحاولة</button></div>
   </article>
   <p v-if="!missingSpecimens.length" class="py-5 text-center text-sm text-slate-400">لا توجد عينات مفقودة ضمن نطاق صلاحيتك.</p>
  </div>
 </section>
 <section v-else-if="tab==='routes'" class="space-y-4">
  <div v-if="canManageRoutes" class="rounded-xl border bg-white p-5">
   <h2 class="mb-4 font-semibold">إنشاء مسار إرسال معتمد</h2>
   <form @submit.prevent="createRoute" class="grid gap-3 sm:grid-cols-2">
    <label class="text-sm">الجهة المرسلة<select v-model="route.sender_organization_id" required class="mt-1 w-full rounded border p-2"><option value="">اختر</option><option v-for="o in orgs" :key="o.id" :value="o.id">{{o.name}}</option></select></label>
    <label class="text-sm">الجهة المستلمة<select v-model="route.receiver_organization_id" required class="mt-1 w-full rounded border p-2"><option value="">اختر</option><option v-for="o in orgs" :key="o.id" :value="o.id">{{o.name}}</option></select></label>
    <label class="text-sm">نوع العينة<select v-model="route.specimen_type_id" class="mt-1 w-full rounded border p-2"><option value="">كل الأنواع المسموح بها</option><option v-for="t in types" :key="t.id" :value="t.id">{{t.code}} — {{t.name}}</option></select></label>
    <label class="text-sm">رمز البرنامج<input v-model.trim="route.program_code" placeholder="PHC أو NBS أو فارغ" class="mt-1 w-full rounded border p-2"/></label>
    <button :disabled="saving||!online" class="sm:col-span-2 rounded bg-blue-700 px-4 py-2 text-white disabled:opacity-50">اعتماد المسار</button>
   </form>
  </div>
  <div class="rounded-xl border bg-white p-5">
   <h2 class="mb-3 font-semibold">مسارات الإرسال الحالية</h2>
   <article v-for="r in routes" :key="r.id" class="flex flex-wrap items-center justify-between gap-3 border-t py-3 text-sm">
    <div><b>{{orgName(r.sender_organization_id)}} ← {{orgName(r.receiver_organization_id)}}</b><p class="text-xs text-slate-500">{{r.specimen_type_id?typeName(r.specimen_type_id):'كل الأنواع'}} · {{program(r.program_code)}} · {{r.is_active?'فعال':'متوقف'}}</p></div>
    <button v-if="canManageRoutes&&r.is_active" @click="deactivateRoute(r)" :disabled="!online||saving" class="rounded border border-red-300 px-3 py-1.5 text-xs text-red-700">إيقاف المسار</button>
   </article>
   <p v-if="!routes.length" class="py-6 text-center text-sm text-slate-400">لا توجد مسارات معتمدة.</p>
  </div>
 </section>
 <section v-else class="space-y-4">
  <div v-if="canManageCatalog" class="rounded-xl border bg-white p-5">
   <h2 class="mb-2 font-semibold">تعريف نوع عينة جديد</h2>
   <p class="mb-4 text-xs text-amber-700">لا تضع حدود النقل أو القبول بالتخمين. أدخل القيم المعتمدة من دليل المختبر والبرنامج فقط.</p>
   <form @submit.prevent="createType" class="grid gap-3 sm:grid-cols-2">
    <label class="text-sm">الرمز<input v-model.trim="typeForm.code" required pattern="[A-Z0-9_-]{2,40}" dir="ltr" class="mt-1 w-full rounded border p-2"/></label>
    <label class="text-sm">اسم النوع<input v-model.trim="typeForm.name" required class="mt-1 w-full rounded border p-2"/></label>
    <label class="text-sm">التصنيف<select v-model="typeForm.category" class="mt-1 w-full rounded border p-2"><option value="blood">دم</option><option value="urine">بول</option><option value="stool">براز</option><option value="swab">مسحة</option><option value="sputum">قشع</option><option value="dbs">بطاقة دم جاف DBS</option><option value="other">أخرى</option></select></label>
    <label class="text-sm">المادة/المصفوفة<input v-model.trim="typeForm.matrix" required class="mt-1 w-full rounded border p-2"/></label>
    <label class="text-sm">الوعاء أو الحاوية<input v-model.trim="typeForm.container_type" required class="mt-1 w-full rounded border p-2"/></label>
    <label class="text-sm">الحد الأقصى من الجمع إلى استلام المختبر (دقيقة)<input v-model.number="typeForm.max_transport_minutes" type="number" min="1" class="mt-1 w-full rounded border p-2"/></label>
    <label class="text-sm">أدنى حرارة °C<input v-model.number="typeForm.transport_temp_min_c" type="number" step="0.1" class="mt-1 w-full rounded border p-2"/></label>
    <label class="text-sm">أعلى حرارة °C<input v-model.number="typeForm.transport_temp_max_c" type="number" step="0.1" class="mt-1 w-full rounded border p-2"/></label>
    <label class="sm:col-span-2 flex items-center gap-2 text-sm"><input v-model="typeForm.requires_temperature_record" type="checkbox"/> يتطلب توثيق درجة حرارة النقل</label>
    <label class="sm:col-span-2 text-sm">تعليمات الجمع والحفظ والنقل<textarea v-model.trim="typeForm.handling_instructions" required minlength="5" rows="3" class="mt-1 w-full rounded border p-2"/></label>
    <label class="sm:col-span-2 text-sm">قواعد القبول المرجعية بصيغة JSON (للتوثيق؛ قرار المختبر يدوي)<textarea v-model="typeForm.acceptance_rules_json" required rows="3" dir="ltr" class="mt-1 w-full rounded border p-2 font-mono text-xs"/></label>
    <button :disabled="saving||!online" class="sm:col-span-2 rounded bg-blue-700 px-4 py-2 text-white disabled:opacity-50">حفظ النوع</button>
   </form>
  </div>
  <div class="rounded-xl border bg-white p-5">
   <h2 class="mb-3 font-semibold">أنواع العينات المسجلة</h2>
   <div v-for="t in types" :key="t.id" class="border-t py-3 text-sm"><b>{{t.code}} — {{t.name}}</b><p class="text-xs text-slate-500">{{t.category}} · {{t.matrix}} · {{t.container_type}} · {{t.is_active?'فعال':'متوقف'}}</p><p class="mt-1 text-xs">{{t.handling_instructions}}</p><div class="mt-2 flex gap-2"><button @click="setTypeStatus(t,!t.is_active)" class="rounded border px-2 py-1 text-xs">{{t.is_active?'إيقاف النوع':'إعادة تفعيل النوع'}}</button></div></div>
   <p class="text-xs text-amber-700">النظام يطبق آلياً حدود الزمن والحرارة المعرّفة أعلاه فقط. قواعد القبول المرجعية تحفظ للتوثيق؛ القبول أو الرفض النهائي يقرره المختبر المخول.</p>
   <p v-if="!types.length" class="py-6 text-center text-sm text-slate-400">لا توجد أنواع عينات بعد. يجب أن يضيفها مسؤول مختبري مخول.</p>
  </div>
 </section>
</main></template>
<script setup>
import { createOpaqueSpecimenReference } from '../utils/opaqueSpecimenReference'
import {computed,onMounted,onBeforeUnmount,reactive,ref} from 'vue'
import {blsApi,organizationsApi} from '../api'
import LocalOcrPanel from '../components/LocalOcrPanel.vue'
import {useAuthStore} from '../stores/auth'
import {createIdempotencyKey,enqueueSpecimen,acknowledgeSpecimen,flushSpecimenQueue,getBlsDeviceId,getPendingSpecimenCount,cacheBlsCatalogs,readBlsCatalogs} from '../offline/blsQueue'
const auth=useAuthStore(),canManageRoutes=computed(()=>auth.hasPermission('manage_specimen_routes')),canManageCatalog=computed(()=>auth.hasPermission('manage_specimen_catalog')),canRecover=computed(()=>auth.hasPermission('receive_shipments')),canReview=computed(()=>canRecover.value&&orgs.value.some(o=>isLaboratoryOrg(o)))
const tabs=computed(()=>[{id:'list',label:'العينات'},{id:'new',label:'تسجيل عينة'},{id:'ship',label:'الشحنات والاستلام'},{id:'routes',label:'مسارات الإرسال'},...(canReview.value||canRecover.value?[{id:'review',label:'مراجعة المختبر والاستعادة'}]:[]),...(canManageCatalog.value?[{id:'catalog',label:'أنواع العينات'}]:[])])
const tab=ref('list'),samples=ref([]),reviewSpecimens=ref([]),missingSpecimens=ref([]),reviewReason=reactive({}),recoveryOrganization=reactive({}),recoveryReason=reactive({}),pendingDecision=reactive({}),pendingRecovery=reactive({}),samplePage=ref(1),samplePageSize=ref(50),sampleTotal=ref(0),types=ref([]),orgs=ref([]),shipments=ref([]),routes=ref([]),selected=ref([]),barcode=ref(''),search=ref(''),pending=ref(0),pendingRegistration=ref(null),pendingDispatch=ref(null),online=ref(navigator.onLine),saving=ref(false),syncing=ref(false),error=ref(''),notice=ref('')
const sample=reactive({specimen_type_id:'',origin_organization_id:'',patient_ref:createOpaqueSpecimenReference(),order_ref:'',program_code:'',collected_at:new Date(Date.now()-new Date().getTimezoneOffset()*60000).toISOString().slice(0,16),collected_by:'',priority:'routine'})
const shipment=reactive({sender_organization_id:'',receiver_organization_id:'',courier_name:'',temperature_at_dispatch_c:null,seal_code:'',notes:''})
const route=reactive({sender_organization_id:'',receiver_organization_id:'',specimen_type_id:'',program_code:''})
const typeForm=reactive({code:'',name:'',category:'blood',matrix:'',container_type:'',transport_temp_min_c:null,transport_temp_max_c:null,max_transport_minutes:null,requires_temperature_record:false,handling_instructions:'',acceptance_rules_json:'{}'})
const selectedRequiresTemperature=computed(()=>selected.value.some(s=>types.value.find(t=>t.id===s.specimen_type_id)?.requires_temperature_record))
const samplePages=computed(()=>Math.max(1,Math.ceil(sampleTotal.value/samplePageSize.value)))
const outcome=reactive({}),reason=reactive({}),receiptTemp=reactive({}),receiptPaperSize=ref('a5')
function isLaboratoryOrg(o){const t=(o?.org_type||'').toLowerCase(),l=(o?.facility_level||'').toLowerCase();return ['laboratory','lab','public_health_laboratory','medical_laboratory'].includes(t)||['laboratory','lab'].includes(l)}
function orgName(id){return orgs.value.find(x=>x.id===id)?.name||id}
function typeName(id){return types.value.find(x=>x.id===id)?.name||id}
function sampleNo(id){return samples.value.find(x=>x.id===id)?.specimen_no||selected.value.find(x=>x.id===id)?.specimen_no||''}
function shipmentRequiresTemperature(shipmentRow){return shipmentRow.items.some(i=>types.value.find(t=>t.id===i.specimen_type_id)?.requires_temperature_record)}
function date(x){return x?new Date(x).toLocaleString('ar-IQ'):'—'}
function program(x){return ({NBS:'غربلة حديثي الولادة',PHC:'الرعاية الأولية',CDS:'الترصد الوبائي'})[x]||x||'عام'}
function state(x){return ({collected:'مجمعة',ready_for_dispatch:'جاهزة للإرسال',in_transit:'قيد النقل',received:'مستلمة',accepted:'مقبولة',quarantined:'بالحجر',rejected:'مرفوضة',missing:'مفقودة',processing:'قيد الفحص',completed:'مكتملة'})[x]||x}
function shipmentState(x){return ({dispatched:'مرسلة',partially_received:'استلام جزئي',received:'مستلمة',exception:'استثناء'})[x]||x}
async function catalogs(){
 const ownerId=auth.user?.id,ownerOrg=auth.user?.organization_id,role=auth.userRole;
 let catalog;
 try{
  if(!online.value)throw Error('offline');
  const [typeResponse,orgFirst]=await Promise.all([blsApi.specimenTypes(),organizationsApi.list({page:1,limit:100,active_only:true})]);
  const orgRows=orgFirst.data?.items||[];
  const pages=Math.ceil((orgFirst.data?.total||orgRows.length)/100);
  for(let page=2;page<=pages;page++){const next=await organizationsApi.list({page,limit:100,active_only:true});orgRows.push(...(next.data?.items||[]))}
  catalog={types:typeResponse.data||[],organizations:orgRows};
 }catch(error){
  if([401,403].includes(error.response?.status))throw error;
  catalog=await readBlsCatalogs(ownerId,ownerOrg,role);
  if(!catalog)throw Error('تعذر تحميل دليل أنواع العينات والمؤسسات، ولا توجد نسخة محلية صالحة خلال آخر 24 ساعة');
  notice.value='تعمل حالياً على دليل محلي مشفر محفوظ بتاريخ '+date(catalog.cachedAt)+'؛ حدّث الدليل عند عودة الاتصال.';
 }
 types.value=catalog.types||[];orgs.value=catalog.organizations||[];
 if(online.value&&catalog&&!catalog.cachedAt){
  try{await cacheBlsCatalogs(catalog,ownerId,ownerOrg,role)}
  catch{notice.value='تم تحميل الدليل من الخادم، لكن تعذر تحديث النسخة المحلية على هذا الجهاز.'}
 }
}
async function loadSamples(){if(!online.value){samples.value=[];sampleTotal.value=0;return}try{const r=await blsApi.specimens({page:samplePage.value,limit:samplePageSize.value,search:search.value});samples.value=r.data?.items||[];sampleTotal.value=r.data?.total||0}catch(e){if(!e.response){samples.value=[];sampleTotal.value=0;notice.value=notice.value||'قائمة العينات غير متاحة دون اتصال؛ يمكنك تسجيل عينات جديدة من الدليل المحلي المحفوظ.';return}throw e}}
async function searchSamples(){samplePage.value=1;await loadSamples()}
async function previousSamplesPage(){if(samplePage.value>1){samplePage.value--;await loadSamples()}}
async function nextSamplesPage(){if(samplePage.value<samplePages.value){samplePage.value++;await loadSamples()}}
async function loadReview(){
 if(!online.value){reviewSpecimens.value=[];missingSpecimens.value=[];return}
 const [received,quarantined,missing]=await Promise.all([
  blsApi.specimens({page:1,limit:100,status:'received'}),
  blsApi.specimens({page:1,limit:100,status:'quarantined'}),
  blsApi.specimens({page:1,limit:100,status:'missing'})
 ]);
 const labs=new Set(orgs.value.filter(isLaboratoryOrg).map(o=>o.id));
 reviewSpecimens.value=[...(received.data?.items||[]),...(quarantined.data?.items||[])].filter(s=>labs.has(s.current_organization_id));
 missingSpecimens.value=missing.data?.items||[];
 for(const s of missingSpecimens.value){if(!recoveryOrganization[s.id]&&auth.user?.organization_id)recoveryOrganization[s.id]=auth.user.organization_id}
}
async function decide(s,decision){
 if(!pendingDecision[s.id])pendingDecision[s.id]={decision,reason:(reviewReason[s.id]||'').trim(),idempotency_key:createIdempotencyKey()};
 const payload=pendingDecision[s.id];
 saving.value=true;error.value='';
 try{
  await blsApi.decideSpecimen(s.id,payload);
 }catch(e){
  if([400,422].includes(e.response?.status))delete pendingDecision[s.id];
  error.value=e.apiMessage||'تعذر حفظ القرار المختبري؛ أعد المحاولة بنفس المفتاح.';
  saving.value=false;return
 }
 delete pendingDecision[s.id];delete reviewReason[s.id];
 notice.value='تم حفظ القرار المختبري وتوثيقه في سجل الحيازة.';
 try{await Promise.all([loadReview(),loadSamples()])}
 catch(e){error.value='تم حفظ القرار، لكن تعذر تحديث القوائم.'}
 finally{saving.value=false}
}
async function recover(s){
 if(!pendingRecovery[s.id])pendingRecovery[s.id]={found_at_organization_id:recoveryOrganization[s.id],reason:(recoveryReason[s.id]||'').trim(),idempotency_key:createIdempotencyKey()};
 const payload=pendingRecovery[s.id];
 saving.value=true;error.value='';
 try{
  await blsApi.recoverSpecimen(s.id,payload);
 }catch(e){
  if([400,422].includes(e.response?.status))delete pendingRecovery[s.id];
  error.value=e.apiMessage||'تعذر تسجيل الاستعادة؛ أعد المحاولة بنفس المفتاح.';
  saving.value=false;return
 }
 delete pendingRecovery[s.id];delete recoveryReason[s.id];delete recoveryOrganization[s.id];
 notice.value='تم تسجيل العثور على العينة وحجرها لإعادة التقييم المختبري.';
 try{await Promise.all([loadReview(),loadSamples()])}
 catch(e){error.value='تم تسجيل الاستعادة، لكن تعذر تحديث القوائم.'}
 finally{saving.value=false}
}
async function loadShipments(){const r=await blsApi.shipments({page:1,limit:50});shipments.value=r.data?.items||[]}
async function loadRoutes(){const r=await blsApi.routes();routes.value=r.data||[]}
async function refresh(){try{await catalogs();await Promise.all([loadSamples(),loadShipments(),loadRoutes(),loadReview()]);pending.value=await getPendingSpecimenCount(auth.user?.id)}catch(e){error.value=e.apiMessage||'تعذر تحميل البيانات أو لا توجد صلاحية للمؤسسة'}}
function applyOcrSuggestions(values) {
 const allowed = ['specimen_type_id','origin_organization_id','patient_ref','order_ref','program_code','priority','collected_at','collected_by'];
 const safeValues = Object.fromEntries(Object.entries(values).filter(([key]) => allowed.includes(key)));
 Object.assign(sample, safeValues);
 notice.value = `تم إدخال ${Object.keys(safeValues).length} حقول مقترحة من OCR. راجع كل قيمة يدوياً قبل تسجيل العينة.`;
}
async function createSample(){
 saving.value=true;error.value='';notice.value='';
 try{
  if(!pendingRegistration.value){
   if(!sample.patient_ref)throw Error('تعذر إنشاء معرف عينة عشوائي آمن؛ تحقق من دعم التشفير في المتصفح');
   pendingRegistration.value={...sample,collected_at:new Date(sample.collected_at).toISOString(),origin_device_id:await getBlsDeviceId(),idempotency_key:createIdempotencyKey(),metadata:{}}
  }
  const p=pendingRegistration.value;
  let queued=false,storageWarning=false;
  try{await enqueueSpecimen(p,auth.user?.id);queued=true}
  catch(storageError){storageWarning=true;if(!online.value)throw storageError}
  if(!online.value){
   if(!queued)throw Error('لا يمكن التسجيل دون اتصال لأن التخزين المحلي الآمن غير متاح');
   pendingRegistration.value=null;sample.patient_ref=createOpaqueSpecimenReference();sample.order_ref='';
   notice.value='حُفظت العينة محلياً بصورة مشفرة؛ ستتم مزامنتها عند عودة الاتصال بالحساب نفسه.';
  }else{
   let created;
   try{created=await blsApi.createSpecimen(p)}
   catch(e){
    if([400,422].includes(e.response?.status)){
     if(queued)await acknowledgeSpecimen(p.idempotency_key);
     pendingRegistration.value=null;
     throw e;
    }
    if(queued){
     pendingRegistration.value=null;sample.patient_ref=createOpaqueSpecimenReference();sample.order_ref='';
     if(e.response?.status===409)error.value=e.apiMessage||'يوجد تعارض في مفتاح العملية؛ احتفظنا بالطلب محلياً ولم نحذفه.';
     else notice.value='حُفظت العملية محلياً بصورة مشفرة؛ ستُعاد بنفس مفتاح منع التكرار بعد استقرار الاتصال.';
    }else{
     error.value=e.apiMessage||'تعذر الاتصال بالخادم ولم يتوفر التخزين المحلي؛ بقيت بيانات النموذج الحالية لإعادة المحاولة.';
    }
   }
   if(created){
    let acknowledged=!queued;
    if(queued){try{await acknowledgeSpecimen(p.idempotency_key)}catch{acknowledged=false}}
    pendingRegistration.value=null;sample.patient_ref=createOpaqueSpecimenReference();sample.order_ref='';samplePage.value=1;
    notice.value=(acknowledged?'تم تسجيل '+created.data.specimen_no:'سُجلت العينة في الخادم؛ بقيت نسخة المزامنة المحلية وسيُعالج تكرارها بأمان.')+(storageWarning?' (التخزين المحلي غير متاح على هذا الجهاز)':'');
    try{await loadSamples()}catch(e){error.value=e.apiMessage||'تم التسجيل، لكن تعذر تحديث قائمة العينات.'}
   }
  }
  try{pending.value=await getPendingSpecimenCount(auth.user?.id)}catch{pending.value=queued?1:0}
 }catch(e){
  error.value=e.apiMessage||e.message||'تعذر التسجيل';
 }finally{saving.value=false}
}
async function sync(){syncing.value=true;error.value='';try{const r=await flushSpecimenQueue(p=>blsApi.createSpecimen(p),auth.user?.id);pending.value=await getPendingSpecimenCount(auth.user?.id);await loadSamples();samplePage.value=1;await loadReview();notice.value=`تمت مزامنة ${r.sent}؛ العمليات المتبقية ${r.failed}`}catch(e){error.value=e.apiMessage||'فشلت المزامنة'}finally{syncing.value=false}}
async function addBarcode(){try{const r=await blsApi.specimenByBarcode(barcode.value);if(selected.value.some(x=>x.id===r.data.id))throw Error('العينة مضافة مسبقاً');selected.value.push(r.data);barcode.value=''}catch(e){error.value=e.apiMessage||e.message||'الرمز غير موجود'}}
async function createRoute(){saving.value=true;error.value='';try{await blsApi.createRoute({...route,specimen_type_id:route.specimen_type_id||null});notice.value='تم اعتماد مسار الإرسال';Object.assign(route,{sender_organization_id:'',receiver_organization_id:'',specimen_type_id:'',program_code:''});await loadRoutes()}catch(e){error.value=e.apiMessage||'تعذر اعتماد المسار'}finally{saving.value=false}}
async function deactivateRoute(r){saving.value=true;try{await blsApi.deactivateRoute(r.id);notice.value='تم إيقاف المسار';await loadRoutes()}catch(e){error.value=e.apiMessage||'تعذر إيقاف المسار'}finally{saving.value=false}}
async function setTypeStatus(t,is_active){saving.value=true;error.value='';try{await blsApi.updateSpecimenTypeStatus(t.id,{is_active});notice.value=is_active?'تمت إعادة تفعيل نوع العينة':'تم إيقاف نوع العينة؛ تبقى العينات التاريخية مرتبطة به';await catalogs()}catch(e){error.value=e.apiMessage||'تعذر تحديث حالة النوع'}finally{saving.value=false}}
async function createType(){saving.value=true;error.value='';try{const acceptance_rules=JSON.parse(typeForm.acceptance_rules_json);if(!acceptance_rules||Array.isArray(acceptance_rules)||typeof acceptance_rules!=='object'||Object.keys(acceptance_rules).length===0)throw Error('أدخل قواعد قبول فعلية ومعتمدة بصيغة JSON');const minTemp=typeForm.transport_temp_min_c===''||typeForm.transport_temp_min_c===null?null:Number(typeForm.transport_temp_min_c);const maxTemp=typeForm.transport_temp_max_c===''||typeForm.transport_temp_max_c===null?null:Number(typeForm.transport_temp_max_c);if((minTemp===null)!==(maxTemp===null))throw Error('أدخل الحدين الأدنى والأعلى للحرارة معاً');if(typeForm.requires_temperature_record&&(minTemp===null||maxTemp===null))throw Error('أدخل حدود الحرارة المعتمدة عند إلزام توثيق الحرارة');await blsApi.createSpecimenType({...typeForm,code:typeForm.code.toUpperCase(),acceptance_rules,max_transport_minutes:typeForm.max_transport_minutes?Number(typeForm.max_transport_minutes):null,transport_temp_min_c:minTemp,transport_temp_max_c:maxTemp});notice.value='تم تسجيل نوع العينة';Object.assign(typeForm,{code:'',name:'',category:'blood',matrix:'',container_type:'',transport_temp_min_c:null,transport_temp_max_c:null,max_transport_minutes:null,requires_temperature_record:false,handling_instructions:'',acceptance_rules_json:'{}'});await catalogs()}catch(e){error.value=e.apiMessage||e.message||'تعذر حفظ نوع العينة'}finally{saving.value=false}}
async function dispatch(){saving.value=true;try{if(!pendingDispatch.value){pendingDispatch.value={sender_organization_id:shipment.sender_organization_id,receiver_organization_id:shipment.receiver_organization_id,specimen_ids:selected.value.map(x=>x.id),transport_mode:'courier',courier_name:shipment.courier_name,seal_code:shipment.seal_code,notes:shipment.notes,dispatched_at:new Date().toISOString(),temperature_at_dispatch_c:shipment.temperature_at_dispatch_c,idempotency_key:createIdempotencyKey()}}const r=await blsApi.createShipment(pendingDispatch.value);notice.value='تم إنشاء '+r.data.shipment_no;pendingDispatch.value=null;selected.value=[];Object.assign(shipment,{sender_organization_id:'',receiver_organization_id:'',courier_name:'',temperature_at_dispatch_c:null,seal_code:'',notes:''});await Promise.all([loadSamples(),loadShipments()])}catch(e){if(e.response&&e.response.status<500)pendingDispatch.value=null;error.value=e.apiMessage||'تعذر إنشاء الشحنة؛ أعد المحاولة بنفس البيانات إذا كان الخطأ اتصالاً أو خادمياً'}finally{saving.value=false}}
async function receive(s){saving.value=true;try{const items=s.items.filter(x=>x.receipt_status==='pending').map(x=>{const o=outcome[x.specimen_id]||'received';return{specimen_id:x.specimen_id,outcome:o,temperature_c:receiptTemp[s.id]??null,condition_note:'',reason:o==='received'?'':(reason[x.specimen_id]||'')}});if(items.some(x=>x.outcome!=='received'&&!x.reason.trim()))throw Error('يجب كتابة سبب كل استثناء');const r=await blsApi.receiveShipment(s.id,{items,received_at:new Date().toISOString(),temperature_at_receipt_c:receiptTemp[s.id]??null});notice.value='تم استلام '+r.data.shipment_no;await Promise.all([loadSamples(),loadShipments(),loadReview()])}catch(e){error.value=e.apiMessage||e.message||'تعذر الاستلام'}finally{saving.value=false}}
async function label(s){try{const r=await blsApi.specimenLabel(s.id),url=URL.createObjectURL(r.data),a=document.createElement('a');a.href=url;a.download=s.specimen_no+'.pdf';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000)}catch(e){error.value=e.apiMessage||'تعذرت طباعة الملصق'}}
async function downloadReceipt(s){saving.value=true;error.value='';try{const r=await blsApi.shipmentReceipt(s.id,receiptPaperSize.value),url=URL.createObjectURL(r.data),a=document.createElement('a');a.href=url;a.download=s.shipment_no+'-receipt-'+receiptPaperSize.value+'.pdf';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);notice.value='تم تجهيز وصل '+s.shipment_no+' للتنزيل'}catch(e){error.value=e.apiMessage||'تعذر إنشاء أو تنزيل وصل الشحنة'}finally{saving.value=false}}
async function openReceipt(s){const preview=window.open('about:blank','_blank');if(!preview){error.value='اسمح بفتح نافذة العرض لطباعة الوصل أو استخدم زر التنزيل';return}preview.opener=null;saving.value=true;error.value='';try{const r=await blsApi.shipmentReceipt(s.id,receiptPaperSize.value),url=URL.createObjectURL(r.data);preview.location.href=url;setTimeout(()=>URL.revokeObjectURL(url),120000)}catch(e){preview.close();error.value=e.apiMessage||'تعذر فتح الوصل للطباعة'}finally{saving.value=false}}
function onlineEvent(){online.value=true;sync()}function offlineEvent(){online.value=false}
onMounted(()=>{addEventListener('online',onlineEvent);addEventListener('offline',offlineEvent);refresh()})
onBeforeUnmount(()=>{removeEventListener('online',onlineEvent);removeEventListener('offline',offlineEvent)})
</script>
