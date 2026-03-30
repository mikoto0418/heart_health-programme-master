import request from '@/api/request'

export const getSystemHealth = (params = { probe: 1 }) => {
  return request({
    url: '/system/health',
    method: 'GET',
    params
  })
}

export const getAvailableModels = () => {
  return request({
    url: '/system/models',
    method: 'GET'
  })
}
