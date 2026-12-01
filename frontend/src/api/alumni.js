import request from './request'

export function getAlumniDashboard(params) {
  return request.get('/alumni/dashboard', { params })
}

export function getAlumniOverview(params) {
  return request.get('/alumni/overview', { params })
}

export function getAlumniTrend() {
  return request.get('/alumni/trend')
}

export function getAlumniMajorCompare(params) {
  return request.get('/alumni/major-compare', { params })
}

export function getAlumniRegionFlow() {
  return request.get('/alumni/region-flow')
}

export function getAlumniIndustry(params) {
  return request.get('/alumni/industry', { params })
}

export function getAlumniSalary() {
  return request.get('/alumni/salary')
}
