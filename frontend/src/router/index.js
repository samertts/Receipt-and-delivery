import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  { path: '/', name: 'Login', component: () => import('../pages/Login.vue'), meta: { guest: true } },
  { path: '/forbidden', name: 'Forbidden', component: () => import('../pages/Forbidden.vue'), meta: { requiresAuth: true } },
  { path: '/devices', name: 'Devices', component: () => import('../pages/Devices.vue'), meta: { requiresAuth: true, permission: 'use_devices' } },
  { path: '/specimens', name: 'Specimens', component: () => import('../pages/Specimens.vue'), meta: { requiresAuth: true, permission: 'view_specimens' } },
  { path: '/specimen-reports', name: 'SpecimenReports', component: () => import('../pages/SpecimenReports.vue'), meta: { requiresAuth: true, permission: 'view_specimens' } },
  { path: '/form-templates', name: 'FormTemplates', component: () => import('../pages/FormTemplates.vue'), meta: { requiresAuth: true, permission: 'view_specimens' } },
  { path: '/users', name: 'Users', component: () => import('../pages/Users.vue'), meta: { requiresAuth: true, permission: 'view_users' } },
  { path: '/dashboard', name: 'Dashboard', component: () => import('../pages/BlsDashboard.vue'), meta: { requiresAuth: true, permission: 'view_dashboard' } },
  { path: '/newtransaction', redirect: '/specimens' },
  { path: '/transactionslist', redirect: '/specimens' },
  { path: '/transactiondetails', redirect: '/specimens' },
  { path: '/reports', redirect: '/specimen-reports' },
  { path: '/organizations', name: 'Organizations', component: () => import('../pages/Organizations.vue'), meta: { requiresAuth: true, permission: 'view_organizations' } },
  { path: '/profile', name: 'Profile', component: () => import('../pages/Profile.vue'), meta: { requiresAuth: true } },
  { path: '/settings', redirect: '/profile' },
  { path: '/auditlogs', name: 'AuditLogs', component: () => import('../pages/AuditLogs.vue'), meta: { requiresAuth: true, permission: 'view_audit_logs' } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to, from, next) => {
  const auth = useAuthStore()
  if (!auth.sessionLoaded) {
    try {
      await auth.loadProfile()
    } catch {
      // No active cookie session; protected routes will be denied below.
    }
  }
  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    next('/')
    return
  }
  if (auth.isAuthenticated && auth.user?.must_change_password && to.name !== 'Profile') {
    next({ name: 'Profile', query: { required: '1' } })
    return
  }
  if (to.meta.guest && auth.isAuthenticated) {
    next('/dashboard')
    return
  }
  if (to.meta.permission && !auth.hasPermission(to.meta.permission)) {
    next({ name: 'Forbidden' })
    return
  }
  next()
})

export default router
