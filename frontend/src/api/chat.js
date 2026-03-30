import request from '@/api/request'

const CHAT_REQUEST_TIMEOUT = 120000

export const sendChatMessage = (data) => {
  return request({
    url: '/chat/message',
    method: 'POST',
    data,
    timeout: CHAT_REQUEST_TIMEOUT
  })
}

// 兼容旧调用
export const sendMessage = sendChatMessage

export const getChatHistory = (params) => {
  return request({
    url: '/chat/history',
    method: 'GET',
    params
  })
}

export const getChatSessions = () => {
  return request({
    url: '/chat/sessions',
    method: 'GET'
  })
}

// 聊天页若需要情绪时间线，直接复用 emotion 分析接口
export const getEmotionTimeline = (params) => {
  return request({
    url: '/emotion/analysis',
    method: 'GET',
    params
  })
}