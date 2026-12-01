import request from './request'

export function getEnterpriseProfile() {
  return request.get('/enterprise/profile')
}

export function updateEnterpriseProfile(data) {
  return request.put('/enterprise/profile', data)
}

export function getEnterpriseJobs(params) {
  return request.get('/enterprise/jobs', { params })
}

export function getEnterpriseJob(id) {
  return request.get(`/enterprise/jobs/${id}`)
}

export function createEnterpriseJob(data) {
  return request.post('/enterprise/jobs', data)
}

export function updateEnterpriseJob(id, data) {
  return request.put(`/enterprise/jobs/${id}`, data)
}

export function updateEnterpriseJobStatus(id, status) {
  return request.patch(`/enterprise/jobs/${id}/status`, { status })
}

export function getEnterpriseApplications(params) {
  return request.get('/enterprise/applications', { params })
}

export function getEnterpriseApplicationDetail(id) {
  return request.get(`/enterprise/applications/${id}`)
}

export function updateApplicationStatus(id, data) {
  return request.patch(`/enterprise/applications/${id}/status`, data)
}
