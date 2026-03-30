import request from '@/api/request'

export const getDashboard = () => {
  return request({
    url: '/admin/dashboard',
    method: 'GET'
  })
}

export const getUsers = (params = {}) => {
  return request({
    url: '/admin/users',
    method: 'GET',
    params
  })
}

export const getEmergencies = (params = {}) => {
  return request({
    url: '/admin/emergencies',
    method: 'GET',
    params
  })
}

export const resolveEmergency = (emergencyId, data = {}) => {
  return request({
    url: `/admin/emergencies/${emergencyId}/resolve`,
    method: 'PUT',
    data
  })
}

export const dataControl = (action) => {
  return request({
    url: '/admin/system/data-control',
    method: 'POST',
    data: { action }
  })
}

export const refreshInsights = (data = {}) => {
  return request({
    url: '/admin/insights/refresh',
    method: 'POST',
    data
  })
}

export const getInsightsOverview = (params = {}) => {
  return request({
    url: '/admin/insights/overview',
    method: 'GET',
    params
  })
}

export const getInsightsStatus = (params = {}) => {
  return request({
    url: '/admin/insights/status',
    method: 'GET',
    params
  })
}

export const getInsightsUsers = (params = {}) => {
  return request({
    url: '/admin/insights/users',
    method: 'GET',
    params
  })
}

export const getInsightUserDetail = (userId, params = {}) => {
  return request({
    url: `/admin/insights/users/${userId}`,
    method: 'GET',
    params
  })
}
