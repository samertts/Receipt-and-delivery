<template>
<main dir="rtl" class="mx-auto max-w-3xl space-y-5">
 <header><h1 class="text-2xl font-bold">الملف الشخصي وأمان الحساب</h1><p class="mt-1 text-sm text-slate-500">بيانات الحساب وتغيير كلمة المرور.</p></header>
 <section class="rounded-xl border bg-white p-5 space-y-3">
  <h2 class="font-semibold">بيانات الحساب</h2>
  <dl class="grid gap-3 sm:grid-cols-2 text-sm"><div><dt class="text-slate-500">الاسم</dt><dd class="font-medium">{{auth.user?.full_name||'—'}}</dd></div><div><dt class="text-slate-500">اسم المستخدم</dt><dd class="font-mono">{{auth.user?.username||'—'}}</dd></div><div><dt class="text-slate-500">الدور</dt><dd>{{roleLabel(auth.user?.role)}}</dd></div><div><dt class="text-slate-500">المؤسسة</dt><dd class="font-mono">{{auth.user?.organization_id||'غير محددة'}}</dd></div></dl>
 </section>
 <section v-if="auth.user?.must_change_password" role="alert" class="rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
  <strong>إجراء إلزامي قبل استخدام النظام</strong>
  <p class="mt-1">هذا حساب جديد بكلمة مرور مؤقتة. يجب تعيين كلمة مرور شخصية قبل فتح العينات أو التقارير أو أي وظيفة تشغيلية.</p>
 </section>
 <section class="rounded-xl border bg-white p-5">
  <h2 class="mb-3 font-semibold">{{auth.user?.must_change_password?'تعيين كلمة المرور الشخصية':'تغيير كلمة المرور'}}</h2>
  <p v-if="error" role="alert" class="mb-3 rounded bg-red-50 p-3 text-sm text-red-700">{{error}}</p><p v-if="notice" role="status" class="mb-3 rounded bg-emerald-50 p-3 text-sm text-emerald-700">{{notice}}</p>
  <form @submit.prevent="change" class="grid gap-3">
   <label class="text-sm">كلمة المرور الحالية<input v-model="current" type="password" required autocomplete="current-password" class="mt-1 w-full rounded border p-2"/></label>
   <label class="text-sm">كلمة المرور الجديدة<input v-model="next" type="password" required minlength="8" maxlength="128" autocomplete="new-password" class="mt-1 w-full rounded border p-2"/></label>
   <label class="text-sm">تأكيد كلمة المرور الجديدة<input v-model="confirm" type="password" required minlength="8" maxlength="128" autocomplete="new-password" class="mt-1 w-full rounded border p-2"/></label>
   <p class="text-xs text-slate-500">استخدم كلمة مرور طويلة وفريدة، تتضمن حرفاً كبيراً وصغيراً ورقماً ورمزاً خاصاً.</p>
   <button :disabled="saving" class="w-fit rounded-lg bg-blue-700 px-5 py-2 text-sm text-white disabled:opacity-50">{{saving?'جارٍ التحديث...':'تحديث كلمة المرور'}}</button>
  </form>
 </section>
</main>
</template>
<script setup>
import {ref} from 'vue'
import {useAuthStore} from '../stores/auth'
const auth=useAuthStore(),current=ref(''),next=ref(''),confirm=ref(''),saving=ref(false),error=ref(''),notice=ref('')
function roleLabel(r){return ({admin:'مدير النظام',supervisor:'مشرف',user:'موظف تشغيل',auditor:'مدقق'})[r]||'—'}
async function change(){error.value='';notice.value='';if(next.value!==confirm.value){error.value='كلمتا المرور الجديدتان غير متطابقتين.';return}if(current.value===next.value){error.value='يجب اختيار كلمة مرور مختلفة عن الحالية.';return}saving.value=true;try{await auth.changePassword(current.value,next.value);current.value='';next.value='';confirm.value='';notice.value='تم تغيير كلمة المرور بنجاح.'}catch(e){error.value=e.apiMessage||'تعذر تغيير كلمة المرور.'}finally{saving.value=false}}
</script>