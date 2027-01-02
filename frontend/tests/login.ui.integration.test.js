import { createPinia, setActivePinia } from 'pinia'
import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const routerPush = vi.hoisted(() => vi.fn())

vi.mock('vue-router', () => ({
  useRouter: () => ({ push: routerPush }),
}))

import Login from '../src/pages/Login.vue'
import { authApi } from '../src/api'

function mountLogin() {
  const pinia = createPinia()
  setActivePinia(pinia)
  return mount(Login, {
    global: {
      plugins: [pinia],
    },
  })
}

function mockAuthenticatedProfile() {
  vi.spyOn(authApi, 'me').mockResolvedValue({
    data: {
      username: 'staff-user',
      role: 'user',
      mfa_enabled: true,
      permissions: [],
      roles: [],
      role_permissions: {},
    },
  })
}

async function submitPasswordLogin(wrapper) {
  await wrapper.get('#username').setValue('staff-user')
  await wrapper.get('#password').setValue('Correct@123')
  await wrapper.get('form').trigger('submit.prevent')
  await flushPromises()
}

describe('login page UI/API integration', () => {
  beforeEach(() => {
    routerPush.mockReset()
    vi.restoreAllMocks()
  })

  it('submits credentials through the API and navigates after success', async () => {
    vi.spyOn(authApi, 'login').mockResolvedValue({ data: { authenticated: true } })
    mockAuthenticatedProfile()

    const wrapper = mountLogin()
    await wrapper.get('#username').setValue('admin')
    await wrapper.get('#password').setValue('Admin@123')
    await wrapper.get('form').trigger('submit.prevent')
    await flushPromises()

    expect(authApi.login).toHaveBeenCalledWith({ username: 'admin', password: 'Admin@123' })
    expect(routerPush).toHaveBeenCalledWith('/dashboard')
    expect(wrapper.text()).not.toContain('فشل تسجيل الدخول')
  })

  it('renders the normalized Backend error message and re-enables the form', async () => {
    const error = new Error('invalid credentials')
    error.apiMessage = 'اسم المستخدم أو كلمة المرور غير صحيحة'
    vi.spyOn(authApi, 'login').mockRejectedValue(error)

    const wrapper = mountLogin()
    await wrapper.get('#username').setValue('wrong')
    await wrapper.get('#password').setValue('Wrong@123')
    await wrapper.get('form').trigger('submit.prevent')
    await flushPromises()

    expect(wrapper.text()).toContain('اسم المستخدم أو كلمة المرور غير صحيحة')
    expect(wrapper.get('button[type="submit"]').attributes('disabled')).toBeUndefined()
    expect(routerPush).not.toHaveBeenCalled()
  })

  it('requires a TOTP challenge before navigating to the authenticated area', async () => {
    vi.spyOn(authApi, 'login').mockResolvedValue({
      data: { mfa_required: true, challenge_token: 'short-lived-challenge' },
    })
    const verify = vi.spyOn(authApi, 'verifyMfaLogin').mockResolvedValue({ data: { authenticated: true } })
    mockAuthenticatedProfile()

    const wrapper = mountLogin()
    await submitPasswordLogin(wrapper)

    expect(wrapper.find('#password').exists()).toBe(false)
    expect(wrapper.get('#mfa-code').exists()).toBe(true)
    expect(routerPush).not.toHaveBeenCalled()

    await wrapper.get('#mfa-code').setValue('123456')
    await wrapper.get('form').trigger('submit.prevent')
    await flushPromises()

    expect(verify).toHaveBeenCalledWith({
      challenge_token: 'short-lived-challenge',
      code: '123456',
    })
    expect(routerPush).toHaveBeenCalledWith('/dashboard')
  })

  it('supports a one-time recovery code when the authenticator is unavailable', async () => {
    vi.spyOn(authApi, 'login').mockResolvedValue({
      data: { mfa_required: true, challenge_token: 'recovery-challenge' },
    })
    const verify = vi.spyOn(authApi, 'verifyMfaLogin').mockResolvedValue({ data: { authenticated: true } })
    mockAuthenticatedProfile()

    const wrapper = mountLogin()
    await submitPasswordLogin(wrapper)
    await wrapper.findAll('button').find((button) => button.text().includes('استخدام رمز الاسترداد')).trigger('click')
    await wrapper.get('#mfa-code').setValue('ABCD-EF01-2345-6789-ABCD-EF01-2345-6789')
    await wrapper.get('form').trigger('submit.prevent')
    await flushPromises()

    expect(verify).toHaveBeenCalledWith({
      challenge_token: 'recovery-challenge',
      recovery_code: 'ABCD-EF01-2345-6789-ABCD-EF01-2345-6789',
    })
    expect(routerPush).toHaveBeenCalledWith('/dashboard')
  })

  it('keeps the MFA challenge available after a rejected code so the user can retry', async () => {
    vi.spyOn(authApi, 'login').mockResolvedValue({
      data: { mfa_required: true, challenge_token: 'retry-challenge' },
    })
    const verify = vi.spyOn(authApi, 'verifyMfaLogin')
      .mockRejectedValueOnce(Object.assign(new Error('invalid code'), {
        apiMessage: 'رمز المصادقة غير صحيح',
      }))
      .mockResolvedValueOnce({ data: { authenticated: true } })
    mockAuthenticatedProfile()

    const wrapper = mountLogin()
    await submitPasswordLogin(wrapper)
    await wrapper.get('#mfa-code').setValue('000000')
    await wrapper.get('form').trigger('submit.prevent')
    await flushPromises()

    expect(wrapper.get('#mfa-code').exists()).toBe(true)
    expect(wrapper.text()).toContain('رمز المصادقة غير صحيح')
    expect(wrapper.get('button[type="submit"]').attributes('disabled')).toBeUndefined()
    expect(routerPush).not.toHaveBeenCalled()

    await wrapper.get('#mfa-code').setValue('123456')
    await wrapper.get('form').trigger('submit.prevent')
    await flushPromises()

    expect(verify).toHaveBeenCalledTimes(2)
    expect(routerPush).toHaveBeenCalledWith('/dashboard')
  })
})
