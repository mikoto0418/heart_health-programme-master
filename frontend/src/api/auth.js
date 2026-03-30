import request from './request'

export const login = (data) => {
  return request({
    url: '/auth/login',
    method: 'POST',
    data
  })
}

export const register = (data) => {
  return request({
    url: '/auth/register',
    method: 'POST',
    data
  })
}

export const getCurrentUser = () => {
  return request({
    url: '/auth/me',
    method: 'GET'
  })
}
