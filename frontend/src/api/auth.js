import request from './request'

export function login(data) {
  return request.post('/auth/login', data)
}

export function logout() {
  return request.post('/auth/logout')
}

export function registerStudent(data) {
  return request.post('/auth/register/student', data)
}

export function registerEnterprise(data) {
  return request.post('/auth/register/enterprise', data)
}

export function getProfile() {
  return request.get('/auth/profile')
}

export function updateProfile(data) {
  return request.put('/auth/profile', data)
}

export function changePassword(data) {
  return request.post('/auth/change-password', data)
}

export function studentOverview() {
  return request.get('/student/overview')
}

export function enterpriseOverview() {
  return request.get('/enterprise/overview')
}

export function adminOverview() {
  return request.get('/admin/overview')
}

export function getDirections() {
  return request.get('/system/directions')
}

export function getSystemContext() {
  return request.get('/system/context')
}
