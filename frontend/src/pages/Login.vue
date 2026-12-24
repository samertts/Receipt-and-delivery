<template>
  <div class="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-white to-slate-100 p-4" :dir="direction">
    <button type="button" class="fixed top-4 right-4 gov-btn-secondary" @click="toggleLocale">{{ locale === 'ar' ? L.switchToEnglish : L.switchToArabic }}</button>
    <div class="w-full max-w-md">
      <div class="bg-white rounded-2xl shadow-xl p-8 border border-slate-200">
        <div class="text-center mb-8">
          <div class="w-16 h-16 bg-primary-900 rounded-2xl flex items-center justify-center mx-auto mb-4 shadow-lg">
            <span class="text-white text-2xl font-bold">م</span>
          </div>
          <h1 class="text-2xl font-bold text-primary-900">{{ L.appFullName }}</h1>
          <p class="text-slate-500 mt-2 text-sm">{{ L.auth.loginTitle }}</p>
        </div>
        <form v-if="!mfaChallenge" @submit.prevent="handleLogin" class="space-y-5">
          <div>
            <label class="gov-label" for="username">{{ L.auth.username }}</label>
            <input
              id="username"
              v-model="username"
              type="text"
              required
              class="gov-input"
              :placeholder="L.auth.usernamePlaceholder"
              :disabled="loading"
              autocomplete="username"
            />
          </div>
          <div>
            <label class="gov-label" for="password">{{ L.auth.password }}</label>
            <input
              id="password"
              v-model="password"
              type="password"
              required
              class="gov-input"
              :placeholder="L.auth.passwordPlaceholder"
              :disabled="loading"
              autocomplete="current-password"
            />
          </div>
          <div v-if="error" class="bg-red-50 border border-red-200 text-red-700 text-sm p-3 rounded-lg flex items-center gap-2">
            <span v-html="icons.alert"></span>
            <span>{{ error }}</span>
          </div>
          <button
            type="submit"
            :disabled="loading"
            class="w-full bg-primary-900 text-white py-2.5 rounded-lg font-medium hover:bg-primary-800 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
          >
            <span v-if="loading" class="inline-block w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></span>
            <span>{{ loading ? L.auth.loggingIn : L.auth.login }}</span>
          </button>
        </form>
        <form v-if="mfaChallenge" @submit.prevent="handleMfaVerify" class="space-y-5">
          <div v-if="error" role="alert" class="bg-red-50 border border-red-200 text-red-700 text-sm p-3 rounded-lg">{{ error }}</div>
          <div class="rounded-lg border border-blue-200 bg-blue-50 p-3 text-sm text-blue-900">
            {{ locale === 'ar' ? 'أدخل رمز المصادقة من تطبيقك لإكمال تسجيل الدخول.' : 'Enter the code from your authenticator app to complete sign-in.' }}
          </div>
          <div>
            <label class="gov-label" for="mfa-code">{{ recoveryMode ? (locale === 'ar' ? 'رمز الاسترداد' : 'Recovery code') : (locale === 'ar' ? 'رمز المصادقة' : 'Authenticator code') }}</label>
            <input
              id="mfa-code"
              v-model="mfaCode"
              :type="'text'"
              required
              :minlength="recoveryMode ? 32 : 6"
              :maxlength="recoveryMode ? 39 : 6"
              :inputmode="recoveryMode ? 'text' : 'numeric'"
              autocomplete="one-time-code"
              class="gov-input"
              :placeholder="recoveryMode ? 'XXXX-XXXX-XXXX-XXXX-XXXX-XXXX-XXXX-XXXX' : '000000'"
              :disabled="loading"
            />
          </div>
          <button
            type="submit"
            :disabled="loading"
            class="w-full bg-primary-900 text-white py-2.5 rounded-lg font-medium disabled:opacity-50"
          >
            {{ loading ? (locale === 'ar' ? 'جارٍ التحقق...' : 'Verifying...') : (locale === 'ar' ? 'تحقق وتسجيل الدخول' : 'Verify and sign in') }}
          </button>
          <button type="button" class="w-full text-sm text-primary-900 underline" @click="toggleRecovery">
            {{ recoveryMode ? (locale === 'ar' ? 'استخدام رمز المصادقة' : 'Use authenticator code') : (locale === 'ar' ? 'استخدام رمز الاسترداد' : 'Use a recovery code') }}
          </button>
          <button type="button" class="w-full text-sm text-slate-500" @click="cancelMfa" :disabled="loading">
            {{ locale === 'ar' ? 'العودة لتسجيل الدخول' : 'Back to sign in' }}
          </button>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { ICONS } from '../composables/useIcons'
import { L, useLocale } from '../composables/useLocale'

const router = useRouter()
const auth = useAuthStore()
const icons = ICONS
const { locale, direction, toggleLocale } = useLocale()

const username = ref('')
const password = ref('')
const error = ref(null)
const loading = ref(false)
const mfaChallenge = ref('')
const mfaCode = ref('')
const recoveryMode = ref(false)

async function handleLogin() {
  error.value = null
  loading.value = true
  try {
    const result = await auth.login(username.value, password.value)
    if (result?.mfaRequired) {
      mfaChallenge.value = result.challengeToken
      password.value = ''
      return
    }
    router.push(auth.mfaEnrollmentRequired ? '/profile' : '/dashboard')
  } catch (e) {
    error.value = e.apiMessage || e.response?.data?.message || e.response?.data?.detail || L.auth.loginFailed
  } finally {
    loading.value = false
  }
}

async function handleMfaVerify() {
  error.value = null
  loading.value = true
  try {
    const payload = recoveryMode.value
      ? { recovery_code: mfaCode.value.trim() }
      : { code: mfaCode.value.trim() }
    await auth.verifyMfaLogin(mfaChallenge.value, payload)
    router.push('/dashboard')
  } catch (e) {
    error.value = e.apiMessage || e.response?.data?.message || L.auth.loginFailed
  } finally {
    loading.value = false
  }
}

function toggleRecovery() {
  recoveryMode.value = !recoveryMode.value
  mfaCode.value = ''
  error.value = null
}

function cancelMfa() {
  mfaChallenge.value = ''
  mfaCode.value = ''
  recoveryMode.value = false
  error.value = null
}

</script>
