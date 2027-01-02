<template>
<main :dir="direction" class="mx-auto max-w-3xl space-y-5">
 <header>
  <h1 class="text-2xl font-bold">{{ locale === 'ar' ? 'الملف الشخصي وأمان الحساب' : 'Profile and account security' }}</h1>
  <p class="mt-1 text-sm text-slate-500">{{ locale === 'ar' ? 'بيانات الحساب وإجراءات حماية الدخول.' : 'Account details and sign-in security controls.' }}</p>
 </header>
 <section class="rounded-xl border bg-white p-5 space-y-3">
  <h2 class="font-semibold">{{ locale === 'ar' ? 'بيانات الحساب' : 'Account details' }}</h2>
  <dl class="grid gap-3 sm:grid-cols-2 text-sm">
   <div><dt class="text-slate-500">{{ locale === 'ar' ? 'الاسم' : 'Name' }}</dt><dd class="font-medium">{{auth.user?.full_name||'—'}}</dd></div>
   <div><dt class="text-slate-500">{{ locale === 'ar' ? 'اسم المستخدم' : 'Username' }}</dt><dd class="font-mono">{{auth.user?.username||'—'}}</dd></div>
   <div><dt class="text-slate-500">{{ locale === 'ar' ? 'الدور' : 'Role' }}</dt><dd>{{roleLabel(auth.user?.role)}}</dd></div>
   <div><dt class="text-slate-500">{{ locale === 'ar' ? 'المؤسسة' : 'Organization' }}</dt><dd class="font-mono">{{auth.user?.organization_id||'—'}}</dd></div>
  </dl>
 </section>
 <section v-if="auth.user?.must_change_password" role="alert" class="rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
  <strong>{{ locale === 'ar' ? 'إجراء إلزامي قبل استخدام النظام' : 'Required before using the system' }}</strong>
  <p class="mt-1">{{ locale === 'ar' ? 'هذا حساب جديد بكلمة مرور مؤقتة. يجب تعيين كلمة مرور شخصية قبل فتح العينات أو التقارير أو أي وظيفة تشغيلية.' : 'This account has a temporary password. Set a personal password before accessing specimens, reports or operational functions.' }}</p>
 </section>
 <section class="rounded-xl border bg-white p-5">
  <h2 class="mb-3 font-semibold">{{auth.user?.must_change_password?(locale==='ar'?'تعيين كلمة المرور الشخصية':'Set personal password'):(locale==='ar'?'تغيير كلمة المرور':'Change password')}}</h2>
  <p v-if="error" role="alert" class="mb-3 rounded bg-red-50 p-3 text-sm text-red-700">{{error}}</p>
  <p v-if="notice" role="status" class="mb-3 rounded bg-emerald-50 p-3 text-sm text-emerald-700">{{notice}}</p>
  <form @submit.prevent="change" class="grid gap-3">
   <label class="text-sm">{{ locale==='ar'?'كلمة المرور الحالية':'Current password' }}<input v-model="current" type="password" required autocomplete="current-password" class="mt-1 w-full rounded border p-2"/></label>
   <label class="text-sm">{{ locale==='ar'?'كلمة المرور الجديدة':'New password' }}<input v-model="next" type="password" required minlength="8" maxlength="128" autocomplete="new-password" class="mt-1 w-full rounded border p-2"/></label>
   <label class="text-sm">{{ locale==='ar'?'تأكيد كلمة المرور الجديدة':'Confirm new password' }}<input v-model="confirm" type="password" required minlength="8" maxlength="128" autocomplete="new-password" class="mt-1 w-full rounded border p-2"/></label>
   <p class="text-xs text-slate-500">{{ locale==='ar'?'استخدم كلمة مرور طويلة وفريدة، تتضمن حرفاً كبيراً وصغيراً ورقماً ورمزاً خاصاً.':'Use a long, unique password with upper/lowercase letters, a number and a symbol.' }}</p>
   <button :disabled="saving" class="w-fit rounded-lg bg-blue-700 px-5 py-2 text-sm text-white disabled:opacity-50">{{saving?(locale==='ar'?'جارٍ التحديث...':'Updating...'):(locale==='ar'?'تحديث كلمة المرور':'Update password')}}</button>
  </form>
 </section>
 <section class="rounded-xl border bg-white p-5 space-y-4">
  <div class="flex flex-wrap items-center justify-between gap-2">
   <div>
    <h2 class="font-semibold">{{ locale==='ar'?'المصادقة الثنائية (TOTP)':'Two-factor authentication (TOTP)' }}</h2>
    <p class="mt-1 text-sm text-slate-500">{{ locale==='ar'?'تضيف رمزاً مؤقتاً من تطبيق مصادقة عند تسجيل الدخول. مطلوبة للمديرين والمشرفين.':'Use a time-based code from an authenticator app when signing in. Required for administrators and supervisors.' }}</p>
   </div>
   <span class="rounded-full px-3 py-1 text-xs font-medium" :class="mfaEnabled?'bg-emerald-100 text-emerald-800':'bg-amber-100 text-amber-800'">{{mfaEnabled?(locale==='ar'?'مفعّلة':'Enabled'):(locale==='ar'?'غير مفعّلة':'Not enabled')}}</span>
  </div>
  <p v-if="mfaError" role="alert" class="rounded bg-red-50 p-3 text-sm text-red-700">{{mfaError}}</p>
  <div v-if="!mfaEnabled && !enrollment" class="grid max-w-md gap-2">
   <label class="text-sm">{{ locale==='ar'?'أعد إدخال كلمة المرور الحالية لتأكيد هويتك':'Re-enter your current password to confirm your identity' }}
    <input v-model="mfaCurrentPassword" type="password" autocomplete="current-password" required maxlength="128" class="mt-1 w-full rounded border p-2"/>
   </label>
   <button type="button" @click="startEnrollment" :disabled="mfaLoading || auth.user?.must_change_password || !mfaCurrentPassword" class="w-fit rounded-lg bg-blue-700 px-4 py-2 text-sm text-white disabled:opacity-50">
    {{mfaLoading?(locale==='ar'?'جارٍ الإعداد...':'Preparing...'):(locale==='ar'?'تأكيد كلمة المرور وبدء الإعداد':'Verify password and begin setup')}}
   </button>
  </div>
  <div v-if="enrollment" class="grid gap-4 sm:grid-cols-[180px_1fr]">
   <img :src="enrollment.qr_data_url" alt="TOTP enrollment QR code" class="h-44 w-44 border bg-white p-2"/>
   <div class="space-y-2 text-sm">
    <p>{{ locale==='ar'?'امسح الرمز باستخدام تطبيق مثل Aegis أو Google Authenticator أو Microsoft Authenticator.':'Scan with an authenticator app such as Aegis, Google Authenticator or Microsoft Authenticator.' }}</p>
    <p>{{ locale==='ar'?'إذا تعذر المسح، أدخل المفتاح يدوياً:':'If scanning fails, enter this setup key manually:' }}</p>
    <code dir="ltr" class="block break-all rounded bg-slate-100 p-2 font-mono">{{enrollment.secret}}</code>
    <label class="block">{{ locale==='ar'?'رمز التحقق المكوّن من 6 أرقام':'6-digit verification code' }}
     <input v-model="mfaCode" inputmode="numeric" autocomplete="one-time-code" maxlength="6" minlength="6" class="mt-1 w-full rounded border p-2 font-mono" placeholder="000000"/>
    </label>
    <button type="button" @click="verifyEnrollment" :disabled="mfaLoading || mfaCode.length!==6" class="rounded-lg bg-blue-700 px-4 py-2 text-white disabled:opacity-50">{{ locale==='ar'?'تأكيد وتفعيل':'Verify and enable' }}</button>
   </div>
  </div>
  <div v-if="mfaEnabled && !enrollment" class="grid max-w-md gap-2 border-t pt-4">
   <h3 class="font-semibold">{{ locale==='ar'?'تدوير رموز الاسترداد':'Rotate recovery codes' }}</h3>
   <p class="text-xs text-slate-500">{{ locale==='ar'?'يتطلب كلمة المرور الحالية ورمز مصادقة جديداً أو رمز استرداد غير مستخدم. سيؤدي ذلك إلى إبطال كل الرموز القديمة والجلسات السابقة.':'Requires your current password and a fresh authenticator code or unused recovery code. All previous recovery codes and sessions will be invalidated.' }}</p>
   <label class="text-sm">{{ locale==='ar'?'كلمة المرور الحالية':'Current password' }}
    <input v-model="rotatePassword" type="password" autocomplete="current-password" maxlength="128" class="mt-1 w-full rounded border p-2"/>
   </label>
   <label class="text-sm">{{ locale==='ar'?'رمز المصادقة (6 أرقام)':'Authenticator code (6 digits)' }}
    <input v-model="rotateCode" inputmode="numeric" maxlength="6" class="mt-1 w-full rounded border p-2 font-mono" placeholder="000000"/>
   </label>
   <label class="text-sm">{{ locale==='ar'?'أو رمز استرداد غير مستخدم':'Or an unused recovery code' }}
    <input v-model="rotateRecoveryCode" maxlength="39" class="mt-1 w-full rounded border p-2 font-mono" placeholder="XXXX-XXXX-XXXX-XXXX-XXXX-XXXX-XXXX-XXXX"/>
   </label>
   <button type="button" @click="rotateRecoveryCodes" :disabled="mfaLoading || !rotatePassword || (!!rotateCode === !!rotateRecoveryCode)" class="w-fit rounded-lg border border-blue-700 px-4 py-2 text-sm text-blue-800 disabled:opacity-50">
    {{ locale==='ar'?'التحقق وإصدار رموز جديدة':'Verify and issue new codes' }}
   </button>
  </div>
  <div v-if="recoveryCodes.length" class="rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950 space-y-2">
   <strong>{{ locale==='ar'?'رموز الاسترداد — تظهر مرة واحدة فقط':'Recovery codes — shown only once' }}</strong>
   <p>{{ locale==='ar'?'احفظها في مكان آمن خارج هذا الجهاز. كل رمز يستخدم مرة واحدة عند فقدان تطبيق المصادقة.':'Store these securely outside this device. Each code can be used once if you lose access to your authenticator.' }}</p>
   <div class="grid grid-cols-2 gap-2 sm:grid-cols-3" dir="ltr"><code v-for="code in recoveryCodes" :key="code" class="rounded bg-white p-2 text-center font-mono">{{code}}</code></div>
   <button type="button" @click="copyRecoveryCodes" class="rounded border border-amber-700 px-3 py-1.5">{{ locale==='ar'?'نسخ الرموز':'Copy codes' }}</button>
   <button type="button" @click="recoveryCodes=[]" class="ms-2 rounded border px-3 py-1.5">{{ locale==='ar'?'إخفاء الرموز':'Hide codes' }}</button>
  </div>
 </section>
</main>
</template>
<script setup>
import {onMounted,ref} from 'vue'
import {useAuthStore} from '../stores/auth'
import {useRouter} from 'vue-router'
import {authApi} from '../api'
import {useLocale} from '../composables/useLocale'
const auth=useAuthStore(),router=useRouter()
const {locale,direction}=useLocale()
const current=ref(''),next=ref(''),confirm=ref(''),saving=ref(false),error=ref(''),notice=ref('')
const mfaEnabled=ref(false),mfaLoading=ref(false),mfaError=ref(''),enrollment=ref(null),mfaCode=ref(''),mfaCurrentPassword=ref(''),recoveryCodes=ref([]),rotatePassword=ref(''),rotateCode=ref(''),rotateRecoveryCode=ref('')
function roleLabel(r){return ({admin:locale.value==='ar'?'مدير النظام':'Administrator',supervisor:locale.value==='ar'?'مشرف':'Supervisor',user:locale.value==='ar'?'موظف تشغيل':'Operator',auditor:locale.value==='ar'?'مدقق':'Auditor'})[r]||'—'}
async function change(){error.value='';notice.value='';if(next.value!==confirm.value){error.value=locale.value==='ar'?'كلمتا المرور الجديدتان غير متطابقتين.':'New passwords do not match.';return}if(current.value===next.value){error.value=locale.value==='ar'?'يجب اختيار كلمة مرور مختلفة عن الحالية.':'Choose a password different from the current one.';return}saving.value=true;try{await auth.changePassword(current.value,next.value);current.value='';next.value='';confirm.value='';notice.value=locale.value==='ar'?'تم تغيير كلمة المرور. سجّل الدخول مجدداً.':'Password changed. Please sign in again.';await router.replace('/')}catch(e){error.value=e.apiMessage|| (locale.value==='ar'?'تعذر تغيير كلمة المرور.':'Could not change password.')}finally{saving.value=false}}
async function loadMfaStatus(){try{const response=await authApi.mfaStatus();mfaEnabled.value=!!response.data?.enabled}catch(e){mfaError.value=e.apiMessage||'Unable to load MFA status'}}
async function startEnrollment(){mfaLoading.value=true;mfaError.value='';try{const response=await authApi.mfaEnrollStart({current_password:mfaCurrentPassword.value});enrollment.value=response.data;mfaCode.value='';mfaCurrentPassword.value=''}catch(e){mfaError.value=e.apiMessage||'Could not start MFA enrollment'}finally{mfaLoading.value=false}}
async function verifyEnrollment(){mfaLoading.value=true;mfaError.value='';try{const response=await authApi.mfaEnrollVerify({code:mfaCode.value});mfaEnabled.value=true;recoveryCodes.value=response.data?.recovery_codes||[];enrollment.value=null;mfaCode.value='';await auth.loadProfile(true)}catch(e){mfaError.value=e.apiMessage||'MFA verification failed'}finally{mfaLoading.value=false}}
async function rotateRecoveryCodes(){
 mfaLoading.value=true;mfaError.value='';
 try{
  const payload={current_password:rotatePassword.value};
  if(rotateCode.value)payload.code=rotateCode.value;
  if(rotateRecoveryCode.value)payload.recovery_code=rotateRecoveryCode.value;
  const response=await authApi.mfaRotateRecoveryCodes(payload);
  recoveryCodes.value=response.data?.recovery_codes||[];
  rotatePassword.value='';rotateCode.value='';rotateRecoveryCode.value='';
  await auth.loadProfile(true);
 }catch(e){mfaError.value=e.apiMessage||(locale.value==='ar'?'تعذر تدوير رموز الاسترداد.':'Could not rotate recovery codes.')}
 finally{mfaLoading.value=false}
}
async function copyRecoveryCodes(){try{await navigator.clipboard.writeText(recoveryCodes.value.join('\n'))}catch{mfaError.value=locale.value==='ar'?'تعذر النسخ؛ انسخ الرموز يدوياً.':'Copy failed; copy the codes manually.'}}
onMounted(loadMfaStatus)
</script>
