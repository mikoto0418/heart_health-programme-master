import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

vi.mock('@/api/auth', () => ({
  login: vi.fn(),
  register: vi.fn()
}))

import { login as loginApi, register as registerApi } from '@/api/auth'
import { useAuthStore } from '@/stores/auth'

describe('auth store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
  })

  it('logs in and stores token/user info', async () => {
    loginApi.mockResolvedValue({
      access_token: 'mock-token',
      user: {
        id: 1,
        student_id: 'test',
        username: '测试学生',
        role: 'student'
      }
    })

    const store = useAuthStore()
    const result = await store.login({
      studentId: 'test',
      password: 'test123'
    })

    expect(result.success).toBe(true)
    expect(store.isLoggedIn).toBe(true)
    expect(store.token).toBe('mock-token')
    expect(store.userInfo.role).toBe('student')
  })

  it('rejects empty login form', async () => {
    const store = useAuthStore()
    const result = await store.login({ studentId: '', password: '' })

    expect(result.success).toBe(false)
    expect(loginApi).not.toHaveBeenCalled()
  })

  it('registers with normalized payload', async () => {
    registerApi.mockResolvedValue({ message: 'ok' })

    const store = useAuthStore()
    const result = await store.register({
      value: {
        studentId: 'test-new',
        username: '新用户',
        password: 'test123',
        emergencyContact: '13800000000'
      }
    })

    expect(result.success).toBe(true)
    expect(registerApi).toHaveBeenCalledWith({
      student_id: 'test-new',
      username: '新用户',
      password: 'test123',
      emergency_contact: '13800000000'
    })
  })
})