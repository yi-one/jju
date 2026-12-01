import request from './request'

export function getNotices(params) {
  return request.get('/notices', { params })
}

export function getNoticeDetail(id) {
  return request.get(`/notices/${id}`)
}
