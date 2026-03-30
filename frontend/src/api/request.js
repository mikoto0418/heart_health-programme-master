import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const request = axios.create({
  baseURL: '/api',
  timeout: 30000
})

request.interceptors.request.use(
  (config) => {
    const authStore = useAuthStore()

    if (authStore.token) {
      config.headers.Authorization = `Bearer ${authStore.token}`
    }

    return config
  },
  (error) => Promise.reject(error)
)

request.interceptors.response.use(
  (response) => {
    const { data } = response

    if (data.success === false) {
      ElMessage.error(data.message || '请求失败')
      return Promise.reject(new Error(data.message || '请求失败'))
    }

    return data
  },
  (error) => {
    const { status, config } = error.response || {}
    const isAuthEndpoint = config?.url?.includes('/auth/')
    const responseData = error.response?.data || {}
    const responseMessage =
      responseData.error || responseData.msg || error.message || '网络请求失败'
    const isLegacyJwtToken =
      status === 422 && responseData.msg === 'Subject must be a string'

    if ((status === 401 || isLegacyJwtToken) && !isAuthEndpoint) {
      const authStore = useAuthStore()
      authStore.logout()
      ElMessage.error('登录已过期，请重新登录')
      window.location.href = '/login'
    } else if (status >= 500) {
      ElMessage.error('服务器错误，请稍后重试')
    } else {
      ElMessage.error(responseMessage)
    }

    return Promise.reject(error)
  }
)

export default request
