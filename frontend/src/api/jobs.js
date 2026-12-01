import request from './request'

export function getJobs(params) {
  return request.get('/jobs', { params })
}

export function getJobDetail(id) {
  return request.get(`/jobs/${id}`)
}

export function getFavorites(params) {
  return request.get('/favorites', { params })
}

export function addFavorite(jobId) {
  return request.post(`/favorites/${jobId}`)
}

export function removeFavorite(jobId) {
  return request.delete(`/favorites/${jobId}`)
}
