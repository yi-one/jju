import request from './request'

export function getAdminEnterprises(params) {
  return request.get('/admin/enterprises', { params })
}

export function auditEnterprise(id, data) {
  return request.patch(`/admin/enterprises/${id}/audit`, data)
}

export function getAdminJobs(params) {
  return request.get('/admin/jobs', { params })
}

export function auditJob(id, data) {
  return request.patch(`/admin/jobs/${id}/audit`, data)
}

export function getAdminUsers(params) {
  return request.get('/admin/users', { params })
}

export function updateUserStatus(id, status) {
  return request.patch(`/admin/users/${id}/status`, { status })
}

export function resetUserPassword(id, newPassword) {
  return request.post(`/admin/users/${id}/reset-password`, {
    new_password: newPassword || undefined,
  })
}

export function getInvitationCodes(params) {
  return request.get('/admin/invitation-codes', { params })
}

export function createInvitationCodes(data) {
  return request.post('/admin/invitation-codes', data)
}

export function updateInvitationCodeStatus(id, status) {
  return request.patch(`/admin/invitation-codes/${id}/status`, { status })
}

export function getInvitationCodeUses(id) {
  return request.get(`/admin/invitation-codes/${id}/uses`)
}

export function getAdminNotices(params) {
  return request.get('/admin/notices', { params })
}

export function createNotice(data) {
  return request.post('/admin/notices', data)
}

export function updateNotice(id, data) {
  return request.put(`/admin/notices/${id}`, data)
}

export function updateNoticeStatus(id, status) {
  return request.patch(`/admin/notices/${id}/status`, { status })
}
