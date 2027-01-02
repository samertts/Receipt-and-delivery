import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import { authApi } from '../api'
import { clearSession, getSessionUser, setSession } from '../api/tokenStore'
import { cacheOfflineProfile, readOfflineProfile, clearOfflineProfile } from '../offline/blsQueue'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(getSessionUser())
  // Kept as empty compatibility refs for components that only inspect store shape.
  const token = ref('')
  const refreshToken = ref('')
  const permissions = ref(user.value?.permissions || [])
  const roles = ref(user.value?.roles || [])
  const sessionLoaded = ref(false)
  const mfaEnrollmentRequired = ref(false)

  const isAuthenticated = computed(() => !!user.value)
  const isAdmin = computed(() => user.value?.role === 'admin')
  const userRole = computed(() => user.value?.role || '')

  function applyProfile(profile, persistOffline = true) {
    user.value = profile
    permissions.value = profile?.permissions || []
    roles.value = profile?.roles || []
    mfaEnrollmentRequired.value = ['admin', 'supervisor'].includes(profile?.role) && profile?.mfa_enabled !== true
    setSession({ user: user.value })
    if (persistOffline) cacheOfflineProfile(profile).catch(() => {})
    return profile
  }

  async function login(username, password) {
    const response = await authApi.login({ username, password })
    if (response.data?.mfa_required) {
      mfaEnrollmentRequired.value = false
      return { mfaRequired: true, challengeToken: response.data.challenge_token }
    }
    mfaEnrollmentRequired.value = !!response.data?.mfa_enrollment_required
    return loadProfile(true)
  }

  async function verifyMfaLogin(challengeToken, payload) {
    await authApi.verifyMfaLogin({ challenge_token: challengeToken, ...payload })
    mfaEnrollmentRequired.value = false
    return loadProfile(true)
  }

  async function refresh() {
    try {
      await authApi.refresh()
      return loadProfile(true)
    } catch (error) {
      if (!error.response || error.response.status >= 500) {
        try {
          const cached = await readOfflineProfile()
          if (cached) return applyProfile(cached, false)
        } catch {
          // Offline profile storage may be unavailable; fail closed below.
        }
      }
      await logout(false)
      return null
    }
  }

  function hasPermission(permission) {
    return permissions.value.includes(permission)
  }

  function hasAnyPermission(required) {
    return required.some((permission) => hasPermission(permission))
  }

  async function loadProfile(force = false) {
    if (sessionLoaded.value && !force) return user.value
    try {
      const response = await authApi.me()
      return applyProfile(response.data)
    } catch (error) {
      if (!error.response || error.response.status >= 500) {
        try {
          const cached = await readOfflineProfile()
          if (cached) return applyProfile(cached, false)
        } catch {
          // No usable offline profile; clear local authorization state.
        }
      }
      user.value = null
      permissions.value = []
      roles.value = []
      clearSession()
      await clearOfflineProfile().catch(() => {})
      throw error
    } finally {
      sessionLoaded.value = true
    }
  }

  async function logout(notifyServer = true) {
    if (notifyServer) {
      try {
        await authApi.logout()
      } catch {
        // Server logout is best-effort; local state is always cleared.
      }
    }
    user.value = null
    permissions.value = []
    roles.value = []
    token.value = ''
    refreshToken.value = ''
    sessionLoaded.value = true
    mfaEnrollmentRequired.value = false
    clearSession()
    await clearOfflineProfile().catch(() => {})
  }

  async function changePassword(currentPassword, newPassword) {
    await authApi.changePassword({ current_password: currentPassword, new_password: newPassword })
    // Password changes increment token_version and revoke every existing session.
    await logout(false)
  }

  return { user, token, refreshToken, permissions, roles, sessionLoaded, mfaEnrollmentRequired, isAuthenticated, isAdmin, userRole, hasPermission, hasAnyPermission, loadProfile, login, verifyMfaLogin, refresh, logout, changePassword }
})
