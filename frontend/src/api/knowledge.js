import request from '@/api/request'

export const getKnowledgeArticles = (params = {}) => {
  return request({
    url: '/knowledge/articles',
    method: 'GET',
    params
  })
}
