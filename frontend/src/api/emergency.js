import request from '@/api/request'

export const notifyEmergency = (data = {}) => {
  return request({
    url: '/emergency/notify',
    method: 'POST',
    data
  })
}
