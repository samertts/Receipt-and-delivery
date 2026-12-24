<template>
  <section class="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3" dir="rtl">
    <div class="flex flex-wrap items-start justify-between gap-2">
      <div>
        <h3 class="font-semibold">قراءة النموذج بالكاميرا أو الصورة (OCR)</h3>
        <p class="mt-1 text-xs text-slate-500">استخراج محلي للعربية والإنجليزية. لا تُرسل الصورة أو النص إلى الخادم.</p>
      </div>
      <span class="rounded bg-emerald-50 px-2 py-1 text-xs text-emerald-800">على جهازك</span>
    </div>
    <label class="block text-sm">
      <span class="mb-1 block">التقط صورة للنموذج أو اختر صورة محفوظة</span>
      <input
        type="file"
        accept="image/jpeg,image/png,image/webp"
        capture="environment"
        :disabled="processing"
        class="block w-full rounded border bg-white p-2 text-sm"
        @change="selectImage"
      />
    </label>
    <p v-if="selectedName" class="text-xs text-slate-600">الصورة المحددة: {{ selectedName }}</p>
    <div class="flex flex-wrap gap-2">
      <button type="button" @click="runOcr" :disabled="!file || processing" class="rounded bg-blue-700 px-4 py-2 text-sm text-white disabled:opacity-50">
        {{ processing ? 'جارٍ التحليل محلياً…' : 'استخراج النص' }}
      </button>
      <button v-if="result" type="button" @click="clearResult" class="rounded border px-4 py-2 text-sm">مسح النتيجة</button>
    </div>
    <div v-if="processing" class="space-y-1" aria-live="polite">
      <p class="text-xs text-slate-600">{{ progress.status }}</p>
      <progress class="h-2 w-full" max="1" :value="progress.progress"></progress>
      <p class="text-xs text-slate-500">قد يستغرق التحليل وقتاً أطول على الأجهزة محدودة الذاكرة. لا تغلق الصفحة.</p>
    </div>
    <p v-if="error" role="alert" class="rounded border border-red-200 bg-red-50 p-2 text-sm text-red-700">{{ error }}</p>
    <div v-if="result" class="space-y-2">
      <div class="flex flex-wrap gap-3 text-xs text-slate-600">
        <span>الثقة التقريبية: {{ result.confidence }}%</span>
        <span>الكلمات: {{ result.wordsDetected }}</span>
        <span>المعالجة: محلية</span>
      </div>
      <label class="block text-sm font-medium">النص المستخرج — راجعه يدوياً قبل استخدامه
        <textarea v-model="result.text" rows="7" class="mt-1 w-full rounded border bg-white p-3 text-sm leading-6" spellcheck="false"></textarea>
      </label>
      <p class="text-xs text-amber-700">OCR قد يخطئ في الأرقام والأسماء والتواريخ. لا تعتمد النص تلقائياً ولا تستخدمه لاتخاذ قرار قبول أو رفض عينة.</p>
      <div v-if="suggestions.suggestions.length" class="rounded-lg border bg-white p-3 space-y-2">
        <p class="text-sm font-semibold">حقول مقترحة من النص المسمّى</p>
        <ul class="space-y-1 text-sm">
          <li v-for="item in suggestions.suggestions" :key="item.key" class="flex flex-wrap justify-between gap-2">
            <span>{{ item.label }}</span>
            <span class="font-medium">{{ item.value }} <span class="text-xs text-slate-500">({{ Math.round(item.confidence * 100) }}%)</span></span>
          </li>
        </ul>
        <p class="text-xs text-slate-500">النسبة تقدير لمطابقة قاعدة الحقل، وليست ضماناً لصحة قراءة OCR. لا تُستخرج أسماء المرضى أو أرقامهم الوطنية.</p>
        <button type="button" @click="applySuggestions" class="rounded bg-emerald-700 px-3 py-2 text-sm text-white">تطبيق الحقول المقترحة للمراجعة</button>
      </div>
    </div>
    <p class="text-xs text-slate-500">يتطلب تنزيل محرك ونماذج اللغة أول مرة. تُخزّن موارد OCR مؤقتاً على الجهاز لتقليل التنزيل وإتاحة الاستخدام دون اتصال بعد اكتمال التحميل الأول. لا يدعم PDF مباشرة؛ استخدم صورة للصفحة.</p>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'
import { recognizeLocalImage } from '../services/localOcr'
import { extractSpecimenSuggestions } from '../services/specimenOcrExtraction'

const props = defineProps({
  specimenTypes: { type: Array, default: () => [] },
  organizations: { type: Array, default: () => [] },
})
const emit = defineEmits(['apply'])
const suggestions = computed(() => extractSpecimenSuggestions(result.value?.text || '', {
  specimenTypes: props.specimenTypes,
  organizations: props.organizations,
}))

function applySuggestions() {
  if (Object.keys(suggestions.value.values).length) emit('apply', suggestions.value.values)
}

const file = ref(null)
const selectedName = ref('')
const processing = ref(false)
const error = ref('')
const result = ref(null)
const progress = ref({ status: '', progress: 0 })

function selectImage(event) {
  const chosen = event.target.files?.[0] || null
  file.value = chosen
  selectedName.value = chosen?.name || ''
  result.value = null
  error.value = ''
  progress.value = { status: '', progress: 0 }
}

async function runOcr() {
  if (!file.value || processing.value) return
  processing.value = true
  error.value = ''
  result.value = null
  try {
    result.value = await recognizeLocalImage(file.value, (next) => {
      progress.value = next
    })
  } catch (cause) {
    error.value = cause?.message || 'تعذر تشغيل OCR على هذا الجهاز'
  } finally {
    processing.value = false
  }
}

function clearResult() {
  result.value = null
  error.value = ''
  progress.value = { status: '', progress: 0 }
}
</script>
