import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { login as loginApi, register as registerApi } from '@/api/auth'

export const useAuthStore = defineStore('auth', () => {
  const token = ref('')
  const userInfo = ref({})
  const isLoggedIn = ref(false)
  const storage = {
    set(key, value) {
      try {
        if (typeof uni !== 'undefined' && typeof uni.setStorageSync === 'function') {
          uni.setStorageSync(key, value)
        } else if (typeof window !== 'undefined' && window.localStorage) {
          window.localStorage.setItem(key, JSON.stringify(value))
        }
      } catch (error) {
        console.warn('保存本地缓存失败', error)
      }
    },
    get(key) {
      try {
        if (typeof uni !== 'undefined' && typeof uni.getStorageSync === 'function') {
          return uni.getStorageSync(key)
        } else if (typeof window !== 'undefined' && window.localStorage) {
          const raw = window.localStorage.getItem(key)
          return raw ? JSON.parse(raw) : null
        }
      } catch (error) {
        console.warn('读取本地缓存失败', error)
      }
      return null
    },
    remove(key) {
      try {
        if (typeof uni !== 'undefined' && typeof uni.removeStorageSync === 'function') {
          uni.removeStorageSync(key)
        } else if (typeof window !== 'undefined' && window.localStorage) {
          window.localStorage.removeItem(key)
        }
      } catch (error) {
        console.warn('移除本地缓存失败', error)
      }
    }
  }

  const user = computed(() => userInfo.value)
  const userInitial = computed(() => {
    const name = userInfo.value?.username || userInfo.value?.student_id || ''
    return name ? name[0].toUpperCase() : '?'
  })

  const normalizePayload = (raw) => {
    if (!raw) return {}
    if (typeof raw === 'object' && 'value' in raw && raw.value && typeof raw.value === 'object') {
      return raw.value
    }
    return raw
  }

  const login = async (payload) => {
    const form = normalizePayload(payload)
    if (!form.studentId || !form.password) {
      return { success: false, message: '请输入学号和密码' }
    }
    try {
      const data = await loginApi({
        student_id: form.studentId,
        password: form.password
      })

      if (data?.access_token) {
        token.value = data.access_token
        userInfo.value = data.user || {}
        isLoggedIn.value = true
        storage.set('userInfo', userInfo.value)
        storage.set('token', token.value)
        return { success: true }
      }
      return { success: false, message: data?.error || '登录失败' }
    } catch (error) {
      return {
        success: false,
        message: error?.response?.data?.error || error?.message || '登录失败'
      }
    }
  }

  const register = async (payload) => {
    const form = normalizePayload(payload)
    if (!form.studentId || !form.username || !form.password) {
      return { success: false, message: '请填写完整信息' }
    }
    try {
      await registerApi({
        student_id: form.studentId,
        username: form.username,
        password: form.password,
        emergency_contact: form.emergencyContact
      })
      return { success: true }
    } catch (error) {
      return {
        success: false,
        message: error?.response?.data?.error || error?.message || '注册失败'
      }
    }
  }

  const logout = () => {
    token.value = ''
    userInfo.value = {}
    isLoggedIn.value = false
    storage.remove('userInfo')
    storage.remove('token')
  }

  const checkAuth = () => {
    const storedUserInfo = storage.get('userInfo')
    const storedToken = storage.get('token')
    
    if (storedUserInfo && storedToken) {
      userInfo.value = storedUserInfo
      token.value = storedToken
      isLoggedIn.value = true
      return true
    }
    return false
  }

  return {
    token,
    userInfo,
    user,
    userInitial,
    isLoggedIn,
    login,
    register,
    logout,
    checkAuth
  }
})
