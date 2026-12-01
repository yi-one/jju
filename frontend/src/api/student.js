import request from './request'

export function getStudentProfile() {
  return request.get('/student/profile')
}

export function updateStudentProfile(data) {
  return request.put('/student/profile', data)
}

export function getApplications(params) {
  return request.get('/applications', { params })
}

export function getApplicationDetail(id) {
  return request.get(`/applications/${id}`)
}

export function createApplication(data) {
  return request.post('/applications', data)
}

// V5：附件简历
export function getResume() {
  return request.get('/student/resume')
}

export function uploadResume(file) {
  const form = new FormData()
  form.append('file', file)
  return request.post('/student/resume', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60000,
  })
}

export function deleteResume() {
  return request.delete('/student/resume')
}

// V5：岗位推荐
export function getRecommendations(limit = 6) {
  return request.get('/student/recommendations', { params: { limit } })
}

export async function downloadFile(url, filename) {
  const blob = await request.get(url, { responseType: 'blob', timeout: 60000 })
  const href = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = href
  link.download = filename || '附件简历'
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(href)
}
